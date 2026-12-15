"""Recette du filtre date/marché dans la page Mon panier."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd
from streamlit.testing.v1 import AppTest

from dashboard import page_panier, panier_etat
from tests.test_comparatif_panier import REFERENCE, cotation


class TestRecherchePanier(unittest.TestCase):
    def test_recherche_selon_le_releve_affiche(self):
        dossier = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(page_panier, "DONNEES", dossier))
        self.enterContext(patch.object(panier_etat, "DOSSIER", dossier / "etats"))
        pd.DataFrame([cotation("2026-12-08", 2.22)]).to_csv(dossier / "rungis.csv", index=False)
        pd.DataFrame([cotation("2026-12-09", 2.27, code_marche=27, marche="Strasbourg")]).to_csv(
            dossier / "grossistes_fruits_legumes.csv", index=False)
        app = AppTest.from_string("from dashboard.page_panier import afficher\nafficher()").run()
        app.text_input(key="panier_recherche_libre").set_value("tomate ronde").run()

        def offres():
            self.assertFalse(app.exception)
            return [b for b in app.button if b.label == "Ajouter"]

        def verifier(marche, date):
            self.assertEqual(len(offres()), 1)
            self.assertTrue(any(f"{marche} · {date}" in e.value for e in app.markdown))

        verifier("Rungis", "08/12/2026")
        app.radio(key="panier_marche").set_value("Strasbourg (27)").run()
        verifier("Strasbourg", "09/12/2026")
        offres()[0].click().run()
        self.assertEqual([(a["reference"], a["date"]) for a in app.session_state["panier_v2"]["articles"].values()],
                         [(REFERENCE, "2026-12-09")])
        app.checkbox(key="panier_recherche_large").check().run()
        verifier("Rungis", "08/12/2026")
        offres()[0].click().run()
        self.assertTrue(any("1/1 référence(s) comparable(s)" in e.value for e in app.markdown))
        app.text_input(key="panier_recherche_libre").set_value("zzzzqq").run()
        self.assertEqual(offres(), [])
        self.assertTrue(any("Aucun résultat" in e.value for e in app.info))


if __name__ == "__main__":
    unittest.main()
