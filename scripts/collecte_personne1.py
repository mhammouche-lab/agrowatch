"""
Personne 1 : collecte de la viande en grande surface et des grossistes (œufs, produits laitiers, fleurs).

Lancer depuis le dossier du projet :
    python -m scripts.collecte_personne1

Au lieu de deviner les dates, on demande d'abord au site la liste de toutes les dates du marché
(le lien « toutes les dates du marché »). Puis on en garde une par semaine, ou une par mois
pour les marchés mensuels. Si le script s'arrête, il suffit de le relancer : les pages déjà
téléchargées sont relues depuis data/cache_html/.

Fichiers créés (jamais envoyés sur GitHub) :
    data/raw/<nom>_brut.csv    tableau brut du scraper
    data/clean/<nom>.csv       tableau propre (format de common/schema.md)
"""

import os
import re
import time
from datetime import date, datetime

import pandas as pd
import requests

from common.nettoyage import nettoyer
from common.scraper_rnm import COLONNES, PAUSE_SECONDES, URL_PRIX, recuperer_semaine, session

DEBUT = date(2015, 1, 1)

# Nom du fichier -> marchés qu'il contient
FICHIERS = {
    "gms_viande": [2501],
    "grossistes_oeufs_laitiers_fleurs": [1458, 122, 155, 3017],
}
MARCHES_MENSUELS = {155, 3017}


def lister_dates(code_marche):
    """Demande au site toutes les dates publiées pour un marché."""
    reponse = session.post(URL_PRIX, data={"MARCHE_DATE": code_marche}, timeout=30)
    reponse.raise_for_status()
    time.sleep(PAUSE_SECONDES)
    textes = re.findall(r">\s*(\d{2}-\d{2}-\d{2})\s*<", reponse.text)
    return sorted({datetime.strptime(t, "%d-%m-%y").date() for t in textes})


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


def collecter(code_marche):
    mensuel = code_marche in MARCHES_MENSUELS
    jours = choisir_dates([d for d in lister_dates(code_marche) if d >= DEBUT], mensuel)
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


if __name__ == "__main__":
    os.makedirs("data/raw", exist_ok=True)
    os.makedirs("data/clean", exist_ok=True)
    for nom, codes in FICHIERS.items():
        brut = pd.concat([collecter(code) for code in codes], ignore_index=True)
        brut = brut.drop_duplicates(subset=["date_debut", "code_marche", "libelle_brut"])
        brut.to_csv(f"data/raw/{nom}_brut.csv", index=False, encoding="utf-8")
        propre = nettoyer(brut)
        propre.to_csv(f"data/clean/{nom}.csv", index=False, encoding="utf-8")
        print(f"{nom} : {len(propre)} prix, du {propre['date_debut'].min().date()} "
              f"au {propre['date_debut'].max().date()}\n")
