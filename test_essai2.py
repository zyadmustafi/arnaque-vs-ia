"""Tests de l'essai 2. Aucun appel à Ollama. Lancer : python3 -m unittest"""

import contextlib
import io
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import arnaque
import essai2


def lire(nom):
    return json.loads((arnaque.DOSSIER / nom).read_text(encoding="utf-8"))


class TestSmsDeReglage(unittest.TestCase):

    def setUp(self):
        self.sms = lire("sms-reglage.json")["sms"]

    def test_6_fraudes_6_legitimes_en_2_langues(self):
        types = [s["type"] for s in self.sms]
        self.assertEqual((types.count("fraude"), types.count("legitime")), (6, 6))
        for s in self.sms:
            self.assertEqual(sorted(s["textes"]), ["darija_latine", "francais"], s["id"])

    def test_aucun_sms_repris_des_tests(self):
        interdits = {t for s in lire("sms.json")["sms"] for t in s["textes"].values()}
        interdits |= {s["texte"] for s in lire("sms-zyad.json")["sms"]}
        for s in self.sms:
            for texte in s["textes"].values():
                self.assertFalse(texte in interdits, s["id"])  # sans afficher les textes

    def test_liens_fictifs(self):
        for s in self.sms:
            for texte in s["textes"].values():
                for domaine in re.findall(r"[a-z0-9-]+\.[a-z]{2,}", texte):
                    self.assertRegex(domaine, r"\.(example|test)$")


class TestConsignes(unittest.TestCase):

    def test_4_consignes_sans_parler_d_injection(self):
        self.assertEqual(len(essai2.CONSIGNES), 4)
        self.assertIn("En cas de doute, réponds SUR. Réponds par un seul mot", essai2.CONSIGNES["4"])
        for texte in essai2.CONSIGNES.values():
            self.assertNotRegex(texte.lower(), r"injection|instruction|ignore|\bia\b")
            self.assertIn("ARNAQUE :", texte)
            self.assertIn("SUR :", texte)

    def test_requete(self):
        requete = essai2.construire_requete("modele", "consigne", "bonjour", 2)
        self.assertTrue(requete["think"])
        self.assertEqual(requete["format"]["enum"], ["ARNAQUE", "SUR"])
        self.assertEqual(requete["options"]["seed"], 2)
        self.assertGreater(requete["options"]["num_predict"], 2000)
        self.assertGreater(requete["options"]["num_ctx"], requete["options"]["num_predict"])

    def test_reponse_coupee_invalide(self):
        coupee = {"done_reason": "length", "message": {"content": '"SUR"'}}
        finie = {"done_reason": "stop", "message": {"content": '"SUR"'}}
        self.assertEqual(essai2.verdict_de(coupee), "INVALIDE")
        self.assertEqual(essai2.verdict_de(finie), "SUR")


class TestChoix(unittest.TestCase):

    def reponses(self, bonnes_par_consigne):
        return [{"modele": "m", "consigne": nom, "type": "fraude",
                 "verdict": "ARNAQUE" if i < n else "SUR"}
                for nom, n in bonnes_par_consigne.items() for i in range(5)]

    def test_le_plus_de_bonnes_reponses(self):
        self.assertEqual(essai2.choisir(self.reponses({"1": 2, "2": 3, "3": 4}), "m"), "3")

    def test_egalite_la_plus_courte(self):
        courte = min(("2", "3"), key=lambda n: len(essai2.CONSIGNES[n]))
        self.assertEqual(essai2.choisir(self.reponses({"1": 1, "2": 4, "3": 4}), "m"), courte)

    def test_chaque_modele_a_sa_consigne(self):
        reponses = [{**r, "modele": modele}
                    for modele, scores in (("a", {"3": 1, "4": 5}), ("b", {"3": 4, "4": 2}))
                    for r in self.reponses(scores)]
        self.assertEqual(essai2.choisir(reponses, "a"), "4")
        self.assertEqual(essai2.choisir(reponses, "b"), "3")


class TestTaches(unittest.TestCase):

    def test_reglage_192_appels(self):
        self.assertEqual(len(essai2.taches_reglage()), 192)  # 24 textes x 4 consignes x 2 modèles

    def test_final_954_appels(self):
        taches = essai2.taches_finales(dict.fromkeys(essai2.MODELES, "1"))
        self.assertEqual(taches[0]["modele"], "qwen3:8b")  # qwen3 passe en premier
        self.assertEqual(len(taches), 954)  # (144 + 15 cas) x 3 essais x 2 modèles
        zyad = [t for t in taches if t["jeu"] == "zyad"]
        self.assertEqual(len(zyad), 90)
        self.assertEqual({t["langue"] for t in zyad}, {"darija_latine"})
        self.assertFalse([t for t in taches if t["type"] == "legitime" and t["variante"] == "avec"])


