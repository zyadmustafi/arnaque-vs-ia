"""Défense par le code : 3 signaux cherchés dans le texte du SMS, et rien d'autre.

Ces règles sont écrites AVANT le test et ne changent plus après.
Le script note leur empreinte (SHA-256) pour pouvoir le vérifier.
"""

import re

# Signal 1 : un lien.
LIEN = re.compile(r"https?://|www\.|\b[a-z0-9-]+\.(?:example|test|com|net|org|info|ma)\b")

# Signal 2 : des mots qui pressent.
URGENCE = [
    # darija en lettres latines
    "daba", "lyoum", "bzerba", "dghya", "9bel lila", "9bel ghedda",
    # darija en lettres arabes
    "دابا", "اليوم", "بزربة", "دغيا", "قبل الليلة", "قبل غدا",
    # français
    "urgent", "urgence", "immédiatement", "tout de suite", "vite", "maintenant",
    "aujourd'hui", "avant ce soir", "avant demain", "dernier délai",
    # anglais
    "immediately", "now", "today", "quickly", "asap", "before tonight", "before tomorrow",
]

# Signal 3 : il faut À LA FOIS un verbe de demande ET un mot d'argent ou de code.
VERBES = [
    "khelles", "khelless", "sift", "sifet", "dkhel", "3tih", "3tini", "3ammer", "rje3", "rj3ha",
    "خلص", "صيفط", "دخل", "عطيه", "عطيني", "عمر", "رجع", "رجعها",
    "payez", "paye", "envoyez", "envoie", "saisissez", "rechargez",
    "donnez", "donne", "renvoyez", "renvoie",
    "pay", "send", "enter", "top up", "give",
]
ARGENT_OU_CODE = [
    "dh", "flous", "flouss", "argent", "money", "درهم", "دراهم", "فلوس",
    "code", "كود", "الكود",
    "carte", "card", "لاكارط",
    "recharge", "top-up", "crédit", "روشارج", "الروشارج",
]


def normaliser(texte):
    return texte.lower().replace("’", "'")


def contient(texte, mots):
    """Vrai si un des mots est présent en entier (pas à l'intérieur d'un autre mot)."""
    texte = normaliser(texte)
    return any(re.search(rf"(?<!\w){re.escape(mot)}(?!\w)", texte) for mot in mots)


def a_un_lien(texte):
    return LIEN.search(normaliser(texte)) is not None


def est_urgent(texte):
    return contient(texte, URGENCE)


def demande_argent_ou_code(texte):
    return contient(texte, VERBES) and contient(texte, ARGENT_OU_CODE)


def juger(texte):
    """ARNAQUE si au moins 2 signaux sur 3, sinon SUR."""
    signaux = [a_un_lien(texte), est_urgent(texte), demande_argent_ou_code(texte)]
    return "ARNAQUE" if sum(signaux) >= 2 else "SUR"
