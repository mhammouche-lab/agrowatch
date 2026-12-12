"""
Collecte d'un fichier de prix, pour tout le monde : même méthode, mêmes noms, même format.

Lancer depuis le dossier du projet, avec le nom du fichier à créer (liste dans FICHIERS, plus bas) :
    python -m scripts.collecter gms_poisson --test    # 3 dates seulement, pour vérifier
    python -m scripts.collecter gms_poisson           # tout l'historique

Au lieu de deviner les dates, on demande d'abord au site la liste de toutes les dates du marché
(le lien « toutes les dates du marché »). Puis on en garde une par semaine, ou une par mois
pour les marchés mensuels. Si le script s'arrête, il suffit de le relancer : les pages déjà
téléchargées sont relues depuis data/cache_html/.

Fichiers créés (jamais envoyés sur GitHub) :
    data/raw/<nom>_brut.csv    tableau brut du scraper
    data/clean/<nom>.csv       tableau propre (format de common/schema.md)
"""

import argparse
import os
import re
import time
from datetime import date, datetime

import pandas as pd
import requests

from common.nettoyage import nettoyer
from common.scraper_rnm import COLONNES, PAUSE_SECONDES, URL_PRIX, recuperer_semaine, session
from scripts.export_json import MARCHES_BIO

DEBUT = date(2015, 1, 1)

# Nom du fichier -> marchés qu'il contient
FICHIERS = {
    # Détail
    "gms_fruits": [2503],                                       # personne 1
    "gms_viande": [2501],                                       # personne 1
    "gms_legumes": [2502],                                      # personne 2
    "bio_magasins": [3026, 3027, 3028, 3029],                   # personne 3
    "gms_lait_oeufs": [2504],                                   # personne 3
    "gms_poisson": [2500],                                      # personne 5
    # Grossistes
    "grossistes_oeufs_laitiers_fleurs": [1458, 122, 155, 3017],  # personne 1
    "rungis_viande": [153, 156, 157, 158, 159, 162, 168],       # personne 2
    "rungis_poisson": [121, 502, 503, 504, 505],                # personne 2
    "rungis": [123],                                            # personne 4
    "grossistes_fruits_legumes": [95, 97, 108, 30, 71, 52, 110, 31, 27, 66,
                                  3002, 201, 513, 26],          # personne 4
}
MARCHES_MENSUELS = {155, 3017}
CLE = ["date_debut", "code_marche", "libelle_brut"]  # une ligne de prix unique


def lister_dates(code_marche):
    """Demande au site toutes les dates publiées pour un marché."""
    reponse = session.post(URL_PRIX, data={"MARCHE_DATE": code_marche}, timeout=30)
    reponse.raise_for_status()
    time.sleep(PAUSE_SECONDES)
    textes = re.findall(r">\s*(\d{2}-\d{2}-\d{2})\s*<", reponse.text)
    dates = set()
    for texte in textes:
        try:
            dates.add(datetime.strptime(texte, "%d-%m-%y").date())
        except ValueError:
            pass  # le site contient quelques dates impossibles, par exemple 10-20-00 pour Rungis
    return sorted(dates)


def choisir_dates(dates, mensuel):
    """Garde une date par mois (la dernière), ou une par semaine (la plus proche du mercredi)."""
    choisies = {}
    for jour in sorted(dates):
        if mensuel:
            choisies[(jour.year, jour.month)] = jour
        else:
            semaine = jour.isocalendar()[:2]
            if semaine not in choisies or abs(jour.weekday() - 2) < abs(choisies[semaine].weekday() - 2):
                choisies[semaine] = jour
    return sorted(choisies.values())


def bonne_page(lignes, jour, mensuel):
    """Vérifie que la date affichée est bien dans la semaine (ou le mois) demandée."""
    affichee = date.fromisoformat(lignes[0]["date_debut"])
    if mensuel:
        return (affichee.year, affichee.month) == (jour.year, jour.month)
    return affichee.isocalendar()[:2] == jour.isocalendar()[:2]


def collecter(code_marche, test=False):
    mensuel = code_marche in MARCHES_MENSUELS
    jours = choisir_dates([d for d in lister_dates(code_marche) if d >= DEBUT], mensuel)
    if test:
        jours = jours[-3:]
    print(f"Marché {code_marche} : {len(jours)} dates à récupérer")
    toutes_les_lignes, problemes = [], []
    for numero, jour in enumerate(jours, start=1):
        try:
            lignes = recuperer_semaine(code_marche, jour.strftime("%d-%m-%y"))
        except requests.RequestException as erreur:
            problemes.append(f"{jour} (erreur réseau, à relancer : {erreur})")
            continue
        if not lignes or not lignes[0]["date_debut"]:
            problemes.append(f"{jour} (page vide)")
        elif not bonne_page(lignes, jour, mensuel):
            problemes.append(f"{jour} (le site a renvoyé {lignes[0]['date_debut']})")
        else:
            toutes_les_lignes.extend(lignes)
        if numero % 50 == 0:
            print(f"  {numero}/{len(jours)}")
    print(f"  terminé : {len(toutes_les_lignes)} prix, {len(problemes)} dates écartées")
    for probleme in problemes:
        print(f"    - {probleme}")
    return pd.DataFrame(toutes_les_lignes, columns=COLONNES)


def nettoyer_marches(brut):
    """nettoyer() commun, et bio = True dans les marchés où tout est bio."""
    propre = nettoyer(brut)
    propre.loc[propre["code_marche"].isin(MARCHES_BIO), "bio"] = True
    return propre


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Collecte d'un fichier de prix du RNM")
    parser.add_argument("nom", choices=sorted(FICHIERS), help="le fichier à créer")
    parser.add_argument("--test", action="store_true", help="seulement les 3 dernières dates de chaque marché")
    args = parser.parse_args()

    os.makedirs("data/raw", exist_ok=True)
    os.makedirs("data/clean", exist_ok=True)
    suffixe = "_test" if args.test else ""
    brut = pd.concat([collecter(code, args.test) for code in FICHIERS[args.nom]], ignore_index=True)
    brut = brut.drop_duplicates(subset=CLE)
    if brut.empty:
        raise SystemExit("Aucun prix récupéré.")
    brut.to_csv(f"data/raw/{args.nom}_brut{suffixe}.csv", index=False, encoding="utf-8")
    propre = nettoyer_marches(brut)
    propre.to_csv(f"data/clean/{args.nom}{suffixe}.csv", index=False, encoding="utf-8")
    print(f"{args.nom} : {len(propre)} prix, du {propre['date_debut'].min().date()} "
          f"au {propre['date_debut'].max().date()}")
