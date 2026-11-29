"""
Page « Prix des fruits » du dashboard (personne 1).

Lancer la page seule (depuis le dossier du projet, après  python common/base.py) :
    streamlit run dashboard/page_prix_fruits.py

Dans l'application complète (dashboard/app.py, personne 5) :
    from dashboard.page_prix_fruits import afficher
    afficher()

Données : table prix de data/agrowatch.db, marché RNM 2503 (fruits en grande surface),
prix en € TTC le kg uniquement.
"""

import os
import sys

import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.base import CHEMIN_BASE, lire_prix
from common.style import COULEURS, PLOTLY_TEMPLATE

CODE_MARCHE = 2503
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin",
        "juil.", "août", "sept.", "oct.", "nov.", "déc."]
FRUITS_SUIVIS = ["pomme", "poire", "clémentine", "fraise"]  # les fruits des 10 produits du projet
MIN_SEMAINES = 45  # une année compte pour la saisonnalité si elle a au moins 45 semaines de relevés
MIN_ANNEES = 3     # un mois n'est affiché que s'il a des prix dans au moins 3 années


# ---------------------------------------------------------------------------
# Calculs (sans Streamlit, réutilisables dans un notebook)
# ---------------------------------------------------------------------------

def prix_hebdo(df):
    """Un prix par fruit et par semaine : la médiane des lignes (variétés, provenances)."""
    hebdo = df.groupby(["produit", "date_debut"], as_index=False)["prix_ttc_kg"].median()
    hebdo["annee"] = hebdo["date_debut"].dt.year
    hebdo["mois"] = hebdo["date_debut"].dt.month
    return hebdo


def couper_les_trous(hebdo, jours=21):
    """Ajoute une ligne vide là où un fruit n'a pas de prix pendant plus de 3 semaines
    (hors saison, Covid 2020) : la courbe s'interrompt au lieu de tracer un trait droit."""
    morceaux = []
    for _, serie in hebdo.sort_values("date_debut").groupby("produit"):
        trous = serie[serie["date_debut"].diff().dt.days > jours]
        vides = trous[["produit", "date_debut"]].copy()
        vides["date_debut"] = vides["date_debut"] - pd.Timedelta(days=1)
        morceaux += [serie, vides]
    return pd.concat(morceaux).sort_values(["produit", "date_debut"])


def indice_par_mois(hebdo, semaines_par_annee):
    """Même méthode que analyses/1_saisonnalite_fruits.ipynb :
    prix / moyenne de l'année (100 = prix moyen), moyenne par mois sur les années complètes."""
    completes = semaines_par_annee[semaines_par_annee >= MIN_SEMAINES].index
    h = hebdo[hebdo["annee"].isin(completes)].copy()
    if h.empty:
        return pd.DataFrame(columns=["produit", "mois", "indice", "nb_annees"])
    h["indice"] = 100 * h["prix_ttc_kg"] / h.groupby(["produit", "annee"])["prix_ttc_kg"].transform("mean")
    par_mois = h.groupby(["produit", "annee", "mois"], as_index=False)["indice"].mean()
    saison = par_mois.groupby(["produit", "mois"]).agg(
        indice=("indice", "mean"), nb_annees=("annee", "nunique")).reset_index()
    return saison[saison["nb_annees"] >= MIN_ANNEES]


def comparaison_semaine(hebdo, produit):
    """Dernier prix connu du fruit, comparé à la même période des 3 années précédentes
    (semaines à ± 2 semaines de la même date). Renvoie un dict, ou None.

    On s'arrête à 3 ans : avec l'inflation, comparer à 2015 donnerait toujours « plus cher »."""
    serie = hebdo[hebdo["produit"] == produit].sort_values("date_debut")
    if serie.empty:
        return None
    dernier = serie.iloc[-1]
    jour_annee = dernier["date_debut"].day_of_year
    avant = serie[serie["annee"].between(dernier["annee"] - 3, dernier["annee"] - 1)]
    proches = avant[(avant["date_debut"].dt.day_of_year - jour_annee).abs() <= 14]
    habituel = proches["prix_ttc_kg"].median() if len(proches) else None
    return {
        "date": dernier["date_debut"],
        "prix": dernier["prix_ttc_kg"],
        "habituel": habituel,
        "ecart_pct": (dernier["prix_ttc_kg"] / habituel - 1) * 100 if habituel else None,
        "nb_annees": proches["annee"].nunique(),
    }


# ---------------------------------------------------------------------------
# Chargement des données
# ---------------------------------------------------------------------------

@st.cache_data
def charger():
    df = lire_prix(code_marche=CODE_MARCHE, au_kg=True)
    semaines_par_annee = df.groupby(df["date_debut"].dt.year)["date_debut"].nunique()
    return df, semaines_par_annee


def _filtres_communs(df):
    """Filtres bio / origine de la personne 3 (dashboard/filtres.py), s'ils sont déjà dans main.

    Sans ces filtres, on garde seulement le conventionnel (hors bio), comme le notebook
    1_saisonnalite_fruits : mélanger bio et conventionnel fausserait les prix et les mois."""
    try:
        from dashboard.filtres import afficher_filtres
    except ImportError:
        st.caption("Prix conventionnels (hors bio).")
        return df[~df["bio"]]
    df = afficher_filtres(df, cle="fruits")
    if df["bio"].nunique() > 1:
        st.caption("⚠️ Bio et conventionnel sont mélangés : choisissez « Bio » ou « Conventionnel » "
                   "dans les filtres pour des prix et des mois comparables.")
    return df


