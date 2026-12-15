"""Pilote RNM : cotations réelles de trois produits, comparées au kg TTC."""

import argparse
import time
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import requests

from common.nettoyage import nettoyer
from common.scraper_rnm import COLONNES, PAUSE_SECONDES, URL_PRIX, USER_AGENT, lire_page

RACINE = Path(__file__).resolve().parents[1]
PRODUITS = ("ail", "carotte", "poireau")
CLES = ["semaine", "produit", "origine", "bio"]
DETAILS = [
    "date_debut", "libelle_brut", "provenance", "variete", "conditionnement",
    "prix_ttc_kg",
]
MARCHES = {123: ("rungis", "HT"), 2502: ("gms", "TTC")}
COMPARABLE = "comparable selon les libellés"
EXPLORATOIRE = "exploratoire"
NON_COMPARABLE = "non comparable"


def charger_marche(session, code, jour_collecte, date_demandee=None):
    """GET pour la dernière page, POST pour une date ; Beautiful Soup est dans lire_page."""
    if date_demandee is None:
        reponse = session.get(f"{URL_PRIX}?M{code:04d}:MARCHE", timeout=30)
    else:
        reponse = session.post(URL_PRIX, data={"MARCHE": code, "DATE": date_demandee}, timeout=30)
    reponse.raise_for_status()
    # Le RNM et le scraper commun utilisent UTF-8. Ne pas deviner le codage page par page.
    html = reponse.content.decode("utf-8-sig")
    brut = pd.DataFrame(lire_page(html, code), columns=COLONNES)
    marche, taxe = MARCHES[code]
    if (brut.empty or brut["date_debut"].isna().any() or brut["date_debut"].nunique() != 1
            or not brut["marche"].str.contains(marche, case=False, regex=False).all()
            or not brut["taxe"].eq(taxe).all() or not brut["unite_page"].eq("kg").all()):
        raise ValueError(f"Marché {code} : page inattendue (marché, date, taxe ou unité).")
    brut["date_demandee"] = date_demandee
    brut["date_recuperation"] = jour_collecte
    print(f"Marché {code} | HTTP {reponse.status_code} | date demandée : "
          f"{date_demandee or 'dernière disponible'} | date RNM : {brut['date_debut'].iloc[0]}")
    return brut, reponse.content


def preparer_candidats(cotations):
    eligibles = cotations.loc[
        cotations["produit"].isin(PRODUITS)
        & cotations["unite"].eq("kg")
        & cotations["prix_ttc_kg"].gt(0)
        & cotations["origine"].isin(["France", "Import"])
    ]
    return eligibles[DETAILS + CLES[1:]].assign(
        semaine=eligibles["date_debut"].dt.to_period("W-SUN").dt.start_time
    )


def qualifier(paire):
    """Écarte les divergences explicites ; ne déduit rien d'une mention absente."""
    if paire.presence != "both":
        return ("gros seul" if paire.presence == "left_only" else "rayon seul",
                "aucune cotation éligible de l’autre côté")
    for champ in ("provenance", "variete", "conditionnement"):
        gros = getattr(paire, f"{champ}_gros")
        rayon = getattr(paire, f"{champ}_rayon")
        if gros and rayon and gros.casefold() != rayon.casefold():
            return NON_COMPARABLE, f"{champ} différent"
    if (paire.provenance_gros and (paire.variete_gros or paire.conditionnement_gros)
            and " ".join(paire.libelle_brut_gros.casefold().split())
            == " ".join(paire.libelle_brut_rayon.casefold().split())):
        return COMPARABLE, "même libellé et caractéristiques explicites"
    return EXPLORATOIRE, "identité du produit insuffisamment établie par les libellés"


def rapprocher(rungis, gms):
    bilan = preparer_candidats(rungis).merge(
        preparer_candidats(gms), on=CLES, how="outer", suffixes=("_gros", "_rayon"),
        indicator="presence",
    )
    decisions = [qualifier(paire) for paire in bilan.itertuples(index=False)]
    bilan[["statut", "motif"]] = pd.DataFrame(decisions, index=bilan.index, columns=["statut", "motif"])
    return bilan.drop(columns="presence")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--semaine", type=date.fromisoformat, metavar="AAAA-MM-JJ",
                        help="Lundi de la semaine RNM ; sans argument, dernière semaine GMS.")
    args = parser.parse_args()
    if args.semaine and args.semaine.weekday() != 0:
        parser.error("--semaine doit être un lundi")
    collecte = date.today().isoformat()
    with requests.Session() as session:
        session.headers.update({"User-Agent": USER_AGENT})
        demande_gms = args.semaine + timedelta(days=3) if args.semaine else None
        brut_gms, html_gms = charger_marche(
            session, 2502, collecte, demande_gms.strftime("%d-%m-%y") if demande_gms else None
        )
        lundi = date.fromisoformat(brut_gms["date_debut"].iloc[0])
        if lundi.weekday() != 0 or (args.semaine and lundi != args.semaine):
            raise ValueError(f"RNM : début de semaine GMS inattendu : {lundi}.")
        mercredi = lundi + timedelta(days=2)
        time.sleep(PAUSE_SECONDES)
        brut_rungis, html_rungis = charger_marche(session, 123, collecte, mercredi.strftime("%d-%m-%y"))
    date_rungis = date.fromisoformat(brut_rungis["date_debut"].iloc[0])
    if not lundi <= date_rungis < lundi + timedelta(days=7):
        raise ValueError(f"RNM : date Rungis {date_rungis} hors de la semaine GMS {lundi}.")
    if date_rungis != mercredi:
        print(f"Rungis a renvoyé le {date_rungis} au lieu du {mercredi} ; date affichée conservée.")

    rungis, gms = nettoyer(brut_rungis), nettoyer(brut_gms)
    bilan = rapprocher(rungis, gms)
    identifiant = f"{collecte}_s{lundi}"
    exports = {
        f"data/raw/rungis_echantillon_rnm_{identifiant}.csv": brut_rungis,
        f"data/raw/gms_echantillon_rnm_{identifiant}.csv": brut_gms,
        f"data/clean/rungis_echantillon_rnm_{identifiant}.csv": rungis,
        f"data/clean/gms_echantillon_rnm_{identifiant}.csv": gms,
        f"data/clean/rungis_rapprochement_s1_rnm_{identifiant}.csv": bilan,
    }
    for nom, table in exports.items():
        chemin = RACINE / nom
        chemin.parent.mkdir(parents=True, exist_ok=True)
        table.to_csv(chemin, index=False)
    dossier = RACINE / "data" / "cache_html" / f"pilote_{collecte}_{lundi}"
    dossier.mkdir(parents=True, exist_ok=True)
    for code, html in ((123, html_rungis), (2502, html_gms)):
        (dossier / f"{code}.html").write_bytes(html)
    print(f"Rungis : {len(rungis)} cotations propres | GMS : {len(gms)}")
    if bilan.empty:
        print("Aucune cotation éligible sur les produits cibles.")
    else:
        print(bilan.groupby(["produit", "statut"]).size().unstack(fill_value=0).to_string())


if __name__ == "__main__":
    main()
