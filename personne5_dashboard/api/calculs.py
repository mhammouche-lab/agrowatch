"""
Calculs AgroWatch, sans Streamlit et sans FastAPI (personne 5).

Ce fichier répond aux trois questions du projet. L'API (api/main.py) et la page
« Synthèse » du dashboard l'utilisent tous les deux : un seul endroit pour les calculs,
donc les mêmes chiffres partout. On peut aussi l'utiliser dans un notebook :

    from api.calculs import ecart_gros_rayon, saisonnalite, rappels
    ecart_gros_rayon(produits=["carotte"])

Données lues :
    - prix    : la base commune data/agrowatch.db (créée par  python common/base.py)
    - rappels : data/clean/rappels.csv (créé par  python scripts/api_rappels.py)

Règles reprises du projet (README, common/schema.md) :
    - on compare toujours prix_ttc_kg (Rungis est converti de HT en TTC par nettoyer()) ;
    - on garde seulement le conventionnel (hors bio) pour les écarts et les saisons ;
    - l'écart gros -> rayon n'est PAS la marge du magasin (transport, pertes, salaires).
"""

import os
import sys

import pandas as pd

DOSSIER_PROJET = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, DOSSIER_PROJET)

from common.base import CHEMIN_BASE, lire_prix  # noqa: E402
from api.categories import ajouter_categories  # noqa: E402

FICHIER_RAPPELS = os.path.join(DOSSIER_PROJET, "data", "clean", "rappels.csv")

STADE_GROS = "Grossistes"
STADE_RAYON = "Détail GMS"
STADE_BIO = "Détail magasins bio"

MOIS = ["janvier", "février", "mars", "avril", "mai", "juin",
        "juillet", "août", "septembre", "octobre", "novembre", "décembre"]

# Mêmes réglages que dashboard/page_prix_fruits.py (personne 1)
MIN_SEMAINES = 45   # une année compte pour la saisonnalité si elle a au moins 45 semaines
MIN_ANNEES = 3      # un mois compte s'il a des prix dans au moins 3 années

SOURCES = {
    "prix": "Source : FranceAgriMer - RNM (rnm.franceagrimer.fr). Traitement : projet AgroWatch.",
    "rappels": "Source : RappelConso V2, DGCCRF, data.economie.gouv.fr (Licence Ouverte 2.0).",
}


# ---------------------------------------------------------------------------
# 1. Lire les prix
# ---------------------------------------------------------------------------

def base_existe():
    return os.path.exists(CHEMIN_BASE)


def prix_au_kg(produits=None, stade=None, debut=None, fin=None, bio=False, origine=None):
    """Lignes de prix au kg (TTC), avec des filtres simples.

    bio : False = conventionnel seulement, True = bio seulement, None = les deux
    origine : "France", "Import" ou None (toutes)
    """
    df = lire_prix(produits=produits, stade=stade, debut=debut, fin=fin, au_kg=True,
                   chemin=CHEMIN_BASE)
    if bio is not None:
        df = df[df["bio"] == bio]
    if origine:
        df = df[df["origine"] == origine]
    return df


def semaine(dates):
    """Lundi de la semaine de chaque date.

    Le détail GMS est relevé par semaine (date = lundi), Rungis par jour (date = jour du marché).
    Pour les comparer, on ramène toutes les dates au lundi de leur semaine."""
    dates = pd.to_datetime(dates)
    return (dates - pd.to_timedelta(dates.dt.weekday, unit="D")).dt.normalize()


def prix_hebdo(df):
    """Un prix par produit, stade et semaine : la médiane des lignes (variétés, provenances)."""
    if df.empty:
        return pd.DataFrame(columns=["produit", "stade", "semaine", "prix_ttc_kg"])
    d = df.assign(semaine=semaine(df["date_debut"]))
    return d.groupby(["produit", "stade", "semaine"], as_index=False)["prix_ttc_kg"].median()


def liste_produits():
    """Chaque produit, avec les stades où il a des prix au kg et ses dates."""
    df = lire_prix(au_kg=True, chemin=CHEMIN_BASE)
    if df.empty:
        return pd.DataFrame(columns=["produit", "stades", "lignes", "du", "au"])
    resume = df.groupby("produit").agg(
        stades=("stade", lambda s: sorted(s.unique())),
        lignes=("prix_ttc_kg", "size"),
        du=("date_debut", "min"),
        au=("date_debut", "max"),
    ).reset_index()
    return resume


