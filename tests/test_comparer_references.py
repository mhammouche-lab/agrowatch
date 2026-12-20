"""Rapprochement de cotations unitaires sans dépendance au contenu local de la base."""
import unittest
from decimal import Decimal

import pandas as pd

from dashboard.page_panier import construire_comparatif, montant_ligne


REFERENCE = "FRAMBOISE France barq.125g"


def cote(jour, prix, **variantes):
    return {"date_debut": jour, "prix_ttc_kg": prix, "libelle_brut": REFERENCE,
            "produit": "framboise", "variete": None, "origine": "France", "bio": False,
            "provenance": "France", "conditionnement": "barquette", "unite": "kg",
            **variantes}


class ComparerReferencesTest(unittest.TestCase):
    def comparer(self, rayon):
        h = {"Rungis": pd.DataFrame([cote("2015-07-15", 14.77), cote("2016-06-15", 11.82)]),
             "GMS fruits": pd.DataFrame(rayon)}
        dates = {m: sorted(set(df.date_debut), reverse=True) for m, df in h.items()}
        panier = {str(i): {"marche": "Rungis", "date": jour, "reference": REFERENCE,
                           "kg": poids, "signature": None}
                  for i, (jour, poids) in enumerate((("2015-07-15", .11), ("2016-06-15", .36)))}
        return construire_comparatif(panier, h, dates, list(h))

    def test_comparaison_par_semaine_et_arrondis(self):
        lignes = self.comparer([cote("2015-07-13", 17.28), cote("2016-06-13", 18.04)])
        self.assertEqual([x[3]["GMS fruits"][0] for x in lignes], ["2015-07-13", "2016-06-13"])
        totaux = {m: sum(Decimal(str(montant_ligne(l[2][0], l[3][m][1]))) for l in lignes)
                  for m in ("Rungis", "GMS fruits")}
        self.assertEqual(totaux, {"Rungis": Decimal("5.88"), "GMS fruits": Decimal("8.39")})

    def test_bio_ou_conditionnement_different_absent(self):
        lignes = self.comparer([cote("2015-07-13", 17.28, bio=True),
                                 cote("2016-06-13", 18.04, conditionnement="vrac")])
        self.assertTrue(all("GMS fruits" not in l[3] for l in lignes))
