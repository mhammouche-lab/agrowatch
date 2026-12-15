"""Recette sans navigateur du stockage local de Mon panier."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from dashboard import panier_etat as panier


class TestEtatPanier(unittest.TestCase):
    def setUp(self):
        dossier = self.enterContext(tempfile.TemporaryDirectory())
        self.ouvrir()
        self.enterContext(patch.object(panier, "DOSSIER", Path(dossier)))
        self.enterContext(patch.object(panier, "st", self.interface))

    def ouvrir(self):
        self.interface = SimpleNamespace(session_state={}, query_params={}, toast=lambda _: None)

    def ajouter(self, marche="Rungis", ref="POMME Belchard France", jour="2026-12-08", kg=1.5):
        return panier.ajouter_article(marche, ref, jour, kg=kg, prix=1.69)

    def test_arrondi_par_ligne_et_rechargement_filtre(self):
        self.interface.session_state.update(panier_production="Conventionnel", panier_date="2026-12-08")
        ids = [self.ajouter(ref=f"POMME variété {i}", kg=q) for i, q in enumerate((1.5, 2, 2.5))]
        self.assertEqual(panier.total_courant(), 10.15)
        params = dict(self.interface.query_params)
        self.interface.session_state.clear()
        self.interface.query_params.update(params)
        self.assertEqual([panier.articles()[i]["kg"] for i in ids], [1.5, 2, 2.5])
        self.assertEqual(self.interface.session_state["panier_production"], "Conventionnel")
        self.assertEqual(self.interface.session_state["panier_date"], "2026-12-08")
        self.assertEqual(panier.total_courant(), 10.15)

    def test_une_reference_reste_distincte_par_marche_et_date(self):
        a = self.ajouter()
        b = self.ajouter(marche="Bordeaux-Brienne")
        c = self.ajouter(jour="2026-12-02")
        self.assertEqual(len({a,b,c}), 3)
        self.assertEqual(self.ajouter(), a)
        self.assertEqual(panier.compter_articles(), 3)

    def test_bornes_et_retrait_annule(self):
        for valeur in (0, 0.05, 100):
            with self.subTest(valeur=valeur), self.assertRaises(ValueError):
                self.ajouter(kg=valeur)
        ref = self.ajouter()
        self.assertEqual(panier.total_courant(), 2.54)
        panier.retirer_article(ref)
        self.assertIsNone(panier.total_courant())
        self.assertTrue(panier.annulation_disponible())
        panier.annuler_retrait()
        self.assertEqual(panier.articles()[ref]["kg"], 1.5)
        self.assertEqual(panier.total_courant(), 2.54)

    def test_filtres_seuls_ne_creent_pas_de_panier_partage(self):
        self.interface.session_state["panier_production"] = "Bio"
        panier.sauvegarder()
        self.assertIn("panier", self.interface.query_params)
        self.interface.session_state.clear()
        self.interface.query_params.clear()
        self.assertEqual(panier.compter_articles(), 0)
        self.assertNotIn("panier_production", self.interface.session_state)


if __name__ == "__main__":
    unittest.main()
