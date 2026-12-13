"""
Vérifie ses fichiers avant de les partager : noms, colonnes, marchés, dates, prix, doublons.

Lancer depuis le dossier du projet, avec le nom du fichier (sans .csv) :
    python -m scripts.verifier gms_poisson

Si tout va bien, la dernière ligne est « TOUT EST BON ».
"""

import os
import sys

import pandas as pd

from common.base import COLONNES_PRIX
from common.scraper_rnm import COLONNES
from scripts.collecter import CLE, FICHIERS, MARCHES_BIO

STADES_POSSIBLES = {"Détail GMS", "Détail magasins bio", "Grossistes"}


def controler(propre, brut, codes):
    """Renvoie la liste des problèmes (vide = tout est bon)."""
    problemes = []
    if list(propre.columns) != COLONNES_PRIX:
        return [f"colonnes du CSV propre différentes de common/schema.md : {list(propre.columns)}"]
    manquantes = [c for c in COLONNES if c not in brut.columns]
    if manquantes:
        return [f"colonnes manquantes dans le CSV brut : {manquantes}"]

    for nom, df in (("propre", propre), ("brut", brut)):
        trouves = set(df["code_marche"].unique())
        if set(codes) - trouves:
            problemes.append(f"CSV {nom} : marchés absents {sorted(int(c) for c in set(codes) - trouves)}")
        if trouves - set(codes):
            problemes.append(f"CSV {nom} : marchés en trop {sorted(int(c) for c in trouves - set(codes))}")
        if df.duplicated(subset=CLE).any():
            problemes.append(f"CSV {nom} : {int(df.duplicated(subset=CLE).sum())} lignes en double")

    dates = pd.to_datetime(propre["date_debut"], errors="coerce")
    if dates.isna().any():
        problemes.append(f"{int(dates.isna().sum())} dates vides ou illisibles")
    if (dates > pd.Timestamp.today()).any():
        problemes.append("des dates dans le futur")
    if (dates < pd.Timestamp("2014-12-29")).any():
        problemes.append("des dates avant 2015")

    stades = set(propre["stade"].fillna("(vide)")) - STADES_POSSIBLES
    if stades:
        problemes.append(f"stades inconnus {sorted(stades)} : ajouter le marché dans STADES (common/scraper_rnm.py)")
    if propre["produit"].isna().any():
        exemples = propre.loc[propre["produit"].isna(), "libelle_brut"].unique()[:3]
        problemes.append(f"produit non reconnu, par exemple {list(exemples)} (voir common/nettoyage.py)")
    for colonne in ("prix_moyen", "prix_min", "prix_max", "prix_ttc_kg"):
        if (propre[colonne] <= 0).any():
            problemes.append(f"{colonne} : des prix à 0 ou négatifs (un prix absent doit rester vide)")
    if not propre.loc[propre["code_marche"].isin(MARCHES_BIO), "bio"].astype(str).eq("True").all():
        problemes.append("des lignes de marchés bio ne sont pas marquées bio")
    return problemes


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in FICHIERS:
        sys.exit(f"Utilisation : python -m scripts.verifier <nom>, avec un nom parmi : {', '.join(FICHIERS)}")
    nom = sys.argv[1]
    chemins = [os.path.join("data", "clean", f"{nom}.csv"), os.path.join("data", "raw", f"{nom}_brut.csv")]
    absents = [c for c in chemins if not os.path.exists(c)]
    if absents:
        sys.exit(f"Fichier introuvable : {', '.join(absents)}")

    propre, brut = (pd.read_csv(c) for c in chemins)
    print(f"{nom} : {len(propre)} prix, {propre['date_debut'].nunique()} dates, "
          f"du {propre['date_debut'].min()} au {propre['date_debut'].max()}")
    problemes = controler(propre, brut, FICHIERS[nom])
    for probleme in problemes:
        print(f"  À CORRIGER : {probleme}")
    print("TOUT EST BON" if not problemes else f"{len(problemes)} problème(s) à corriger")
    sys.exit(1 if problemes else 0)
