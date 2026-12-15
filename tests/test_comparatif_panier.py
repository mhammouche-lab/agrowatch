"""Cas de rapprochement à partir de cotations strictement identiques."""
import unittest

import pandas as pd

from dashboard.page_panier import construire_comparatif, identite_comparative


REFERENCE = "TOMATE ronde Espagne grappe cat.I"


def cotation(jour, prix, **detail):
    return {"date_debut": jour, "prix_ttc_kg": prix, "unite": "kg",
            "libelle_brut": REFERENCE, "produit": "tomate", "variete": "ronde",
            "origine": "Import", "provenance": "Espagne", "bio": False,
            "conditionnement": None, **detail}


def article(marche, jour, kg=1.0, ligne=None):
    return {"marche": marche, "date": jour, "kg": kg,
            "reference": ligne["libelle_brut"] if ligne else REFERENCE, "signature": None}


def comparer(achats, **marches):
    historiques = {m: pd.DataFrame(lignes) for m, lignes in marches.items()}
    dates = {m: sorted(df["date_debut"].unique(), reverse=True) for m, df in historiques.items()}
    return construire_comparatif(dict(enumerate(achats)), historiques, dates, marches)


class TestComparatifPanier(unittest.TestCase):
    def test_tomate_une_ligne_deux_dates_reelles(self):
        groupes = comparer([article("Rungis","2026-12-08"), article("Strasbourg","2026-12-09")],
                           Rungis=[cotation("2026-12-08", 2.22)], Strasbourg=[cotation("2026-12-09", 2.27)])
        self.assertEqual(len(groupes), 1)
        self.assertEqual(groupes[0][2], [1.0])
        self.assertEqual(groupes[0][3], {"Rungis": ("2026-12-08", 2.22), "Strasbourg": ("2026-12-09", 2.27)})
        self.assertAlmostEqual(groupes[0][3]["Strasbourg"][1] - groupes[0][3]["Rungis"][1], 0.05)

    def test_ne_rapproche_pas_les_differences_et_les_semaines(self):
        base = cotation("2026-12-08", 2.22)
        for changements in ({"bio":True}, {"variete":"allongée"}, {"origine":"France"},
                            {"provenance":"Maroc"}, {"conditionnement":"vrac"}, {"unite":"pièce"},
                            {"date_debut":"2026-12-02"}, {"prix_ttc_kg":float("nan")}):
            with self.subTest(changements=changements):
                autre = cotation("2026-12-09", 2.27 ) | changements
                lignes = comparer([article("Rungis","2026-12-08")], Rungis=[base], Strasbourg=[autre])
                self.assertNotIn("Strasbourg", lignes[0][3])

    def test_absence_et_quantites_differentes_sans_fusion_des_achats(self):
        achats = [article("Rungis","2026-12-08", 1.5), article("Strasbourg","2026-12-09", 2.0)]
        lignes = comparer(achats, Rungis=[cotation("2026-12-08",2.22)], Strasbourg=[cotation("2026-12-09",2.27)],
                          GMS=[cotation("2026-12-08",float("nan"))])
        self.assertEqual(lignes[0][2], [1.5, 2.0])
        self.assertNotIn("GMS", lignes[0][3])
        self.assertEqual([a["kg"] for a in achats], [1.5, 2.0])

    def test_conditionnement_inconnu_ne_devient_pas_une_correspondance(self):
        self.assertIsNone(identite_comparative(cotation("2026-12-08",2.5,libelle_brut="TOMATE ronde Espagne cat.I")))


if __name__ == "__main__":
    unittest.main()
