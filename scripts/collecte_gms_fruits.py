"""
Personne 1 : collecte de l'historique des prix des fruits en grande surface (marché 2503).

Lancer depuis le dossier du projet :
    python scripts/collecte_gms_fruits.py

Environ 620 pages (une par semaine depuis janvier 2015), 3 secondes de pause entre
chaque page : compter 40 minutes environ. Si le script s'arrête, il suffit de le
relancer : les pages déjà téléchargées sont relues depuis data/cache_html/.

Fichiers créés (jamais envoyés sur GitHub, voir .gitignore) :
    data/raw/gms_fruits_brut.csv   tableau brut du scraper
    data/clean/gms_fruits.csv      tableau propre (format de common/schema.md)
"""

import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.nettoyage import nettoyer
from common.scraper_rnm import recuperer_historique

CODE_MARCHE = 2503
DEBUT = "2015-01-05"  # un lundi : le site affiche des semaines du lundi au dimanche
FIN = date.today().isoformat()

os.makedirs("data/raw", exist_ok=True)
os.makedirs("data/clean", exist_ok=True)

brut = recuperer_historique(CODE_MARCHE, DEBUT, FIN)
brut.to_csv("data/raw/gms_fruits_brut.csv", index=False, encoding="utf-8")

propre = nettoyer(brut)
propre.to_csv("data/clean/gms_fruits.csv", index=False, encoding="utf-8")

# Petit bilan pour vérifier que tout s'est bien passé
print()
print(f"Semaines récupérées : {propre['date_debut'].nunique()}")
print(f"Du {propre['date_debut'].min().date()} au {propre['date_debut'].max().date()}")
print(f"Lignes de prix : {len(propre)} (dont {propre['prix_ttc_kg'].notna().sum()} au kg)")
print(f"Provenance inconnue : {(propre['origine'] == 'inconnue').sum()} lignes")
