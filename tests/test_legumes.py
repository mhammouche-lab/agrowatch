"""
Tests de la personne 2 (sans connexion au site) : calculs d'évolution et de volatilité,
et petites fonctions de la mise à jour hebdomadaire.

Lancer depuis le dossier du projet :
    python tests/test_legumes.py
"""

import os
import sys
from datetime import date, timedelta

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from analyses.calculs_legumes import (annees_completes, evolution_annuelle, prix_hebdo,  # noqa: E402
                                      volatilite, volatilite_par_annee)
from update_weekly import dates_a_demander, fusionner, pages_pas_encore_publiees  # noqa: E402


def fausses_donnees():
    """Trois légumes sur 2015-2017, une ligne par lundi :
    - carotte : toujours 2 €/kg (aucune volatilité), +10 % par an
    - tomate  : prix qui monte et descend avec les saisons (très volatile)
    - oignon  : 2016 presque vide (10 relevés), donc seulement 2 années utilisables
    plus une ligne bio et une ligne à la pièce, qui doivent être ignorées."""
    lundis = pd.date_range("2015-01-05", "2017-12-25", freq="7D")
    lignes = []
    for jour in lundis:
        an = jour.year - 2015
        lignes.append(("carotte", jour, 2.0 * 1.1 ** an, False))
        saison = 3 + 1.5 * np.sin(2 * np.pi * jour.day_of_year / 365)
        lignes.append(("tomate", jour, saison, False))
        if jour.year != 2016 or jour.month <= 3:
            lignes.append(("oignon", jour, 1.5, False))
    lignes.append(("carotte", lundis[0], 99.0, True))  # bio : ignoré
    df = pd.DataFrame(lignes, columns=["produit", "date_debut", "prix_ttc_kg", "bio"])
    piece = pd.DataFrame([("salade", lundis[0], None, False)], columns=df.columns)  # pas de prix au kg
    return pd.concat([df, piece], ignore_index=True)


def test_calculs():
    df = fausses_donnees()
    hebdo = prix_hebdo(df)
    assert "salade" not in set(hebdo["produit"]), "les prix sans prix_ttc_kg doivent être ignorés"
    assert hebdo["prix_ttc_kg"].max() < 99, "les lignes bio doivent être ignorées"

    annees = annees_completes(df)
    assert annees == [2015, 2016, 2017], annees

    evo = evolution_annuelle(hebdo, annees)
    carotte = evo[evo["produit"] == "carotte"].set_index("annee")["indice"]
    assert abs(carotte[2015] - 100) < 1e-9
    assert abs(carotte[2017] - 121) < 1e-6, carotte  # 1,1 x 1,1 = 1,21
    assert 2016 not in set(evo[evo["produit"] == "oignon"]["annee"]), "2016 a trop peu de relevés pour l'oignon"

    vol = volatilite(hebdo, annees)
    assert list(vol["produit"]) == ["tomate", "carotte"], vol  # l'oignon n'a que 2 années utilisables
    assert vol.iloc[0]["cv_moyen_pct"] > 20
    assert vol.set_index("produit").loc["carotte", "cv_moyen_pct"] < 1e-9
    assert abs(vol.set_index("produit").loc["carotte", "evolution_pct"] - 21) < 1e-6

    par_an = volatilite_par_annee(hebdo, annees)
    assert list(par_an["annee"]) == [2015, 2016, 2017]


def test_mise_a_jour():
    # Dates à demander : une par semaine après la dernière date connue
    assert dates_a_demander(date(2026, 11, 16), date(2026, 11, 22)) == []
    assert dates_a_demander(date(2026, 11, 16), date(2026, 12, 1)) == [date(2026, 11, 23), date(2026, 11, 30)]

    # Semaine pas encore publiée : le site a renvoyé la semaine du 23/11 pour la date du 30/11
    brut = pd.DataFrame({
        "date_demandee": ["23-11-26", "30-11-26"],
        "date_debut": ["2026-11-23", "2026-11-23"],
    })
    a_effacer = pages_pas_encore_publiees(brut, [date(2026, 11, 23), date(2026, 11, 30)])
    assert a_effacer == [date(2026, 11, 30)], a_effacer
    # Rungis : la page du mardi 24 répond pour le mardi 24, c'est bon
    rungis = pd.DataFrame({"date_demandee": ["24-11-26"], "date_debut": ["2026-11-24"]})
    assert pages_pas_encore_publiees(rungis, [date(2026, 11, 24)]) == []
    # Rien renvoyé du tout (erreur réseau) : la page est à redemander
    vide = pd.DataFrame(columns=["date_demandee", "date_debut"])
    assert pages_pas_encore_publiees(vide, [date(2026, 11, 24)]) == [date(2026, 11, 24)]
    # Marché mensuel (155) : la page de novembre est bonne pour toute date de novembre,
    # mais pas pour une date de décembre (décembre pas encore publié)
    mensuel = pd.DataFrame({"date_demandee": ["23-11-26", "07-12-26"], "date_debut": ["2026-11-01", "2026-11-01"]})
    assert pages_pas_encore_publiees(mensuel, [date(2026, 11, 23), date(2026, 12, 7)], mensuel=True) == [date(2026, 12, 7)]
    # Marché publié tous les 15 jours (153) : la page du 13/11 demandée le 23/11 est un doublon, à ignorer
    quinze = pd.DataFrame({"date_demandee": ["16-11-26", "23-11-26"], "date_debut": ["2026-11-13", "2026-11-13"]})
    assert pages_pas_encore_publiees(quinze, [date(2026, 11, 16), date(2026, 11, 23)]) == [date(2026, 11, 23)]

    # Fusion : pas de doublon, la version la plus récente gagne, l'ordre des colonnes est gardé
    ancien = pd.DataFrame({
        "date_debut": ["2026-11-16", "2026-11-16"], "code_marche": [2502, 2502],
        "libelle_brut": ["CAROTTE", "TOMATE"], "prix_ttc_kg": [1.8, 3.0],
    })
    nouveau = pd.DataFrame({
        "date_debut": pd.to_datetime(["2026-11-16", "2026-11-23"]), "code_marche": [2502, 2502],
        "libelle_brut": ["TOMATE", "TOMATE"], "prix_ttc_kg": [3.1, 3.2],
    })
    tout = fusionner(ancien, nouveau)
    assert len(tout) == 3, tout
    assert list(tout.columns) == list(ancien.columns)
    tomate_16 = tout[(tout["libelle_brut"] == "TOMATE") & (tout["date_debut"] == "2026-11-16")]
    assert tomate_16["prix_ttc_kg"].item() == 3.1


if __name__ == "__main__":
    test_calculs()
    test_mise_a_jour()
    print("Tous les tests passent.")