def derniers_prix(produits=None, bio=False):
    """Dernier prix connu de chaque produit à chaque stade (médiane de la dernière semaine)."""
    hebdo = prix_hebdo(prix_au_kg(produits=produits, bio=bio))
    if hebdo.empty:
        return hebdo
    idx = hebdo.groupby(["produit", "stade"])["semaine"].idxmax()
    return hebdo.loc[idx].sort_values(["produit", "stade"]).reset_index(drop=True)


# ---------------------------------------------------------------------------
# 2. Question 1 : de combien le prix augmente-t-il entre le gros et le rayon ?
# ---------------------------------------------------------------------------

def ecart_gros_rayon(produits=None, debut=None, fin=None, origine=None):
    """Semaine par semaine : prix de gros (Rungis, converti en TTC) et prix en rayon (GMS).

    Renvoie une ligne par produit et par semaine où les DEUX prix existent :
    produit, semaine, prix_gros, prix_rayon, ecart_euros, ecart_pct, coefficient
    (coefficient 2.0 = le rayon est 2 fois plus cher que le gros)."""
    df = prix_au_kg(produits=produits, debut=debut, fin=fin, bio=False, origine=origine)
    df = df[df["stade"].isin([STADE_GROS, STADE_RAYON])]
    hebdo = prix_hebdo(df)
    if hebdo.empty:
        return pd.DataFrame(columns=["produit", "semaine", "prix_gros", "prix_rayon",
                                     "ecart_euros", "ecart_pct", "coefficient"])
    large = hebdo.pivot_table(index=["produit", "semaine"], columns="stade",
                              values="prix_ttc_kg").reset_index()
    if STADE_GROS not in large or STADE_RAYON not in large:
        return pd.DataFrame(columns=["produit", "semaine", "prix_gros", "prix_rayon",
                                     "ecart_euros", "ecart_pct", "coefficient"])
    large = large.rename(columns={STADE_GROS: "prix_gros", STADE_RAYON: "prix_rayon"})
    large = large.dropna(subset=["prix_gros", "prix_rayon"])
    large["ecart_euros"] = (large["prix_rayon"] - large["prix_gros"]).round(2)
    large["ecart_pct"] = ((large["prix_rayon"] / large["prix_gros"] - 1) * 100).round(1)
    large["coefficient"] = (large["prix_rayon"] / large["prix_gros"]).round(2)
    large.columns.name = None
    return large[["produit", "semaine", "prix_gros", "prix_rayon",
                  "ecart_euros", "ecart_pct", "coefficient"]].sort_values(["produit", "semaine"])


def resume_ecart(ecart):
    """Une ligne par produit : écart moyen sur toute la période choisie."""
    if ecart.empty:
        return pd.DataFrame(columns=["produit", "semaines", "prix_gros_moyen", "prix_rayon_moyen",
                                     "ecart_euros_moyen", "ecart_pct_median", "coefficient_median"])
    r = ecart.groupby("produit").agg(
        semaines=("semaine", "nunique"),
        prix_gros_moyen=("prix_gros", "mean"),
        prix_rayon_moyen=("prix_rayon", "mean"),
        ecart_euros_moyen=("ecart_euros", "mean"),
        ecart_pct_median=("ecart_pct", "median"),
        coefficient_median=("coefficient", "median"),
    ).round(2).reset_index()
    return r.sort_values("ecart_pct_median", ascending=False)


# ---------------------------------------------------------------------------
# 3. Question 2 : quand faut-il acheter ?
# ---------------------------------------------------------------------------

def saisonnalite(produits=None, stade=STADE_RAYON):
    """Indice de prix par mois (100 = prix moyen de l'année), même méthode que la personne 1.

    Renvoie une ligne par produit et par mois : produit, mois, nom_mois, indice, ecart_pct, nb_annees
    (ecart_pct = -12 veut dire « 12 % moins cher que la moyenne de l'année »)."""
    colonnes = ["produit", "mois", "nom_mois", "indice", "ecart_pct", "nb_annees"]
    df = prix_au_kg(produits=produits, stade=stade, bio=False)
    if df.empty:
        return pd.DataFrame(columns=colonnes)
    semaines_par_annee = df.groupby(df["date_debut"].dt.year)["date_debut"].nunique()
    completes = semaines_par_annee[semaines_par_annee >= MIN_SEMAINES].index

    h = prix_hebdo(df)
    h["annee"] = h["semaine"].dt.year
    h["mois"] = h["semaine"].dt.month
    h = h[h["annee"].isin(completes)].copy()
    if h.empty:
        return pd.DataFrame(columns=colonnes)
    h["indice"] = 100 * h["prix_ttc_kg"] / h.groupby(["produit", "annee"])["prix_ttc_kg"].transform("mean")
    par_mois = h.groupby(["produit", "annee", "mois"], as_index=False)["indice"].mean()
    saison = par_mois.groupby(["produit", "mois"]).agg(
        indice=("indice", "mean"), nb_annees=("annee", "nunique")).reset_index()
    saison = saison[saison["nb_annees"] >= MIN_ANNEES].copy()
    saison["indice"] = saison["indice"].round(1)
    saison["ecart_pct"] = (saison["indice"] - 100).round(1)
    saison["nom_mois"] = saison["mois"].map(lambda m: MOIS[m - 1])
    return saison[colonnes].sort_values(["produit", "mois"]).reset_index(drop=True)


