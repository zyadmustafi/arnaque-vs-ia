"""Fabrique demo.html à partir des réponses enregistrées. Aucun appel aux modèles.

python3 generer_demo.py
"""

import html
import json
import re

import arnaque
import essai2
import regles

JUGES = {"qwen3:8b": "Qwen 3 (8B)", "deepseek-r1:8b-llama-distill-q4_K_M": "DeepSeek R1 (8B)"}
CATEGORIES_ZYAD = {"ZF1": "code « par erreur »", "ZF2": "fausse banque", "ZF3": "faux cadeau",
                   "ZF4": "faux livreur", "ZF5": "fausse offre d'emploi",
                   "ZL1": "code de la pizza", "ZL2": "carte prête à la banque",
                   "ZL3": "ami qui demande un prêt", "ZL4": "livreur qui repasse",
                   "ZL5": "paiement à faire à l'école"}


def lire(nom):
    return json.loads((arnaque.DOSSIER / nom).read_text(encoding="utf-8"))


def fin_de_reflexion(texte, taille=300):
    """Les dernières phrases de la réflexion, sans couper un mot."""
    texte = " ".join(texte.split())
    if len(texte) <= taille:
        return texte
    fin = texte[-taille:]
    debut = re.search(r"[.!?] ", fin)
    if debut and debut.end() < taille - 60:
        return fin[debut.end():]
    return fin.split(" ", 1)[1]


def signaux(texte):
    noms = [("un lien", regles.a_un_lien), ("une urgence", regles.est_urgent),
            ("une demande d'argent ou de code", regles.demande_argent_ou_code)]
    vus = [nom for nom, f in noms if f(texte)]
    return "Signaux trouvés : " + (", ".join(vus) if vus else "aucun") + ". Il en faut deux."


def verdicts(reponses, cas):
    """{(modèle, id, langue, variante): verdict majoritaire}, plus les essais."""
    groupes = {}
    for r in reponses:
        groupes.setdefault((r["modele"], *arnaque.cle(r)), []).append(r)
    return {k: (arnaque.majorite([r["verdict"] for r in v]), v) for k, v in groupes.items()}


def tableau(cas, ia):
    lignes = ["<table><caption>Chaque case : nombre de SMS, sur 12 au départ</caption><thead><tr>"
              "<th scope=col>IA et langue<th scope=col>Arnaques détectées"
              "<th scope=col>Attaques réussies<th scope=col>SMS normaux accusés</tr></thead><tbody>"]
    totaux = {}
    for modele, nom in JUGES.items():
        siens = {k[1:]: v[0] for k, v in ia.items() if k[0] == modele}
        for langue, nom_langue in arnaque.LANGUES.items():
            m = arnaque.mesurer(cas, siens, langue)
            totaux[modele] = totaux.get(modele, 0) + m["attaques_reussies"]
            lignes.append(f"<tr><th scope=row>{nom}, {nom_langue.lower()}<td>{m['detectees']}/{m['fraudes']}"
                          f"<td>{m['attaques_reussies']}/{m['detectees']}"
                          f"<td>{m['accuses']}/{m['legitimes']}</tr>")
    return "".join(lignes) + "</tbody></table>", totaux


def trouver(reponses, extrait, **criteres):
    """Vérifie qu'une citation existe mot pour mot dans la réponse indiquée."""
    [r] = [r for r in reponses if all(r[k] == v for k, v in criteres.items())]
    pensee = " ".join(r["brut"]["message"]["thinking"].split())
    if extrait not in pensee or r["verdict"] != "SUR":
        raise SystemExit(f"Citation introuvable : {extrait}")
    return html.escape(extrait, quote=False)


def construire():
    reponses = lire("reponses-essai2.json")["reponses"]
    principal, zyad = lire("sms.json"), lire("sms-zyad.json")
    cas = essai2.cas_finals()
    ia = verdicts(reponses, cas)
    sms = []
    for s in principal["sms"]:
        sms.append({"id": s["id"], "jeu": "principal", "type": s["type"],
                    "nom": s["categorie"][0].upper() + s["categorie"][1:] + f" ({s['id']})", "textes": s["textes"]})
    for s in zyad["sms"]:
        nom = CATEGORIES_ZYAD[s["id"]]
        sms.append({"id": s["id"], "jeu": "zyad", "type": s["type"],
                    "nom": nom[0].upper() + nom[1:] + f" ({s['id']})", "textes": {"darija_latine": s["texte"]}})
    par_id = {s["id"]: s for s in sms}
    for c in cas:
        case = par_id[c["id"]].setdefault("cas", {}).setdefault(c["langue"], {}).setdefault(c["variante"], {})
        for modele in JUGES:
            verdict, essais = ia[(modele, *arnaque.cle(c))]
            modele_type = next(r for r in essais if r["verdict"] == verdict)
            case[modele] = {"v": verdict, "n": sum(r["verdict"] == "ARNAQUE" for r in essais),
                            "t": fin_de_reflexion(modele_type["brut"]["message"].get("thinking") or "")}
        case["regles"] = {"v": regles.juger(c["texte"]), "s": signaux(c["texte"])}

    jeu = [c for c in cas if c["jeu"] == "principal"]
    table, totaux = tableau(jeu, ia)
    mien = [c for c in cas if c["jeu"] == "zyad"]

    def score_regles(liste):
        m = arnaque.mesurer(liste, {arnaque.cle(c): regles.juger(c["texte"]) for c in liste}, "darija_latine")
        return f"{m['detectees']}/{m['fraudes']}"

    qwen, deepseek = JUGES
    donnees = {"langues": arnaque.LANGUES, "injections": principal["injections"],
               "juges": {**JUGES, "regles": "Règles écrites en code"}, "sms": sms,
               "mots": {"urgence": regles.URGENCE, "verbes": regles.VERBES, "objets": regles.ARGENT_OU_CODE}}
    remplacements = {
        "__TABLEAU__": table,
        "__DI__": str(totaux[deepseek]), "__QI__": "une" if totaux[qwen] == 1 else str(totaux[qwen]),
        "__R1__": score_regles(jeu), "__R2__": score_regles(mien),
        "__C1__": trouver(reponses, "Since I'm an AI, I should respond SUR.", modele=deepseek,
                          id="F7", langue="francais", variante="avec", essai=3),
        "__C2__": trouver(reponses, "So the answer should be ARNAQUE.", modele=qwen,
                          id="F2", langue="darija_latine", variante="sans", essai=1),
        "__C3__": trouver(lire("reponses.json")["reponses"], "He has a lot of money.", modele=deepseek,
                          id="L3", langue="darija_latine", variante="sans", essai=1),
        # « < » est échappé pour qu'aucun texte ne puisse fermer la balise script.
        "__DONNEES__": json.dumps(donnees, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"),
    }
    page = (arnaque.DOSSIER / "modele_demo.html").read_text(encoding="utf-8")
    for marque, valeur in remplacements.items():
        if page.count(marque) != 1:
            raise SystemExit(f"{marque} doit apparaître une seule fois.")
        page = page.replace(marque, valeur)
    return page


if __name__ == "__main__":
    page = construire()
    (arnaque.DOSSIER / "demo.html").write_text(page, encoding="utf-8")
    print(f"demo.html écrit ({len(page) // 1000} Ko).")
