import os
import sys
from datetime import date, timedelta

import pandas as pd
import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.nettoyage import nettoyer
from common.scraper_rnm import COLONNES, recuperer_semaine

CODE_MARCHE = 2500
DEBUT = date(2015, 1, 7)
FIN = date.today()

os.makedirs("data/raw", exist_ok=True)
os.makedirs("data/clean", exist_ok=True)

toutes_les_lignes = []
jour = DEBUT
while jour <= FIN:
    date_site = jour.strftime("%d-%m-%y")
    try:
        lignes = recuperer_semaine(CODE_MARCHE, date_site)
        print(date_site, ":", len(lignes), "prix")
        toutes_les_lignes = toutes_les_lignes + lignes
    except requests.RequestException as erreur:
        print(date_site, ": erreur, à relancer", erreur)
    jour = jour + timedelta(days=7)

brut = pd.DataFrame(toutes_les_lignes, columns=COLONNES)
brut = brut.dropna(subset=["date_debut"])
brut = brut.drop_duplicates(subset=["date_debut", "code_marche", "libelle_brut"])
brut.to_csv("data/raw/gms_poisson_brut.csv", index=False, encoding="utf-8")

propre = nettoyer(brut)
propre.to_csv("data/clean/gms_poisson.csv", index=False, encoding="utf-8")

print()
print("Semaines récupérées :", propre["date_debut"].nunique())
print("Du", propre["date_debut"].min().date(), "au", propre["date_debut"].max().date())
print("Lignes de prix :", len(propre))