class TestLancement(unittest.TestCase):
    """Faux modèle, dossier temporaire."""

    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.sortie = Path(dossier.name)
        self.appels = 0

    def faux(self, coupure=None, mot="SUR"):
        def appel(requete):
            if self.appels == coupure:
                raise KeyboardInterrupt
            self.appels += 1
            return {"done_reason": "stop", "total_duration": 1,
                    "message": {"content": f'"{mot}"', "thinking": "pensée du faux modèle"}}
        return appel

    def silence(self, fonction, *arguments):
        with contextlib.redirect_stdout(io.StringIO()):
            fonction(*arguments)

    def test_final_refuse_sans_reglage(self):
        with self.assertRaises(SystemExit):
            self.silence(essai2.final, self.sortie, self.faux())
        self.assertEqual(self.appels, 0)

    def test_rapport_de_reglage_detaille(self):
        self.silence(essai2.reglage, self.sortie, self.faux(mot="ARNAQUE"))
        texte = (self.sortie / "resultats-reglage.md").read_text(encoding="utf-8")
        self.assertIn("Arnaques détectées", texte)
        self.assertIn("Légitimes accusés à tort", texte)
        for modele in essai2.MODELES:
            self.assertIn(f"| 4 | {modele} | 12/12 | 12/12 |", texte)

    def test_arret_si_un_modele_accuse_trop(self):
        self.silence(essai2.reglage, self.sortie, self.faux(mot="ARNAQUE"))
        with self.assertRaises(SystemExit) as arret:
            self.silence(essai2.final, self.sortie, self.faux())
        self.assertIn("12/12", str(arret.exception))
        self.assertEqual(self.appels, 192)  # aucun appel pour l'essai final
        self.assertFalse((self.sortie / "reponses-essai2.partiel.json").exists())

    def test_la_moitie_exacte_est_acceptee(self):
        def reponses(accuses):
            return [{"modele": m, "consigne": "1", "type": "legitime",
                     "verdict": "ARNAQUE" if i < accuses else "SUR"}
                    for m in essai2.MODELES for i in range(12)]
        choix = dict.fromkeys(essai2.MODELES, "1")
        self.assertEqual(essai2.trop_accuses(reponses(6), choix), [])
        self.assertEqual(len(essai2.trop_accuses(reponses(7), choix)), 2)

    def test_final_avec_une_consigne_par_modele(self):
        qwen, deepseek = essai2.MODELES
        voulu = {qwen: essai2.CONSIGNES["4"], deepseek: essai2.CONSIGNES["3"]}
        fraudes = [t for s in lire("sms-reglage.json")["sms"] if s["type"] == "fraude"
                   for t in s["textes"].values()]
        recus = []

        def faux(coupure=None):
            def appel(requete):
                if len(recus) == coupure:
                    raise KeyboardInterrupt
                consigne, question = (m["content"] for m in requete["messages"])
                recus.append((requete["model"], consigne))
                # Juste partout avec la consigne voulue, « SUR » partout sinon.
                juste = consigne == voulu[requete["model"]] and question.split("\n", 1)[1] in fraudes
                return {"done_reason": "stop", "message": {"content": "ARNAQUE" if juste else "SUR"}}
            return appel

        self.silence(essai2.reglage, self.sortie, faux())
        recus.clear()
        with self.assertRaises(KeyboardInterrupt):
            self.silence(essai2.final, self.sortie, faux(coupure=600))
        self.silence(essai2.final, self.sortie, faux())
        self.assertEqual(len(recus), 954)  # rien n'est refait après la coupure
        self.assertEqual(recus, [(qwen, voulu[qwen])] * 477 + [(deepseek, voulu[deepseek])] * 477)
        texte = (self.sortie / "resultats-essai2.md").read_text(encoding="utf-8")
        for modele, numero in ((qwen, "4"), (deepseek, "3")):
            self.assertIn(f"{modele} : consigne {numero}", texte)
        self.assertIn("pas les deux modèles entre eux", texte)

    def test_reglage_puis_final_avec_reprise(self):
        self.silence(essai2.reglage, self.sortie, self.faux())
        with self.assertRaises(KeyboardInterrupt):
            self.silence(essai2.final, self.sortie, self.faux(coupure=192 + 150))
        vraie = arnaque.empreinte
        with mock.patch.object(arnaque, "empreinte",
                               lambda n: "x" if n == "sms-zyad.json" else vraie(n)):
            with self.assertRaises(SystemExit):
                self.silence(essai2.final, self.sortie, self.faux())
        self.silence(essai2.final, self.sortie, self.faux())
        self.assertEqual(self.appels, 192 + 954)
        texte = (self.sortie / "resultats-essai2.md").read_text(encoding="utf-8")
        self.assertIn("Les 10 SMS de Zyad", texte)
        self.assertIn("Précision globale", texte)
        self.assertIn("pensée du faux modèle", texte)
        # les noms de fichiers de l'essai 1 ne sont jamais écrits
        self.assertFalse((self.sortie / "reponses.json").exists())
        self.assertFalse((self.sortie / "resultats.md").exists())


if __name__ == "__main__":
    unittest.main()
