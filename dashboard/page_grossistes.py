import os
import sys

import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.calculs import VILLES, lundi
from common.base import CHEMIN_BASE, lire_prix
from dashboard.filtres import afficher_filtres
from dashboard.theme import appliquer_theme, en_tete, mise_en_forme, section, source


@st.cache_data
def charger_ville(ville):
    morceaux = []
    for code in VILLES[ville]:
        morceaux.append(lire_prix(code_marche=code, au_kg=True))
    df = pd.concat(morceaux)
    df["ville"] = ville
    return df


def afficher():
    appliquer_theme()
    en_tete("Fruits et légumes chez les grossistes",
            "Comparer les prix de gros entre les villes : Rungis, Lyon, Lille, Marseille...")

    if not os.path.exists(CHEMIN_BASE):
        st.error("La base n'existe pas encore. Dans le terminal : python common/base.py")
        return

    villes = st.multiselect("Villes", list(VILLES), default=["Rungis", "Lyon", "Marseille"])
    if not villes:
        st.info("Choisissez au moins une ville.")
        return

    morceaux = []
    for ville in villes:
        morceaux.append(charger_ville(ville))
    df = pd.concat(morceaux)
    if df.empty:
        st.warning("Pas encore de prix pour ces villes. Il faut ajouter rungis.csv et "
                   "grossistes_fruits_legumes.csv dans data/clean/ puis relancer python common/base.py")
        return

    df = afficher_filtres(df, cle="grossistes")
    if df.empty:
        st.info("Aucun prix avec ces filtres.")
        return

    produits = sorted(df["produit"].dropna().unique())
    defaut = 0
    if "tomate" in produits:
        defaut = produits.index("tomate")
    produit = st.selectbox("Produit", produits, index=defaut)
    df = df[df["produit"] == produit].copy()
    df["semaine"] = lundi(df["date_debut"])

    annee_min = int(df["date_debut"].dt.year.min())
    annee_max = int(df["date_debut"].dt.year.max())
    if annee_min < annee_max:
        periode = st.slider("Période", annee_min, annee_max, (max(annee_min, annee_max - 3), annee_max))
        df = df[(df["date_debut"].dt.year >= periode[0]) & (df["date_debut"].dt.year <= periode[1])]

    section(1, "Le prix dans chaque ville", "Médiane de chaque semaine, en € TTC le kilo.")
    hebdo = df.groupby(["ville", "semaine"], as_index=False)["prix_ttc_kg"].median()
    fig = px.line(hebdo, x="semaine", y="prix_ttc_kg", color="ville")
    fig.update_yaxes(title_text="€ TTC / kg", rangemode="tozero")
    st.plotly_chart(mise_en_forme(fig, hauteur=400), width="stretch")

    section(2, "La ville la moins chère", "Prix médian sur la période choisie.")
    par_ville = df.groupby("ville", as_index=False)["prix_ttc_kg"].median()
    par_ville = par_ville.sort_values("prix_ttc_kg")
    fig = px.bar(par_ville, x="ville", y="prix_ttc_kg", text_auto=".2f")
    fig.update_yaxes(title_text="€ TTC / kg")
    st.plotly_chart(mise_en_forme(fig, hauteur=320), width="stretch")

    section(3, "Les derniers prix relevés")
    derniere_date = df.groupby("ville")["date_debut"].transform("max")
    derniers = df[df["date_debut"] == derniere_date]
    colonnes = ["ville", "date_debut", "variete", "provenance", "unite", "prix_moyen", "prix_ttc_kg", "marche"]
    st.dataframe(
        derniers[colonnes].sort_values(["ville", "prix_ttc_kg"]),
        column_config={
            "date_debut": st.column_config.DateColumn("Date", format="DD/MM/YYYY"),
            "prix_moyen": st.column_config.NumberColumn("Prix HT (€)", format="%.2f"),
            "prix_ttc_kg": st.column_config.NumberColumn("Prix TTC au kg (€)", format="%.2f"),
        },
        hide_index=True,
        width="stretch",
    )

    source("Source : FranceAgriMer - RNM (rnm.franceagrimer.fr). Prix de gros HT convertis en TTC (TVA 5,5 %).")


if __name__ == "__main__":
    st.set_page_config(page_title="AgroWatch - Grossistes", layout="wide")
    afficher()
