import os
import sys

import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.base import CHEMIN_BASE, lire_prix
from dashboard.filtres import afficher_filtres
from dashboard.theme import appliquer_theme, en_tete, mise_en_forme, section, source
from scripts.export_json import CATEGORIES

NOMS = {
    "meat": "Viande",
    "fish": "Poisson",
    "dairy_eggs": "Produits laitiers et œufs",
    "flowers": "Fleurs",
}


@st.cache_data
def charger(categorie):
    morceaux = []
    for code in sorted(CATEGORIES[categorie]):
        morceaux.append(lire_prix(code_marche=code))
    return pd.concat(morceaux)


def derniers_prix(df):
    derniere_date = df.groupby("code_marche")["date_debut"].transform("max")
    derniers = df[df["date_debut"] == derniere_date]
    colonnes = ["produit", "variete", "unite", "prix_moyen", "prix_min", "prix_max", "taxe", "marche", "date_debut"]
    return derniers[colonnes].sort_values(["produit", "prix_moyen"])


def graphique_evolution(df, unite, taxe):
    hebdo = df.groupby(["marche", "date_debut"], as_index=False)["prix_moyen"].median()
    fig = px.line(hebdo, x="date_debut", y="prix_moyen", color="marche")
    fig.update_yaxes(title_text=f"€ {taxe} / {unite}", rangemode="tozero")
    return mise_en_forme(fig, hauteur=380)


def graphique_annees(df, unite, taxe):
    df = df.copy()
    df["annee"] = df["date_debut"].dt.year
    par_annee = df.groupby("annee", as_index=False)["prix_moyen"].mean()
    fig = px.bar(par_annee, x="annee", y="prix_moyen", text_auto=".2f")
    fig.update_yaxes(title_text=f"€ {taxe} / {unite}")
    return mise_en_forme(fig, hauteur=320)


def afficher():
    appliquer_theme()
    en_tete("Viande, poisson, produits laitiers, œufs et fleurs",
            "Les prix en grande surface, en magasin bio et chez les grossistes, depuis 2015.")

    if not os.path.exists(CHEMIN_BASE):
        st.error("La base n'existe pas encore. Dans le terminal : python common/base.py")
        return

    categorie = st.radio("Produits", list(NOMS), format_func=lambda c: NOMS[c], horizontal=True)
    df = charger(categorie)
    if df.empty:
        st.warning(f"Pas encore de prix pour : {NOMS[categorie]}. Il faut ajouter le CSV dans data/clean/ "
                   "puis relancer python common/base.py")
        return

    df = afficher_filtres(df, cle="produits", bio_defaut="Tous")
    if df.empty:
        st.info("Aucun prix avec ces filtres.")
        return

    stades = sorted(df["stade"].unique())
    stade = st.radio("Où", stades, horizontal=True)
    df = df[df["stade"] == stade]

    st.info("Attention : beaucoup de prix ne sont pas au kilo (litre, 6 œufs, 10 tiges...). "
            "Regardez toujours la colonne unité.")

    section(1, "Les derniers prix", "Le dernier relevé de chaque marché.")
    st.dataframe(
        derniers_prix(df),
        column_config={
            "produit": "Produit",
            "variete": "Variété",
            "unite": "Unité",
            "prix_moyen": st.column_config.NumberColumn("Prix moyen (€)", format="%.2f"),
            "prix_min": st.column_config.NumberColumn("Mini (€)", format="%.2f"),
            "prix_max": st.column_config.NumberColumn("Maxi (€)", format="%.2f"),
            "taxe": "Taxe",
            "marche": "Marché",
            "date_debut": st.column_config.DateColumn("Date", format="DD/MM/YYYY"),
        },
        hide_index=True,
        width="stretch",
    )

    section(2, "L'évolution d'un produit")
    colonne1, colonne2 = st.columns(2)
    produit = colonne1.selectbox("Produit", sorted(df["produit"].dropna().unique()))
    df_produit = df[df["produit"] == produit]
    unite = colonne2.selectbox("Unité", sorted(df_produit["unite"].dropna().unique()))
    df_produit = df_produit[df_produit["unite"] == unite]
    variete = st.selectbox("Variété", ["Toutes"] + sorted(df_produit["variete"].dropna().unique()))
    if variete != "Toutes":
        df_produit = df_produit[df_produit["variete"] == variete]
    taxe = df_produit["taxe"].iloc[0]

    st.plotly_chart(graphique_evolution(df_produit, unite, taxe), width="stretch")
    st.caption("Prix moyen de chaque relevé (médiane des variétés si plusieurs).")

    section(3, "Prix moyen par année")
    st.plotly_chart(graphique_annees(df_produit, unite, taxe), width="stretch")

    codes = ", ".join(str(code) for code in sorted(CATEGORIES[categorie]))
    source(f"Source : FranceAgriMer - RNM (rnm.franceagrimer.fr), marchés {codes}. "
           "Prix TTC en magasin, HT chez les grossistes.")


if __name__ == "__main__":
    st.set_page_config(page_title="AgroWatch - Autres produits", layout="wide")
    afficher()
