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
import re
from html import escape
import sys

import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api import calculs  # noqa: E402
from dashboard.theme import (VERT, appliquer_theme, en_tete, mise_en_forme,  # noqa: E402
                             section, source)

SOURCE = ("Source : RappelConso V2, DGCCRF, API data.economie.gouv.fr (Licence Ouverte 2.0). "
          "Fiches officielles : rappel.conso.gouv.fr. Traitement : projet AgroWatch.")


@st.cache_data
def charger():
    return calculs.rappels()


def barres(compte):
    maximum = max(compte.values())
    for texte, n in compte.items():
        st.markdown(f"{escape(texte)} : **{n}**")
        st.progress(n / maximum)


def afficher():
    appliquer_theme()
    en_tete("Rappels de fruits et légumes",
            "Les rappels officiels publiés par l'État, et où trouver la fiche de chacun.")

    if not calculs.rappels_existent():
        st.warning("Données de rappels indisponibles pour le moment.")
        return
    df = charger()

    # --- Filtres ---
    annees = sorted(df["date_publication"].dropna().dt.year.unique().astype(int))
    with st.popover("Filtrer par année"):
        st.caption("Sans sélection, toutes les années sont affichées.")
        choix = [an for an in reversed(annees) if st.checkbox(str(an), key=f"rappels_an_{an}")]
    st.caption(f"{len(choix)} année(s) sélectionnée(s)" if choix else "Toutes les années")
    recherche = st.text_input("Chercher un produit ou une marque", placeholder="ex. salade, champignon")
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
    k1, k2 = st.columns(2)
    k1.metric("Rappels", stats["total"])
    k2.metric("Marques concernées", df["marque"].replace("", pd.NA).nunique())
    date = df["date_publication"].max()
    dernier = date.strftime("%d/%m/%Y") if pd.notna(date) else "Non renseignée"
    st.markdown(f"**Dernier rappel** : {dernier}")

    # --- 2. Par mois ---
    section(2, "Nombre de rappels par mois")
    par_mois = pd.DataFrame({"mois": pd.PeriodIndex(list(stats["par_mois"].keys()), freq="M").to_timestamp(),
                             "rappels": list(stats["par_mois"].values())})
    fig = px.bar(par_mois, x="mois", y="rappels", color_discrete_sequence=[VERT])
    fig.update_traces(hovertemplate="%{x|%m/%Y} : %{y} rappels<extra></extra>")
    st.plotly_chart(mise_en_forme(fig, hauteur=300), width="stretch", config={"displayModeBar": False})

    # --- 3. Motifs et risques ---
    section(3, "Pourquoi rappelle-t-on des fruits et légumes ?")
    g, d = st.tabs(["Motifs les plus fréquents", "Risques les plus fréquents"])
    with g:
        if stats["motifs"]:
            barres(stats["motifs"])
    with d:
        if stats["risques"]:
            barres(stats["risques"])

    # --- 4. La liste, avec le lien officiel ---
    section(4, "Les derniers rappels", "Ouvrez le lien de la colonne « Fiche officielle ».")
    colonnes = dict(date_publication="Date", produit="Produit", marque="Marque", motif="Motif",
                    risque="Risque", distributeurs="Distributeurs", lien_fiche="Fiche officielle")
    dernieres = df.head(100)
    pages = (len(dernieres) + 9) // 10
    page = st.selectbox("Page des rappels", range(1, pages + 1)) if pages > 1 else 1
    lignes = []
    for ligne in dernieres.iloc[(page - 1) * 10:page * 10].to_dict("records"):
        cellules = []
        for champ, titre in colonnes.items():
            valeur = ligne.get(champ)
            contenu = escape(str(valeur)) if pd.notna(valeur) and valeur != "" else "Non renseigné"
            if champ == "date_publication" and pd.notna(valeur):
                contenu = valeur.strftime("%d/%m/%Y")
            if champ == "lien_fiche":
                lien = str(valeur or "")
                nom = escape(ligne.get("produit") or "ce rappel", quote=True)
                contenu = (f'<a href="{escape(lien, quote=True)}" aria-label="Fiche officielle : {nom}">Ouvrir la fiche</a>'
                           if re.fullmatch(r"https://rappel\.conso\.gouv\.fr/fiche-rappel/\d+(?:/[\w-]+)?/?", lien)
                           else "Lien indisponible")
            cellules.append(f'<td role="cell"><span aria-hidden="true">{titre}</span>{contenu}</td>')
        lignes.append('<tr role="row">' + "".join(cellules) + "</tr>")
    entete = "".join(f'<th scope="col" role="columnheader">{nom}</th>' for nom in colonnes.values())
    style = """<style>
    .aw-rappels { width:100%; table-layout:fixed; border-collapse:collapse; font-size:.9rem; }
    .aw-rappels :is(th,td) { text-align:left; vertical-align:top; padding:.45rem;
        white-space:normal; overflow-wrap:anywhere; border-bottom:1px solid #8886; }
    .aw-rappels td span { display:none; }
    .aw-rappels a:focus-visible { outline:2px solid currentColor; outline-offset:3px; }
    @media (max-width:700px) {
        .aw-rappels :is(tbody,tr,td) { display:block; }
        .aw-rappels thead { position:absolute; width:1px; height:1px; overflow:hidden; clip-path:inset(50%); }
        .aw-rappels tr { margin:.7rem 0; border:1px solid #8886; border-radius:.4rem; }
        .aw-rappels td { border:0; padding:.3rem .6rem; }
        .aw-rappels td span { display:block; font-weight:600; }
    }
    </style>"""
    st.html(style + f'<table class="aw-rappels" role="table" aria-label="Derniers rappels">'
            f'<thead role="rowgroup"><tr role="row">{entete}</tr></thead>'
            f'<tbody role="rowgroup">{"".join(lignes)}</tbody></table>')
    st.markdown("Tous les rappels, en direct : [rappel.conso.gouv.fr](https://rappel.conso.gouv.fr)")

    source(SOURCE)


if __name__ == "__main__":
    st.set_page_config(page_title="AgroWatch · Rappels", page_icon="⚠️", layout="wide")
    afficher()
