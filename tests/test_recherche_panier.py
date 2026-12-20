"""Recette du filtre date/marché dans la page Mon panier."""
import sqlite3
from contextlib import closing
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pandas as pd
from streamlit.testing.v1 import AppTest

from dashboard import page_panier
from tests.test_comparatif_panier import REFERENCE, cotation


class TestRecherchePanier(unittest.TestCase):
    def test_recherche_selon_le_releve_affiche(self):
        dossier = Path(self.enterContext(tempfile.TemporaryDirectory()))
        base = dossier / "agrowatch.db"
        with closing(sqlite3.connect(base)) as con, con:
            pd.DataFrame([cotation("2026-12-08", 2.22, code_marche=123, marche="Rungis"),
                          cotation("2026-12-09", 2.27, code_marche=27, marche="Strasbourg")]).to_sql(
                "prix", con, index=False)
        self.enterContext(patch.object(page_panier, "CHEMIN_BASE", base))
        requete = SimpleNamespace(texte="tomate ronde")
        self.enterContext(patch.object(page_panier, "RECHERCHE_DIRECTE", return_value=requete))
        app = AppTest.from_string("from dashboard.page_panier import afficher\nafficher()").run()

        def offres():
            self.assertFalse(app.exception)
            return [b for b in app.button if b.label == "Ajouter"]

        def verifier(marche, date):
            self.assertEqual(len(offres()), 1)
            self.assertTrue(any(f"{marche} · {date}" in e.value for e in app.markdown))

        verifier("Rungis", "08/12/2026")
        app.radio(key="comparateur_reference_marche").set_value("Strasbourg (27)").run()
        verifier("Strasbourg", "09/12/2026")
        offres()[0].click().run()
        self.assertEqual([(a["reference"], a["date"]) for a in app.session_state["comparateur_reference_articles"].values()],
                         [(REFERENCE, "2026-12-09")])
        app.checkbox(key="comparateur_reference_recherche_large").check().run()
        verifier("Rungis", "08/12/2026")
        offres()[0].click().run()
        self.assertTrue(any("1/1 référence(s) comparable(s)" in e.value for e in app.markdown))
        requete.texte = "zzzzqq"
        app.run()
        self.assertEqual(offres(), [])
        self.assertTrue(any("Aucun résultat" in e.value for e in app.info))


if __name__ == "__main__":
    unittest.main()