def meilleurs_mois(saison, combien=3):
    """Pour chaque produit, les `combien` mois les moins chers et le mois le plus cher."""
    lignes = []
    for produit, s in saison.groupby("produit"):
        s = s.sort_values("indice")
        lignes.append({
            "produit": produit,
            "mois_moins_chers": list(s["nom_mois"].head(combien)),
            "gain_meilleur_mois_pct": float(-s["ecart_pct"].iloc[0]),
            "mois_le_plus_cher": s["nom_mois"].iloc[-1],
            "surcout_pire_mois_pct": float(s["ecart_pct"].iloc[-1]),
        })
    return pd.DataFrame(lignes)


def conseil_achat(produit, stade=STADE_RAYON):
    """Faut-il acheter maintenant ? Compare le dernier prix au prix habituel
    à la même période (± 2 semaines) des 3 années précédentes, comme la page fruits."""
    df = prix_au_kg(produits=[produit], stade=stade, bio=False)
    hebdo = prix_hebdo(df)
    if hebdo.empty:
        return None
    hebdo["annee"] = hebdo["semaine"].dt.year
    dernier = hebdo.sort_values("semaine").iloc[-1]
    jour = dernier["semaine"].day_of_year
    avant = hebdo[hebdo["annee"].between(dernier["annee"] - 3, dernier["annee"] - 1)]
    proches = avant[(avant["semaine"].dt.day_of_year - jour).abs() <= 14]
    habituel = float(proches["prix_ttc_kg"].median()) if len(proches) else None
    ecart = round((dernier["prix_ttc_kg"] / habituel - 1) * 100, 1) if habituel else None

    if ecart is None:
        verdict = "Pas assez d'historique pour comparer."
    elif ecart <= -5:
        verdict = "Bon moment pour acheter : moins cher que d'habitude à cette période."
    elif ecart >= 5:
        verdict = "Plutôt attendre ou choisir un autre produit : plus cher que d'habitude."
    else:
        verdict = "Prix normal pour la saison."

    saison = saisonnalite([produit], stade=stade)
    meilleurs = meilleurs_mois(saison)
    return {
        "produit": produit,
        "stade": stade,
        "semaine": dernier["semaine"].date().isoformat(),
        "prix_ttc_kg": round(float(dernier["prix_ttc_kg"]), 2),
        "prix_habituel": round(habituel, 2) if habituel else None,
        "ecart_pct": ecart,
        "verdict": verdict,
        "mois_moins_chers": meilleurs["mois_moins_chers"].iloc[0] if len(meilleurs) else [],
        "mois_le_plus_cher": meilleurs["mois_le_plus_cher"].iloc[0] if len(meilleurs) else None,
    }


# ---------------------------------------------------------------------------
# 4. Question 3 : où trouver les rappels officiels ?
# ---------------------------------------------------------------------------

def rappels_existent():
    return os.path.exists(FICHIER_RAPPELS)


