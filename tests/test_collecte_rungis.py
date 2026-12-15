"""Tests hors ligne : dates RNM, données manquantes et référence hebdomadaire."""

from datetime import date
from importlib import import_module
from pathlib import Path
from unittest import TestCase, main

import pandas as pd

from common.nettoyage import nettoyer
from common.scraper_rnm import COLONNES

s2 = import_module("analyses.4_collecte_rungis")
FIXTURE = Path(__file__).with_name("exemple_rungis.html")


class TestHistoriqueRungis(TestCase):
    def test_calendrier(self):
        debut, fin = date(2026, 11, 9), date(2026, 11, 27)
        jours = s2.dates_cibles(debut, fin, etude=True)
        self.assertEqual(len(jours), 15)
        self.assertEqual(s2.dates_cibles(debut, fin, etude=False),
                         [date(2026, 11, n) for n in (11, 18, 25)])

    def test_conserve_date_affichee_et_signale_decalage(self):
        jours = [date(2026, 11, n) for n in (18, 19, 20)]
        html = FIXTURE.read_text(encoding="utf-8")
        brut, couverture = s2.collecter(jours, lambda j: (
            (html, "fixture", "2026-11-25") if j.day < 20 else (None, "absent", None)
        ))
        self.assertEqual(list(brut), COLONNES)
        self.assertEqual(set(brut["date_debut"]), {"2026-11-18"})
        self.assertEqual(set(brut["date_recuperation"]), {"2026-11-25"})
        self.assertEqual(couverture.statut.tolist(), ["exact", "date différente", "absent"])
        self.assertEqual(couverture.cotations.tolist(), [4, 0, 0])

    def test_reference_independante_du_mercredi(self):
        dates = ["2026-11-23", "2026-11-24", "2026-11-25", "2026-11-26"]
        brut = pd.DataFrame([
            {"date_debut": jour, "code_marche": 123, "libelle_brut": "POIREAU France cat.I",
             "taxe": "TTC", "prix_moyen": prix}
            for jour, prix in zip(dates, [1.0, 2.0, 10.0, 3.0])
        ], columns=COLONNES)
        propre = nettoyer(brut)
        couverture = pd.DataFrame({"date_demandee": dates, "statut": "exact"})
        ligne = s2.etudier(propre, couverture).iloc[0]
        self.assertEqual(ligne.mediane_observee, 2.0)
        self.assertEqual(ligne.ecart_absolu_pct, 400.0)
        incomplet = s2.etudier(propre.iloc[:2], couverture.iloc[:2]).iloc[0]
        self.assertFalse(incomplet.evaluables)
        self.assertTrue(pd.isna(incomplet.ecart_absolu_pct))

    def test_pas_de_series_eligibles(self):
        brut = pd.DataFrame([
            {"date_debut": "2026-11-25", "code_marche": 123,
             "libelle_brut": "POIREAU France (la botte)", "taxe": "HT", "prix_moyen": 2.0}
        ], columns=COLONNES)
        couverture = pd.DataFrame({"date_demandee": ["2026-11-25"], "statut": "exact"})
        self.assertTrue(s2.etudier(nettoyer(brut), couverture).empty)


if __name__ == "__main__":
    main()
