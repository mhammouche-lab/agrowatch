"""
Tests de api/equipe.py avec de fausses données, sans internet ni base (personne 5).

Lancer depuis le dossier du projet :  python -m tests.test_equipe
"""

import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api import equipe  # noqa: E402


def prix(date, stade, produit, bio, valeur, origine="France"):
    return {"date_debut": date, "stade": stade, "produit": produit, "bio": bio, "origine": origine,
            "unite": "kg", "prix_ttc_kg": valeur}


def test_surcout_bio():
    df = pd.DataFrame([prix("2026-11-16", "Détail GMS", "carotte", False, 2.0),
                       prix("2026-11-16", "Détail GMS", "carotte", True, 3.0),
                       prix("2026-11-16", "Détail magasins bio", "carotte", False, 2.7)])
    s = equipe.surcout_bio(df, min_semaines=1)
    assert s.loc[0, "surcout_median_pct"] == 50.0, s
    m = equipe.magasin_bio_vs_gms(df, min_semaines=1)
    # en magasin bio, tout est bio : 2,70 contre 3,00 en GMS = 10 % moins cher
    assert m.loc[0, "ecart_median_pct"] == -10.0, m


def test_surcout_bio_meme_variete():
    # Tomate cerise bio contre tomate ronde conventionnelle : on ne doit PAS les comparer
    lignes = [dict(prix("2026-11-16", "Détail GMS", "tomate", True, 8.0), variete="cerise"),
              dict(prix("2026-11-16", "Détail GMS", "tomate", False, 6.0), variete="cerise allongée rouge"),
              dict(prix("2026-11-16", "Détail GMS", "tomate", False, 3.0), variete="ronde rouge")]
    s = equipe.surcout_bio(pd.DataFrame(lignes), min_semaines=1)
    assert round(s.loc[0, "surcout_median_pct"], 1) == 33.3, s   # 8 / 6, pas 8 / 4,5
    # Poire bio sans variété : comparée à toutes les poires conventionnelles
    lignes = [dict(prix("2026-11-16", "Détail GMS", "poire", True, 4.0), variete=None),
              dict(prix("2026-11-16", "Détail GMS", "poire", False, 3.0), variete="Conférence")]
    s = equipe.surcout_bio(pd.DataFrame(lignes), min_semaines=1)
    assert round(s.loc[0, "surcout_median_pct"], 1) == 33.3, s


def test_ecart_rungis():
    # Rungis le mercredi 18/11, GMS le lundi 16/11 : même semaine
    gros = pd.DataFrame([prix("2026-11-18", "Grossistes", "poireau", False, 1.0)])
    rayon = pd.DataFrame([prix("2026-11-16", "Détail GMS", "poireau", False, 2.5)])
    e = equipe.ecart_gros_rayon_pilote(gros, rayon)
    assert len(e) == 1 and e.loc[0, "coefficient"] == 2.5, e


def test_resume_pilote():
    pilote = {"couverture": pd.DataFrame({"statut": ["exact", "exact", "date différente"]}),
              "representativite": pd.DataFrame({"produit": ["tomate", "carotte", "carotte"],
                                                "ecart_absolu_pct": [12.0, 0.5, None]}),
              "cotations": pd.DataFrame({"x": range(5)})}
    r = equipe.resume_pilote(pilote)
    assert (r["jours_exacts"], r["jours_demandes"], r["cotations"]) == (2, 3, 5), r
    assert r["comparaisons"] == 2 and r["au_dessus_10_pct"] == 1, r


if __name__ == "__main__":
    test_surcout_bio()
    test_surcout_bio_meme_variete()
    test_ecart_rungis()
    test_resume_pilote()
    print("Tous les tests de equipe passent.")
