"""Collecte les cotations RNM et teste le rapprochement de trois produits."""

import time
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

from common.nettoyage import nettoyer
from common.scraper_rnm import COLONNES, PAUSE_SECONDES, URL_PRIX, USER_AGENT, lire_page

RACINE = Path(__file__).resolve().parents[1]
PRODUITS = ("ail", "carotte", "poireau")
CLES = ["semaine", "produit", "origine", "bio"]


def charger_marche(session, code_marche, date_recuperation, date_demandee=None):
    """Lit la cotation courante ou envoie une date au formulaire RNM."""
    if date_demandee is None:
        url = f"{URL_PRIX}?M{code_marche:04d}:MARCHE"
        reponse = session.get(url, timeout=30)
    else:
        url = URL_PRIX
        formulaire = {"MARCHE": code_marche, "DATE": date_demandee}
        reponse = session.post(url, data=formulaire, timeout=30)
    reponse.raise_for_status()

    # Le sélecteur repère la première cellule d'en-tête des cotations.
    page = BeautifulSoup(reponse.content, "html.parser")
    entete = page.select_one("th.thcot")
    if entete is None:
        raise ValueError(f"En-tête de cotation absent sur {url}")
    print(f"Marché {code_marche} | HTTP {reponse.status_code} | {entete.get_text(' ', strip=True)}")

    # Le parseur commun lit le détail des lignes et la date affichée par le RNM.
    lignes = lire_page(reponse.content, code_marche)
    if not lignes or any(ligne["date_debut"] is None for ligne in lignes):
        raise ValueError(f"Aucune cotation exploitable ou date illisible sur {url}")

    cotations = pd.DataFrame(lignes, columns=COLONNES)
    cotations["date_demandee"] = date_demandee
    cotations["date_recuperation"] = date_recuperation
    return nettoyer(cotations)


def preparer_candidats(cotations):
    """Retient les lignes au kg avec un prix TTC et une origine renseignés."""
    eligibles = cotations.loc[
        cotations["produit"].isin(PRODUITS)
        & cotations["unite"].eq("kg")
        & cotations["prix_ttc_kg"].notna()
        & cotations["origine"].isin(["France", "Import"])
    ].copy()
    # W-SUN signifie que la semaine se termine le dimanche et commence le lundi.
    eligibles["semaine"] = eligibles["date_debut"].dt.to_period("W-SUN").dt.start_time
    return eligibles[CLES + ["date_debut", "libelle_brut", "prix_ttc_kg"]]


def main():
    date_recuperation = date.today().isoformat()
    with requests.Session() as session:
        session.headers.update({"User-Agent": USER_AGENT})
        gms = charger_marche(session, 2502, date_recuperation)
        lundi_gms = gms["date_debut"].iloc[0].to_period("W-SUN").start_time
        mercredi = lundi_gms + timedelta(days=2)
        time.sleep(PAUSE_SECONDES)
        rungis = charger_marche(session, 123, date_recuperation, mercredi.strftime("%d-%m-%y"))

    date_rungis = rungis["date_debut"].iloc[0]
    if date_rungis.to_period("W-SUN").start_time != lundi_gms:
        raise ValueError(f"Rungis a renvoyé le {date_rungis:%d/%m/%Y}, hors de la semaine GMS.")

    colonnes = ["date_debut", "libelle_brut", "unite", "taxe", "prix_moyen", "prix_ttc_kg"]
    for marche, cotations in [("Rungis (gros)", rungis), ("GMS (rayon)", gms)]:
        extrait = cotations.loc[cotations["produit"].isin(PRODUITS), colonnes]
        print(f"\n{marche}")
        print(extrait.to_string(index=False))

    # Une jointure externe garde aussi les lignes présentes sur un seul marché.
    bilan = preparer_candidats(rungis).merge(
        preparer_candidats(gms), on=CLES, how="outer",
        suffixes=("_gros", "_rayon"), indicator=True,
    )
    bilan["statut"] = bilan.pop("_merge").map({
        "left_only": "gros seul",
        "right_only": "rayon seul",
        "both": "candidat à vérifier sur les libellés",
    })
    for produit in PRODUITS:
        paires = bilan.loc[bilan["produit"].eq(produit), "statut"]
        nombre = paires.eq("candidat à vérifier sur les libellés").sum()
        print(f"{produit} : {nombre} paire(s) candidate(s)")

    dossier = RACINE / "data" / "clean"
    dossier.mkdir(parents=True, exist_ok=True)
    rungis.to_csv(dossier / f"rungis_echantillon_rnm_{date_recuperation}.csv", index=False)
    bilan.to_csv(dossier / f"rungis_rapprochement_s1_rnm_{date_recuperation}.csv", index=False)


if __name__ == "__main__":
    main()
