import os
import sys

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api import calculs
from dashboard.theme import (ECHELLE_PRIX, TERRE_CUITE, VERT, appliquer_theme, en_tete, mise_en_forme,
                             section, source)

MOIS_COURTS = ["janv.", "févr.", "mars", "avr.", "mai", "juin",
               "juil.", "août", "sept.", "oct.", "nov.", "déc."]
PRODUITS_SUIVIS = ["tomate", "pomme de terre", "oignon", "carotte", "courgette",
                   "poireau", "pomme", "poire", "clémentine", "fraise"]


@st.cache_data
def charger_ecart(ville):
    return calculs.ecart_gros_rayon(ville=ville)


@st.cache_data
def charger_saison():
    return calculs.saisonnalite()


@st.cache_data
def charger_rappels():
    return calculs.rappels()


def produits_par_defaut(produits):
    choix = []
    for produit in PRODUITS_SUIVIS:
        if produit in produits:
            choix.append(produit)
    if len(choix) == 0:
        choix = produits[:8]
    return choix


def graphique_coefficients(resume):
    resume = resume.sort_values("coefficient_median")
    fig = go.Figure(go.Bar(x=resume["coefficient_median"], y=resume["produit"], orientation="h",
                           marker_color=TERRE_CUITE, text=resume["coefficient_median"],
                           texttemplate="x %{text:.1f}", textposition="outside"))
    fig.update_xaxes(title_text="Prix en rayon / prix de gros")
    return mise_en_forme(fig, hauteur=100 + 34 * len(resume))


def graphique_gros_rayon(serie, ville):
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=serie["semaine"], y=serie["prix_rayon"], name="En rayon (GMS)",
                             line=dict(color=TERRE_CUITE, width=2)))
    fig.add_trace(go.Scatter(x=serie["semaine"], y=serie["prix_gros"], name=f"Grossiste ({ville}, TTC)",
                             line=dict(color=VERT, width=2)))
    fig.update_yaxes(title_text="€ TTC / kg", rangemode="tozero")
    return mise_en_forme(fig, hauteur=340)


def graphique_calendrier(saison, produits):
    tableau = saison.pivot(index="produit", columns="mois", values="ecart_pct")
    tableau = tableau.reindex(index=produits, columns=range(1, 13))
    fig = go.Figure(go.Heatmap(z=tableau.values, x=MOIS_COURTS, y=tableau.index,
                               text=tableau.values, texttemplate="%{text:+.0f} %",
                               colorscale=ECHELLE_PRIX, zmid=0, zmin=-20, zmax=20, xgap=3, ygap=3))
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(side="top")
    return mise_en_forme(fig, hauteur=90 + 34 * len(tableau))


def question_1():
    section(1, "De combien le prix augmente-t-il entre le grossiste et le rayon ?",
            "On compare la même semaine le prix chez le grossiste (converti en TTC) et le prix en "
            "grande surface, en conventionnel et au kg. Cet écart n'est pas la marge du magasin "
            "(transport, pertes, salaires...).")
    ville = st.selectbox("Ville du grossiste", list(calculs.VILLES), key="q1_ville")
    ecart = charger_ecart(ville)
    if ecart.empty:
        st.info("Il manque les prix des grossistes ou les prix en grande surface dans la base.")
        return

    produits = sorted(ecart["produit"].unique())
    choix = st.multiselect("Produits", produits, default=produits_par_defaut(produits), key="q1_produits")
    if not choix:
        return
    ecart = ecart[ecart["produit"].isin(choix)]
    resume = calculs.resume_ecart(ecart)

    k1, k2, k3 = st.columns(3)
    k1.metric("Coefficient médian", f"x {ecart['coefficient'].median():.2f}", border=True)
    k2.metric("Écart médian", f"+{ecart['ecart_pct'].median():.0f} %", border=True)
    k3.metric("Semaines comparées", ecart["semaine"].nunique(), border=True)

    st.plotly_chart(graphique_coefficients(resume), width="stretch")
    produit = st.selectbox("Voir un produit dans le temps", choix, key="q1_produit")
    st.plotly_chart(graphique_gros_rayon(ecart[ecart["produit"] == produit], ville), width="stretch")
    with st.expander("Le tableau des écarts par produit"):
        st.dataframe(resume, hide_index=True, width="stretch")


def question_2():
    section(2, "Quand faut-il acheter ?",
            "Écart au prix moyen de l'année, mois par mois, en grande surface. "
            "Vert : moins cher que d'habitude. Case vide : hors saison.")
    saison = charger_saison()
    if saison.empty:
        st.info("Pas encore assez d'années de prix en grande surface dans la base.")
        return
    produits = sorted(saison["produit"].unique())
    choix = st.multiselect("Produits", produits, default=produits_par_defaut(produits), key="q2_produits")
    if not choix:
        return
    st.plotly_chart(graphique_calendrier(saison, choix), width="stretch")

    produit = st.selectbox("Faut-il en acheter maintenant ?", choix, key="q2_produit")
    conseil = calculs.conseil_achat(produit)
    if conseil is None:
        return
    variation = None
    if conseil["ecart_pct"] is not None:
        variation = f"{conseil['ecart_pct']:+.0f} % vs d'habitude"
    habituel = "-"
    if conseil["prix_habituel"] is not None:
        habituel = f"{conseil['prix_habituel']:.2f} €/kg"
    semaine = pd.Timestamp(conseil["semaine"]).strftime("%d/%m/%Y")

    k1, k2, k3 = st.columns(3)
    k1.metric(f"Prix de la semaine du {semaine}", f"{conseil['prix_ttc_kg']:.2f} €/kg", variation,
              delta_color="inverse", border=True)
    k2.metric("Prix habituel à cette période", habituel, border=True)
    k3.metric("Mois les moins chers", ", ".join(conseil["mois_moins_chers"]), border=True)
    st.write(f"**{conseil['verdict']}**")


def question_3():
    section(3, "Où trouver les rappels officiels ?",
            "Sur rappel.conso.gouv.fr, le site officiel de l'État. Voici les 5 derniers rappels de "
            "fruits et légumes. La page Rappels donne tout le détail.")
    if not calculs.rappels_existent():
        st.info("Lancez python scripts/api_rappels.py pour récupérer les rappels.")
        return
    df = charger_rappels()
    for i in range(min(5, len(df))):
        rappel = df.iloc[i]
        date = rappel["date_publication"].strftime("%d/%m/%Y")
        st.markdown(f"- **{date}** : {rappel['produit']} ({rappel['marque']}), {rappel['motif']}. "
                    f"[Fiche officielle]({rappel['lien_fiche']})")


def afficher():
    appliquer_theme()
    en_tete("Les 3 réponses",
            "L'écart de prix entre le grossiste et le rayon, le bon moment pour acheter, et les rappels officiels.")
    if not calculs.base_existe():
        st.error("La base n'existe pas encore. Dans le terminal : python common/base.py")
        return
    question_1()
    question_2()
    question_3()
    source("Sources : FranceAgriMer - RNM (rnm.franceagrimer.fr) ; RappelConso V2, DGCCRF (Licence Ouverte 2.0).")


if __name__ == "__main__":
    st.set_page_config(page_title="AgroWatch - Les 3 réponses", layout="wide")
    afficher()
