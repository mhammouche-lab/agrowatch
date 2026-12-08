"""Tests hors ligne du pilote, sans requête RNM ni accès au dossier des données."""

from importlib import import_module
from pathlib import Path
from unittest import TestCase, main
from unittest.mock import Mock

import pandas as pd
import requests

from common.nettoyage import nettoyer
from common.scraper_rnm import COLONNES

pilote = import_module("analyses.4_echantillon_rungis")
DOSSIER = Path(__file__).parent
ORACLE = DOSSIER.parent / "data" / "fake.csv"


def charger_fixture(nom, code):
    session = Mock()
    session.get.return_value.content = (DOSSIER / nom).read_bytes()
    session.get.return_value.status_code = 200
    brut, _ = pilote.charger_marche(session, code, "2026-11-25")
    return brut


def cotations(libelles, *, gros=False, jour=None):
    return nettoyer(pd.DataFrame([
        {"date_debut": jour or ("2026-11-25" if gros else "2026-11-23"),
         "code_marche": 123 if gros else 2502,
         "taxe": "HT" if gros else "TTC", "libelle_brut": libelle,
         "prix_moyen": 2.0, "date_recuperation": "2026-12-02"}
        for libelle in libelles
    ], columns=COLONNES))


class TestPilote(TestCase):
    def test_format_commun_et_conversion(self):
        brut = charger_fixture("exemple_rungis.html", 123)
        propre = nettoyer(brut)
        self.assertEqual(list(brut), COLONNES)
        self.assertEqual(list(propre), list(pd.read_csv(ORACLE, nrows=0)))
        self.assertEqual(propre.loc[propre.produit.eq("poireau"), "prix_ttc_kg"].item(), 2.11)
        self.assertTrue(propre.loc[propre.unite.eq("botte"), "prix_ttc_kg"].isna().all())

    def test_extraits_hors_ligne_ne_creent_pas_de_fausse_paire(self):
        gros = nettoyer(charger_fixture("exemple_rungis.html", 123))
        rayon = nettoyer(charger_fixture("exemple_gms.html", 2502))
        self.assertEqual(set(pilote.rapprocher(gros, rayon).statut), {"gros seul", "rayon seul"})

    def test_divergence_et_incertain_et_comparable(self):
        gros = cotations(["AIL violet sec France", "POIREAU France cat.I",
                         "CAROTTE France lavée vrac"], gros=True)
        rayon = cotations(["AIL blanc sec France", "POIREAU France entier vrac",
                           "CAROTTE France lavée vrac"])
        statuts = pilote.rapprocher(gros, rayon).set_index("produit").statut
        self.assertEqual(statuts.to_dict(), {
            "ail": pilote.NON_COMPARABLE, "carotte": pilote.COMPARABLE,
            "poireau": pilote.EXPLORATOIRE,
        })

    def test_comparaison_par_semaine_et_lignes_multiples(self):
        gros = cotations(["POIREAU France cat.I"], gros=True)
        rayon = cotations(["POIREAU France entier vrac", "POIREAU France entier botte 1kg",
                           "POIREAU France (la botte)", "POIREAU France entier biologique"])
        bilan = pilote.rapprocher(gros, rayon)
        self.assertEqual((bilan.statut == pilote.EXPLORATOIRE).sum(), 2)
        self.assertEqual((bilan.statut == "rayon seul").sum(), 1)
        autre_semaine = cotations(["POIREAU France entier vrac"], jour="2026-11-30")
        self.assertEqual(set(pilote.rapprocher(gros, autre_semaine).statut), {"gros seul", "rayon seul"})

    def test_origine_import_ne_suffit_pas(self):
        gros = cotations(["CAROTTE Espagne vrac"], gros=True)
        rayon = cotations(["CAROTTE Belgique vrac"])
        self.assertEqual(pilote.rapprocher(gros, rayon).statut.item(), pilote.NON_COMPARABLE)

    def test_reponse_inattendue_interrompt_la_collecte(self):
        session = Mock()
        session.post.return_value.content = (DOSSIER / "exemple_gms.html").read_bytes()
        with self.assertRaisesRegex(ValueError, "page inattendue"):
            pilote.charger_marche(session, 123, "2026-11-25", "18-11-26")
        session.post.assert_called_once_with(
            pilote.URL_PRIX, data={"MARCHE": 123, "DATE": "18-11-26"}, timeout=30,
        )

    def test_refus_http_sans_reessai(self):
        for statut in (403, 429):
            with self.subTest(statut=statut):
                session = Mock()
                reponse = requests.Response()
                reponse.status_code = statut
                session.get.return_value = reponse
                with self.assertRaises(requests.HTTPError):
                    pilote.charger_marche(session, 2502, "2026-12-02")
                self.assertEqual(session.get.call_count, 1)
                session.post.assert_not_called()

    def test_bilan_vide_garde_ses_colonnes(self):
        bilan = pilote.rapprocher(cotations(["TOMATE France"], gros=True), cotations(["TOMATE France"]))
        self.assertTrue(bilan.empty)
        self.assertEqual(list(bilan.columns[-2:]), ["statut", "motif"])


if __name__ == "__main__":
    main()