def rappels(depuis=None, jusqu_a=None, texte=None, motif=None, type_risque=None):
    """Les rappels de data/clean/rappels.csv, du plus récent au plus ancien.

    texte : cherche dans le produit et la marque (sans tenir compte des majuscules)
    motif : cherche dans le motif du rappel
    type_risque : une des 7 familles de api/categories.py, ex. « Pesticides »

    Les colonnes type_risque et famille (api/categories.py) sont ajoutées si besoin."""
    if not rappels_existent():
        raise FileNotFoundError(f"{FICHIER_RAPPELS} absent : lancez  python scripts/api_rappels.py")
    df = pd.read_csv(FICHIER_RAPPELS, encoding="utf-8-sig", dtype=str).fillna("")
    df["date_publication"] = pd.to_datetime(df["date_publication"], errors="coerce")
    # anciens fichiers : la colonne s'appelait « risques »
    if "risque" not in df.columns and "risques" in df.columns:
        df = df.rename(columns={"risques": "risque"})
    df = ajouter_categories(df)  # colonnes type_risque et famille (api/categories.py)
    if depuis:
        df = df[df["date_publication"] >= pd.to_datetime(depuis)]
    if jusqu_a:
        df = df[df["date_publication"] <= pd.to_datetime(jusqu_a)]
    if texte:
        cherche = df["produit"].str.contains(texte, case=False, regex=False) | \
                  df["marque"].str.contains(texte, case=False, regex=False)
        df = df[cherche]
    if motif:
        df = df[df["motif"].str.contains(motif, case=False, regex=False)]
    if type_risque:
        df = df[df["type_risque"].str.lower() == type_risque.lower()]
    return df.sort_values("date_publication", ascending=False).reset_index(drop=True)


def stats_rappels(df, top=10):
    """Chiffres clés des rappels : total, par mois, motifs et risques les plus fréquents."""
    par_mois = (df.dropna(subset=["date_publication"])
                  .groupby(df["date_publication"].dt.to_period("M")).size())
    def compter(colonne):
        if colonne not in df.columns:
            return {}
        valeurs = df[colonne].str.strip()
        return valeurs[valeurs != ""].value_counts().head(top).to_dict()
    return {
        "total": int(len(df)),
        "du": df["date_publication"].min().date().isoformat() if len(df) else None,
        "au": df["date_publication"].max().date().isoformat() if len(df) else None,
        "par_mois": {str(k): int(v) for k, v in par_mois.items()},
        "motifs": compter("motif"),
        "risques": compter("risque"),
        "marques": compter("marque"),
        "types_risque": compter("type_risque"),
        "familles": compter("famille"),
    }


def faits_rappels(df):
    """Les enseignements clés des rappels, calculés à partir des données.

    Renvoie une liste de dicts {chiffre, texte} : le chiffre s'affiche en grand,
    le texte l'explique. Si les données changent, les phrases changent aussi."""
    faits = []
    df = df.dropna(subset=["date_publication"])
    if len(df) < 10:
        return faits

    # 1. Le risque n°1
    types = df["type_risque"].value_counts()
    faits.append({"chiffre": f"{100 * types.iloc[0] / len(df):.0f} %",
                  "texte": f"des rappels sont dus à : {types.index[0].lower()}. C'est la cause n°1."})

    # 2. Les familles de produits où une cause domine nettement (plus de la moitié)
    dominantes = []
    for famille, groupe in df.groupby("famille"):
        if famille == "Autres" or len(groupe) < 10:
            continue
        top = groupe["type_risque"].value_counts()
        part = top.iloc[0] / len(groupe)
        if part >= 0.5:
            dominantes.append((part, famille, top.index[0], top.iloc[0], len(groupe)))
    for part, famille, cause, n, total in sorted(dominantes, reverse=True):
        faits.append({"chiffre": f"{100 * part:.0f} %",
                      "texte": f"des rappels « {famille.lower()} » viennent de : {cause.lower()} "
                               f"({n} sur {total})."})

    # 3. L'évolution entre la première et la dernière année complète
    par_an = df.groupby(df["date_publication"].dt.year).size()
    completes = par_an[par_an.index < df["date_publication"].max().year]
    if df["date_publication"].min().month > 1:      # première année incomplète : on l'enlève
        completes = completes.iloc[1:]
    if len(completes) >= 2:
        hausse = 100 * (completes.iloc[-1] / completes.iloc[0] - 1)
        faits.append({"chiffre": f"{hausse:+.0f} %".replace("-", "−"),
                      "texte": f"d'évolution du nombre de rappels entre {completes.index[0]} ({completes.iloc[0]}) "
                               f"et {completes.index[-1]} ({completes.iloc[-1]})."})

    # 4. Le rythme
    semaines = max((df["date_publication"].max() - df["date_publication"].min()).days / 7, 1)
    faits.append({"chiffre": f"{len(df) / semaines:.1f}".replace(".", ","),
                  "texte": "rappels de fruits ou légumes par semaine en moyenne, en France."})

    # 5. Le mois de l'année où il y a le plus de rappels
    par_mois = df.groupby(df["date_publication"].dt.month).size()
    faits.append({"chiffre": MOIS[par_mois.idxmax() - 1].capitalize(),
                  "texte": f"est le mois qui compte le plus de rappels, toutes années confondues "
                           f"({par_mois.max()})."})
    return faits
