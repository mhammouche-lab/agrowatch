import os
import sys

import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api import calculs
from dashboard.theme import TERRE_CUITE, VERT, appliquer_theme, en_tete, mise_en_forme, section, source


@st.cache_data
def charger():
    return calculs.rappels()


def graphique_barres(colonne, df):
    valeurs = df[colonne].str.strip()
    valeurs = valeurs[valeurs != ""]
    compte = valeurs.value_counts().head(10).reset_index()
    compte.columns = [colonne, "rappels"]
    fig = px.bar(compte, x="rappels", y=colonne, orientation="h", color_discrete_sequence=[TERRE_CUITE])
    fig.update_yaxes(autorange="reversed", title_text="")
    return mise_en_forme(fig, hauteur=60 + 32 * len(compte))


def afficher():
    appliquer_theme()
    en_tete("Rappels de fruits et légumes",
            "Les rappels officiels publiés par l'État, et le lien vers la fiche de chacun.")

    if not calculs.rappels_existent():
        st.error("Le fichier data/clean/rappels.csv n'existe pas. Dans le terminal : python scripts/api_rappels.py")
        return
    df = charger()

    annees = sorted(df["date_publication"].dropna().dt.year.unique())
    colonne1, colonne2 = st.columns([2, 3])
    choix = colonne1.multiselect("Années", annees, default=annees)
    recherche = colonne2.text_input("Chercher un produit ou une marque", placeholder="ex. salade, champignon")
    df = df[df["date_publication"].dt.year.isin(choix)]
    if recherche:
        dans_produit = df["produit"].str.contains(recherche, case=False, regex=False)
        dans_marque = df["marque"].str.contains(recherche, case=False, regex=False)
        df = df[dans_produit | dans_marque]
    if df.empty:
        st.info("Aucun rappel pour ce choix.")
        return

    section(1, "En chiffres")
    k1, k2, k3 = st.columns(3)
    k1.metric("Rappels", len(df), border=True)
    k2.metric("Marques concernées", df[df["marque"] != ""]["marque"].nunique(), border=True)
    k3.metric("Dernier rappel", df["date_publication"].max().strftime("%d/%m/%Y"), border=True)

    section(2, "Nombre de rappels par mois")
    par_mois = df.groupby(df["date_publication"].dt.to_period("M")).size().reset_index()
    par_mois.columns = ["mois", "rappels"]
    par_mois["mois"] = par_mois["mois"].dt.to_timestamp()
    fig = px.bar(par_mois, x="mois", y="rappels", color_discrete_sequence=[VERT])
    st.plotly_chart(mise_en_forme(fig, hauteur=300), width="stretch")

    section(3, "Pourquoi rappelle-t-on des fruits et légumes ?")
    onglet1, onglet2 = st.tabs(["Motifs", "Risques"])
    with onglet1:
        st.plotly_chart(graphique_barres("motif", df), width="stretch")
    with onglet2:
        st.plotly_chart(graphique_barres("risque", df), width="stretch")

    section(4, "Les derniers rappels", "Cliquez sur « Ouvrir » pour voir la fiche officielle.")
    colonnes = ["date_publication", "produit", "marque", "motif", "risque", "lien_fiche"]
    st.dataframe(
        df[colonnes].head(100),
        column_config={
            "date_publication": st.column_config.DateColumn("Date", format="DD/MM/YYYY"),
            "lien_fiche": st.column_config.LinkColumn("Fiche officielle", display_text="Ouvrir"),
        },
        hide_index=True,
        width="stretch",
    )
    st.markdown("Tous les rappels : [rappel.conso.gouv.fr](https://rappel.conso.gouv.fr)")

    source("Source : RappelConso V2, DGCCRF, data.economie.gouv.fr (Licence Ouverte 2.0).")


if __name__ == "__main__":
    st.set_page_config(page_title="AgroWatch - Rappels", layout="wide")
    afficher()
