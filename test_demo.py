"""Vérifie que demo.html correspond aux réponses enregistrées. Aucun appel à Ollama."""

import json
import re
import unittest

import arnaque
import generer_demo


class TestDemo(unittest.TestCase):

    def setUp(self):
        self.page = (arnaque.DOSSIER / "demo.html").read_text(encoding="utf-8")

    def test_page_a_jour(self):
        self.assertEqual(self.page, generer_demo.construire())

    def test_tous_les_cas(self):
        brut = re.search(r'id="donnees">(.*?)</script>', self.page, re.S).group(1)
        sms = json.loads(brut)["sms"]
        self.assertEqual(len(sms), 34)
        cas = [v for s in sms for langue in s["cas"].values() for v in langue.values()]
        self.assertEqual(len(cas), 159)

    def test_aucun_appel_reseau(self):
        self.assertIn("default-src 'none'", self.page)
        for interdit in ("fetch(", "XMLHttpRequest", "src=\"http", "@import"):
            self.assertNotIn(interdit, self.page)


if __name__ == "__main__":
    unittest.main()
