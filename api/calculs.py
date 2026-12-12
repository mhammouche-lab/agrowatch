import os
import sys

import pandas as pd

DOSSIER_PROJET = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, DOSSIER_PROJET)

from common.base import CHEMIN_BASE, lire_prix

FICHIER_RAPPELS = os.path.join(DOSSIER_PROJET, "data", "clean", "rappels.csv")

STADE_GROS = "Grossistes"
STADE_RAYON = "Détail GMS"

VILLES = {
    "Rungis": [123],
    "Lyon": [95, 97],
    "Lille": [108],
    "Avignon": [30],
    "Bordeaux": [71],
    "Marseille": [52],
    "Nantes": [110],
    "Nice": [31],
    "Strasbourg": [27],
    "Toulouse": [66],
}

MOIS = ["janvier", "février", "mars", "avril", "mai", "juin",
        "juillet", "août", "septembre", "octobre", "novembre", "décembre"]

MIN_SEMAINES = 45
MIN_ANNEES = 3


def base_existe():
    return os.path.exists(CHEMIN_BASE)


def lundi(dates):
    dates = pd.to_datetime(dates)
    return (dates - pd.to_timedelta(dates.dt.weekday, unit="D")).dt.normalize()


def prix_ville(ville, produits=None):
    morceaux = []
    for code in VILLES[ville]:
        morceaux.append(lire_prix(produits=produits, code_marche=code, au_kg=True, chemin=CHEMIN_BASE))
    df = pd.concat(morceaux)
    df = df[df["bio"] == False]
    return df


def prix_par_semaine(df):
    df = df.copy()
    df["semaine"] = lundi(df["date_debut"])
    return df.groupby(["produit", "semaine"], as_index=False)["prix_ttc_kg"].median()


def ecart_gros_rayon(produits=None, ville="Rungis"):
    colonnes = ["produit", "semaine", "prix_gros", "prix_rayon", "ecart_euros", "ecart_pct", "coefficient"]
    rayon = lire_prix(produits=produits, stade=STADE_RAYON, au_kg=True, chemin=CHEMIN_BASE)
    rayon = rayon[rayon["bio"] == False]
    gros = prix_ville(ville, produits)
    if rayon.empty or gros.empty:
        return pd.DataFrame(columns=colonnes)

    rayon = prix_par_semaine(rayon).rename(columns={"prix_ttc_kg": "prix_rayon"})
    gros = prix_par_semaine(gros).rename(columns={"prix_ttc_kg": "prix_gros"})
    ecart = gros.merge(rayon, on=["produit", "semaine"])

    ecart["ecart_euros"] = (ecart["prix_rayon"] - ecart["prix_gros"]).round(2)
    ecart["ecart_pct"] = ((ecart["prix_rayon"] / ecart["prix_gros"] - 1) * 100).round(1)
    ecart["coefficient"] = (ecart["prix_rayon"] / ecart["prix_gros"]).round(2)
    return ecart[colonnes].sort_values(["produit", "semaine"])


def resume_ecart(ecart):
    resume = ecart.groupby("produit").agg(
        semaines=("semaine", "nunique"),
        prix_gros_moyen=("prix_gros", "mean"),
        prix_rayon_moyen=("prix_rayon", "mean"),
        ecart_euros_moyen=("ecart_euros", "mean"),
        ecart_pct_median=("ecart_pct", "median"),
        coefficient_median=("coefficient", "median"),
    )
    resume = resume.round(2).reset_index()
    return resume.sort_values("ecart_pct_median", ascending=False)


def saisonnalite(produits=None):
    colonnes = ["produit", "mois", "nom_mois", "indice", "ecart_pct", "nb_annees"]
    df = lire_prix(produits=produits, stade=STADE_RAYON, au_kg=True, chemin=CHEMIN_BASE)
    df = df[df["bio"] == False]
    if df.empty:
        return pd.DataFrame(columns=colonnes)

    semaines_par_annee = df.groupby(df["date_debut"].dt.year)["date_debut"].nunique()
    annees_completes = semaines_par_annee[semaines_par_annee >= MIN_SEMAINES].index

    hebdo = prix_par_semaine(df)
    hebdo["annee"] = hebdo["semaine"].dt.year
    hebdo["mois"] = hebdo["semaine"].dt.month
    hebdo = hebdo[hebdo["annee"].isin(annees_completes)].copy()
    if hebdo.empty:
        return pd.DataFrame(columns=colonnes)

    moyenne_annee = hebdo.groupby(["produit", "annee"])["prix_ttc_kg"].transform("mean")
    hebdo["indice"] = 100 * hebdo["prix_ttc_kg"] / moyenne_annee
    par_mois = hebdo.groupby(["produit", "annee", "mois"], as_index=False)["indice"].mean()
    saison = par_mois.groupby(["produit", "mois"]).agg(indice=("indice", "mean"),
                                                        nb_annees=("annee", "nunique")).reset_index()
    saison = saison[saison["nb_annees"] >= MIN_ANNEES].copy()
    saison["indice"] = saison["indice"].round(1)
    saison["ecart_pct"] = (saison["indice"] - 100).round(1)
    saison["nom_mois"] = [MOIS[m - 1] for m in saison["mois"]]
    return saison[colonnes].reset_index(drop=True)


def conseil_achat(produit):
    df = lire_prix(produits=[produit], stade=STADE_RAYON, au_kg=True, chemin=CHEMIN_BASE)
    df = df[df["bio"] == False]
    if df.empty:
        return None

    hebdo = prix_par_semaine(df)
    hebdo["annee"] = hebdo["semaine"].dt.year
    dernier = hebdo.sort_values("semaine").iloc[-1]
    jour = dernier["semaine"].day_of_year
    avant = hebdo[(hebdo["annee"] >= dernier["annee"] - 3) & (hebdo["annee"] < dernier["annee"])]
    proches = avant[(avant["semaine"].dt.day_of_year - jour).abs() <= 14]

    habituel = None
    ecart = None
    if len(proches) > 0:
        habituel = round(float(proches["prix_ttc_kg"].median()), 2)
        ecart = round((dernier["prix_ttc_kg"] / habituel - 1) * 100, 1)

    if ecart is None:
        verdict = "Pas assez d'historique pour comparer."
    elif ecart <= -5:
        verdict = "Bon moment pour acheter : moins cher que d'habitude à cette période."
    elif ecart >= 5:
        verdict = "Plutôt attendre : plus cher que d'habitude à cette période."
    else:
        verdict = "Prix normal pour la saison."

    saison = saisonnalite([produit]).sort_values("indice")
    return {
        "produit": produit,
        "semaine": dernier["semaine"].strftime("%Y-%m-%d"),
        "prix_ttc_kg": round(float(dernier["prix_ttc_kg"]), 2),
        "prix_habituel": habituel,
        "ecart_pct": ecart,
        "verdict": verdict,
        "mois_moins_chers": list(saison["nom_mois"].head(3)),
    }


def rappels_existent():
    return os.path.exists(FICHIER_RAPPELS)


def rappels(texte=None):
    df = pd.read_csv(FICHIER_RAPPELS, encoding="utf-8-sig", dtype=str).fillna("")
    df["date_publication"] = pd.to_datetime(df["date_publication"], errors="coerce")
    if texte:
        dans_produit = df["produit"].str.contains(texte, case=False, regex=False)
        dans_marque = df["marque"].str.contains(texte, case=False, regex=False)
        df = df[dans_produit | dans_marque]
    return df.sort_values("date_publication", ascending=False).reset_index(drop=True)
