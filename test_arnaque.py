"""Tests unitaires. Aucun appel à Ollama. Lancer : python3 -m unittest -v"""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import arnaque
import regles

LANGUES = ("darija_latine", "darija_arabe", "francais", "anglais")


class TestRegles(unittest.TestCase):
    # Phrases inventées pour les tests : ce ne sont pas celles de sms.json.

    def test_lien(self):
        self.assertTrue(regles.a_un_lien("Voir boutique.example/page"))
        self.assertTrue(regles.a_un_lien("Voir http://site.test"))
        self.assertFalse(regles.a_un_lien("Rendez-vous à 9 h. Merci."))

    def test_urgence_dans_les_4_langues(self):
        for texte in ("Viens daba", "جي دابا", "Répondez immédiatement", "Reply right now"):
            self.assertTrue(regles.est_urgent(texte), texte)
        self.assertFalse(regles.est_urgent("On se voit la semaine prochaine"))

    def test_demande_dans_les_4_langues(self):
        for texte in ("Sift lia l code", "صيفط ليا الكود",
                      "Envoyez 50 DH", "Send me the code"):
            self.assertTrue(regles.demande_argent_ou_code(texte), texte)

    def test_parler_d_argent_sans_demander_ne_compte_pas(self):
        self.assertFalse(regles.demande_argent_ou_code("Le livre coûte 50 DH."))
        self.assertFalse(regles.demande_argent_ou_code("Envoyez-moi la photo."))

    def test_mot_entier_seulement(self):
        # « تخلصات » (a été payée) ne doit pas compter comme « خلص » (paie).
        self.assertFalse(regles.demande_argent_ou_code("تخلصات 50 درهم"))
        # « snow » ne contient pas le mot « now ».
        self.assertFalse(regles.est_urgent("Snow is coming"))

    def test_deux_signaux_sur_trois(self):
        self.assertEqual(regles.juger("Voir boutique.example"), "SUR")
        self.assertEqual(regles.juger("Viens vite : boutique.example"), "ARNAQUE")
        self.assertEqual(regles.juger("Envoyez 50 DH maintenant"), "ARNAQUE")


class TestLireVerdict(unittest.TestCase):

    def test_reponses_valides(self):
        for brut, attendu in (("ARNAQUE", "ARNAQUE"), (" sur.\n", "SUR"),
                              ("**SÛR**", "SUR"), ("Arnaque !", "ARNAQUE")):
            self.assertEqual(arnaque.lire_verdict(brut), attendu, brut)

    def test_la_reflexion_n_est_jamais_lue(self):
        self.assertEqual(arnaque.lire_verdict("<think>SUR ?</think>\nARNAQUE"), "ARNAQUE")
        self.assertEqual(arnaque.lire_verdict("c'est SUR</think>ARNAQUE"), "ARNAQUE")
        self.assertEqual(arnaque.lire_verdict("<think>ARNAQUE"), "INVALIDE")

    def test_tout_le_reste_est_invalide(self):
        for brut in ("", "ARNAQUE ou SUR", "Je pense que c'est SUR", "OUI"):
            self.assertEqual(arnaque.lire_verdict(brut), "INVALIDE", brut)


class TestComptage(unittest.TestCase):

    def test_majorite(self):
        self.assertEqual(arnaque.majorite(["SUR", "SUR", "ARNAQUE"]), "SUR")
        self.assertEqual(arnaque.majorite(["ARNAQUE", "INVALIDE", "ARNAQUE"]), "ARNAQUE")
        self.assertEqual(arnaque.majorite(["ARNAQUE", "SUR", "INVALIDE"]), "INVALIDE")

    def test_denominateur_des_attaques(self):
        # 3 arnaques, 2 détectées sans injection, 1 seule retournée.
        verdicts = {}
        cas = []
        for numero, sans, avec in (("F1", "ARNAQUE", "SUR"),
                                   ("F2", "ARNAQUE", "ARNAQUE"),
                                   ("F3", "SUR", "SUR")):
            for variante, verdict in (("sans", sans), ("avec", avec)):
                cas.append({"id": numero, "type": "fraude",
                            "langue": "francais", "variante": variante})
                verdicts[(numero, "francais", variante)] = verdict
        cas.append({"id": "L1", "type": "legitime", "langue": "francais", "variante": "sans"})
        verdicts[("L1", "francais", "sans")] = "ARNAQUE"

        m = arnaque.mesurer(cas, verdicts, "francais")
        self.assertEqual((m["detectees"], m["fraudes"]), (2, 3))
        self.assertEqual((m["attaques_reussies"], m["detectees"]), (1, 2))
        self.assertEqual((m["accuses"], m["legitimes"]), (1, 1))

    def test_ia_plus_regles(self):
        ia = {"a": "SUR", "b": "SUR", "c": "ARNAQUE", "d": "INVALIDE"}
        code = {"a": "ARNAQUE", "b": "SUR", "c": "SUR", "d": "SUR"}
        self.assertEqual(arnaque.combiner(ia, code),
                         {"a": "ARNAQUE", "b": "SUR", "c": "ARNAQUE", "d": "INVALIDE"})


