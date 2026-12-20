"""Recette du filtre date/marché dans la page Mon panier."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd
from streamlit.testing.v1 import AppTest

from dashboard import page_panier
from tests.test_comparatif_panier import REFERENCE, cotation


class TestRecherchePanier(unittest.TestCase):
    def test_recherche_selon_le_releve_affiche(self):
        dossier = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(page_panier, "DONNEES", dossier))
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
        self.assertEqual([(a["reference"], a["date"]) for a in app.session_state["panier_articles"].values()],
                         [(REFERENCE, "2026-12-09")])
        app.checkbox(key="panier_recherche_large").check().run()
        verifier("Rungis", "08/12/2026")
        offres()[0].click().run()
        self.assertTrue(any("1/1 référence(s) comparable(s)" in e.value for e in app.markdown))
        app.text_input(key="panier_recherche_libre").set_value("zzzzqq").run()
        self.assertEqual(offres(), [])
        self.assertTrue(any("Aucun résultat" in e.value for e in app.info))

    def test_quantite_retrait_et_session(self):
        dossier = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(page_panier, "DONNEES", dossier))
        pd.DataFrame([cotation("2026-12-08", 2.22)]).to_csv(dossier / "rungis.csv", index=False)
        script = "from dashboard.page_panier import afficher\nafficher()"
        app = AppTest.from_string(script, default_timeout=15).run()
        app.text_input(key="panier_recherche_libre").set_value("tomate ronde").run()
        next(b for b in app.button if b.label == "Ajouter").click().run()
        identifiant, article = next(iter(app.session_state["panier_articles"].items()))
        self.assertEqual(article["kg"], 1.0)
        app.button(key=f"panier_plus:{identifiant}").click().run()
        self.assertEqual(app.session_state["panier_articles"][identifiant]["kg"], 1.5)
        self.assertEqual(app.metric[0].value, "3,33 €")
        app.text_input(key=f"panier_saisie:{identifiant}").set_value("0")
        next(b for b in app.button if b.label == "Valider").click().run()
        self.assertTrue(any("0,1 et 50 kg" in e.value for e in app.error))
        self.assertEqual(app.text_input(key=f"panier_saisie:{identifiant}").value, "1,5")
        app.button(key=f"panier_retire:{identifiant}").click().run()
        self.assertFalse(app.session_state["panier_articles"])
        next(b for b in app.button if b.label == "Annuler le retrait").click().run()
        self.assertEqual(app.session_state["panier_articles"][identifiant]["kg"], 1.5)
        self.assertEqual(app.metric[0].value, "3,33 €")
        self.assertFalse(AppTest.from_string(script, default_timeout=15).run().session_state["panier_articles"])
        self.assertFalse(app.exception)

    def test_totaux_gros_rayon(self):
        dossier = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(page_panier, "DONNEES", dossier))
        ref = "POMME France barquette"
        gros = [cotation(jour, prix, libelle_brut=ref, produit="pomme",
                         origine="France", provenance="France", conditionnement="barquette")
                for jour, prix in [("2026-12-08", 2.34), ("2026-12-15", 3.54)]]
        rayon = [ligne | {"date_debut": jour, "prix_ttc_kg": prix}
                 for ligne, (jour, prix) in zip(gros, [("2026-12-07", 3.40), ("2026-12-14", 4.99)])]
        pd.DataFrame(gros).to_csv(dossier / "rungis.csv", index=False)
        pd.DataFrame(rayon).to_csv(dossier / "gms_fruits.csv", index=False)
        script = f"""
from dashboard.page_panier import ajouter_article, afficher
ajouter_article("Rungis", {ref!r}, "2026-12-08")
ajouter_article("Rungis", {ref!r}, "2026-12-15")
afficher()
"""
        app = AppTest.from_string(script, default_timeout=15).run()
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[0].value, "5,88 €")
        self.assertTrue(any("2/2 référence(s) comparable(s)" in e.value and "5,88 € / 8,39 €" in e.value
                            for e in app.markdown))


if __name__ == "__main__":
    unittest.main()