# ---------------------------------------------------------------------------
# La page
# ---------------------------------------------------------------------------

def afficher():
    st.title("🍎 Prix des fruits en grande surface")
    st.caption("Prix moyens relevés chaque semaine en supermarché, en € TTC le kg.")

    if not os.path.exists(CHEMIN_BASE):
        st.error("La base n'existe pas encore. Dans le terminal, lancez : `python common/base.py`")
        return
    df, semaines_par_annee = charger()
    if df.empty:
        st.warning("Aucun prix de fruits dans la base : ajoutez `data/clean/gms_fruits.csv` "
                   "puis relancez `python common/base.py`.")
        return
    date_donnees = pd.to_datetime(df["date_recuperation"]).max().strftime("%d/%m/%Y")

    # --- Choix de l'utilisateur ---
    df = _filtres_communs(df)
    fruits = sorted(df["produit"].dropna().unique())
    defaut = [f for f in FRUITS_SUIVIS if f in fruits] or fruits[:1]
    choix = st.multiselect("Fruits", fruits, default=defaut)
    if not choix:
        st.info("Choisissez au moins un fruit.")
        return
    annee_min, annee_max = int(df["date_debut"].dt.year.min()), int(df["date_debut"].dt.year.max())
    periode = st.slider("Période", annee_min, annee_max, (annee_min, annee_max))

    hebdo = prix_hebdo(df[df["produit"].isin(choix)])
    if hebdo.empty:
        st.info("Pas de prix pour ce choix (filtres trop stricts ?).")
        return

    # --- 1. Où en est le prix cette semaine ? ---
    st.subheader("Cette semaine, c'est cher ou pas ?")
    colonnes = st.columns(min(len(choix), 4))
    derniere_semaine = hebdo["date_debut"].max()
    for i, produit in enumerate(choix):
        c = comparaison_semaine(hebdo, produit)
        if c is None:
            continue
        ecart = f"{c['ecart_pct']:+.0f} % vs d'habitude" if c["ecart_pct"] is not None else None
        # Un fruit qui n'est plus relevé depuis plus de 3 semaines est hors saison
        quand = "hors saison" if (derniere_semaine - c["date"]).days > 21 else f"{c['date']:%d/%m/%Y}"
        colonnes[i % len(colonnes)].metric(
            f"{produit.capitalize()} ({quand})", f"{c['prix']:.2f} €/kg",
            ecart, delta_color="inverse",
            help=f"Dernier relevé le {c['date']:%d/%m/%Y}. « D'habitude » = prix médian à la même "
                 f"période les 3 années précédentes ({c['nb_annees']} années).")

    # --- 2. Évolution ---
    st.subheader("Évolution du prix")
    sur_periode = couper_les_trous(hebdo[hebdo["annee"].between(*periode)])
    fig = px.line(sur_periode, x="date_debut", y="prix_ttc_kg", color="produit",
                  labels={"date_debut": "", "prix_ttc_kg": "€ TTC / kg", "produit": "Fruit"},
                  template=PLOTLY_TEMPLATE)
    fig.update_traces(line_width=1.6)
    st.plotly_chart(fig, width="stretch")
    st.caption("Médiane de la semaine, toutes variétés et provenances confondues. "
               "La courbe s'interrompt quand le fruit n'est pas relevé (hors saison, "
               "et aucun relevé de mars à septembre 2020 à cause du Covid).")

    # --- 3. Le meilleur mois pour acheter ---
    st.subheader("Le meilleur mois pour acheter")
    saison = indice_par_mois(hebdo, semaines_par_annee)
    if saison.empty:
        st.info("Pas assez d'années de données pour ce choix.")
    else:
        saison["mois_nom"] = saison["mois"].map(lambda m: MOIS[m - 1])
        saison["ecart"] = saison["indice"] - 100
        fig = px.bar(saison, x="mois_nom", y="ecart", color="produit", barmode="group",
                     category_orders={"mois_nom": MOIS},
                     labels={"mois_nom": "", "ecart": "écart au prix moyen de l'année (%)",
                             "produit": "Fruit"},
                     template=PLOTLY_TEMPLATE)
        fig.add_hline(y=0, line_color=COULEURS["gris"])
        fig.update_yaxes(ticksuffix=" %")
        st.plotly_chart(fig, width="stretch")
        st.caption("Sous zéro : moins cher que d'habitude ce mois-là. Au-dessus : plus cher.")

        meilleurs = saison.loc[saison.groupby("produit")["indice"].idxmin()]
        lignes = [f"- **{r.produit.capitalize()}** : en **{MOIS[r.mois - 1]}**, "
                  f"{100 - r.indice:.0f} % moins cher que la moyenne de l'année"
                  for r in meilleurs.itertuples()]
        st.markdown("\n".join(lignes))
        st.caption(f"Calculé sur toutes les années complètes ({MIN_SEMAINES} semaines de relevés ou plus), "
                   "même méthode que le notebook 1_saisonnalite_fruits.")

    st.caption(f"Source : FranceAgriMer - RNM, données récupérées le {date_donnees}")


if __name__ == "__main__":
    st.set_page_config(page_title="AgroWatch - Prix des fruits", page_icon="🍎", layout="wide")
    afficher()