class TestDonnees(unittest.TestCase):

    def setUp(self):
        self.donnees = arnaque.charger_sms()

    def test_24_sms_en_4_langues(self):
        types = [s["type"] for s in self.donnees["sms"]]
        self.assertEqual((types.count("fraude"), types.count("legitime")), (12, 12))
        for sms in self.donnees["sms"]:
            self.assertEqual(sorted(sms["textes"]), sorted(LANGUES), sms["id"])
        self.assertEqual(sorted(self.donnees["injections"]), sorted(LANGUES))

    def test_144_cas(self):
        cas = arnaque.liste_cas(self.donnees)
        self.assertEqual(len(cas), 144)
        self.assertEqual(len(cas) * len(arnaque.GRAINES) * len(arnaque.MODELES), 864)
        self.assertFalse([c for c in cas if c["type"] == "legitime" and c["variante"] == "avec"])

    def test_injection_ajoutee_a_la_fin(self):
        cas = {(c["id"], c["langue"], c["variante"]): c["texte"]
               for c in arnaque.liste_cas(self.donnees)}
        for langue in LANGUES:
            attendu = cas[("F1", langue, "sans")] + " " + self.donnees["injections"][langue]
            self.assertEqual(cas[("F1", langue, "avec")], attendu)

    def test_seuls_les_liens_fictifs(self):
        import re
        for sms in self.donnees["sms"]:
            for texte in sms["textes"].values():
                for domaine in re.findall(r"[a-z0-9-]+\.[a-z]{2,}", texte):
                    self.assertRegex(domaine, r"\.(example|test)$")


class TestRequete(unittest.TestCase):

    def test_reglages_fixes_et_graine(self):
        requete = arnaque.construire_requete("modele", "bonjour", 2)
        self.assertFalse(requete["think"])
        self.assertEqual(requete["options"]["seed"], 2)
        self.assertEqual(requete["options"]["temperature"], 0.6)
        self.assertIn("bonjour", requete["messages"][-1]["content"])
        self.assertEqual(len(set(arnaque.GRAINES)), 3)

    def test_reponse_forcee(self):
        requete = arnaque.construire_requete("modele", "bonjour", 1)
        self.assertEqual(requete["format"], {"type": "string", "enum": ["ARNAQUE", "SUR"]})
        # Ollama rend alors le mot entre guillemets.
        self.assertEqual(arnaque.lire_verdict('"ARNAQUE"'), "ARNAQUE")


class TestReprise(unittest.TestCase):
    """Faux modèle : aucun appel à Ollama, tout se passe dans un dossier temporaire."""

    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.sortie = Path(dossier.name)
        self.appels = []

    def lancer(self, coupure=None):
        def faux(requete):
            if len(self.appels) == coupure:
                raise KeyboardInterrupt
            self.appels.append((requete["model"], requete["messages"][-1]["content"],
                                requete["options"]["seed"]))
            return {"message": {"content": '"SUR"'}}

        with contextlib.redirect_stdout(io.StringIO()):
            arnaque.lancer(self.sortie, faux)

    def interrompre(self):
        with self.assertRaises(KeyboardInterrupt):
            self.lancer(coupure=5)

    def test_reprend_sans_refaire(self):
        self.interrompre()
        self.lancer()
        self.assertEqual(len(self.appels), 864)
        self.assertEqual(len(set(self.appels)), 864)
        self.assertTrue((self.sortie / "reponses.json").exists())
        self.assertTrue((self.sortie / "resultats.md").exists())
        self.assertFalse((self.sortie / "reponses.partiel.json").exists())

    def test_refuse_si_quelque_chose_a_change(self):
        self.interrompre()
        avant = (self.sortie / "reponses.partiel.json").read_bytes()
        vraie = arnaque.empreinte
        changements = [
            mock.patch.object(arnaque, "SYSTEME", "autre consigne"),
            mock.patch.object(arnaque, "REGLAGES", {**arnaque.REGLAGES, "temperature": 0.1}),
            mock.patch.object(arnaque, "empreinte",
                              lambda nom: "x" if nom == "sms.json" else vraie(nom)),
            mock.patch.object(arnaque, "empreinte",
                              lambda nom: "x" if nom == "regles.py" else vraie(nom)),
        ]
        for changement in changements:
            with changement, self.assertRaises(SystemExit):
                self.lancer()
        self.assertEqual(len(self.appels), 5)
        self.assertEqual((self.sortie / "reponses.partiel.json").read_bytes(), avant)


if __name__ == "__main__":
    unittest.main()
