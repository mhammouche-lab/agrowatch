"""
Page « Rappels » du dashboard AgroWatch (personne 5).

Question : où trouver les rappels officiels de fruits et légumes ?
Source : RappelConso V2, DGCCRF, API data.economie.gouv.fr (Licence Ouverte 2.0).
Lit data/clean/rappels.csv, produit par  python scripts/api_rappels.py
Les calculs sont dans api/calculs.py (les mêmes que l'API).

Lancer la page seule (depuis le dossier du projet) :
    streamlit run dashboard/page_rappels.py
"""

import os
import sys

import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api import calculs  # noqa: E402
from dashboard.theme import (TERRE_CUITE, appliquer_theme, en_tete, mise_en_forme,  # noqa: E402
                             section, source)

SOURCE = ("Source : RappelConso V2, DGCCRF, API data.economie.gouv.fr (Licence Ouverte 2.0). "
          "Fiches officielles : rappel.conso.gouv.fr. Traitement : projet AgroWatch.")


@st.cache_data
def charger():
    return calculs.rappels()


def barres(compte, nom):
    """Petit graphique en barres horizontales (le plus fréquent en haut)."""
    tableau = pd.DataFrame({nom: list(compte.keys()), "rappels": list(compte.values())})
    fig = px.bar(tableau, x="rappels", y=nom, orientation="h",
                 color_discrete_sequence=[TERRE_CUITE])
    fig.update_yaxes(autorange="reversed", title_text="")
    fig.update_traces(hovertemplate="%{y} : %{x} rappels<extra></extra>")
    return mise_en_forme(fig, hauteur=60 + 32 * len(tableau))


def afficher():
    appliquer_theme()
    en_tete("Rappels de fruits et légumes",
            "Les rappels officiels publiés par l'État, et où trouver la fiche de chacun.")

    if not calculs.rappels_existent():
        st.error("Fichier `data/clean/rappels.csv` absent. Dans le terminal, lancez : "
                 "`python scripts/api_rappels.py`")
        return
    df = charger()

    # --- Filtres ---
    annees = sorted(df["date_publication"].dropna().dt.year.unique().astype(int))
    c1, c2 = st.columns([2, 3])
    choix = c1.multiselect("Années", annees, default=annees, placeholder="Toutes")
    recherche = c2.text_input("Chercher un produit ou une marque", placeholder="ex. salade, champignon")
    if choix:
        df = df[df["date_publication"].dt.year.isin(choix)]
    if recherche:
        df = df[df["produit"].str.contains(recherche, case=False, regex=False)
                | df["marque"].str.contains(recherche, case=False, regex=False)]
    if df.empty:
        st.info("Aucun rappel pour ce choix.")
        return
    stats = calculs.stats_rappels(df)

    # --- 1. Chiffres clés ---
    section(1, "En chiffres")
    k1, k2, k3 = st.columns(3)
    k1.metric("Rappels", stats["total"])
    k2.metric("Marques concernées", df["marque"].replace("", pd.NA).nunique())
    k3.metric("Dernier rappel", df["date_publication"].max().strftime("%d/%m/%Y"))

    # --- 2. Par mois ---
    section(2, "Nombre de rappels par mois")
    par_mois = pd.DataFrame({"mois": pd.PeriodIndex(list(stats["par_mois"].keys()), freq="M").to_timestamp(),
                             "rappels": list(stats["par_mois"].values())})
    fig = px.bar(par_mois, x="mois", y="rappels", color_discrete_sequence=[TERRE_CUITE])
    fig.update_traces(hovertemplate="%{x|%m/%Y} : %{y} rappels<extra></extra>")
    st.plotly_chart(mise_en_forme(fig, hauteur=300), width="stretch", config={"displayModeBar": False})

    # --- 3. Motifs et risques ---
    section(3, "Pourquoi rappelle-t-on des fruits et légumes ?")
    g, d = st.columns(2)
    with g:
        st.markdown("**Motifs les plus fréquents**")
        if stats["motifs"]:
            st.plotly_chart(barres(stats["motifs"], "motif"), width="stretch",
                            config={"displayModeBar": False})
    with d:
        st.markdown("**Risques les plus fréquents**")
        if stats["risques"]:
            st.plotly_chart(barres(stats["risques"], "risque"), width="stretch",
                            config={"displayModeBar": False})

    # --- 4. La liste, avec le lien officiel ---
    section(4, "Les derniers rappels",
            "Cliquez sur « Fiche officielle » pour voir les lots concernés et la conduite à tenir.")
    colonnes = [c for c in ["date_publication", "produit", "marque", "motif", "risque",
                            "distributeurs", "lien_fiche"] if c in df.columns]
    st.dataframe(
        df[colonnes].head(100),
        column_config={
            "date_publication": st.column_config.DateColumn("Date", format="DD/MM/YYYY"),
            "lien_fiche": st.column_config.LinkColumn("Fiche officielle", display_text="Ouvrir"),
        },
        hide_index=True, width="stretch",
    )
    st.markdown("Tous les rappels, en direct : [rappel.conso.gouv.fr](https://rappel.conso.gouv.fr)")

    source(SOURCE)


if __name__ == "__main__":
    st.set_page_config(page_title="AgroWatch · Rappels", page_icon="⚠️", layout="wide")
    afficher()
