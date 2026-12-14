"""
Page « Les 3 réponses » du dashboard AgroWatch (personne 5).

Répond aux trois questions du projet avec toutes les données de la base :
    1. De combien le prix augmente-t-il entre le marché de gros (Rungis) et le rayon (GMS) ?
    2. Quand faut-il acheter ?
    3. Où trouver les rappels officiels ?

Les calculs sont dans api/calculs.py : ce sont exactement les mêmes que ceux de l'API.

Lancer la page seule (depuis le dossier du projet, après  python common/base.py) :
    streamlit run dashboard/page_reponses.py
"""

import os
import sys

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dashboard.historique_gros import afficher_historique  # noqa: E402
from api import calculs  # noqa: E402
from dashboard.theme import chargement_cotations
from dashboard.theme import (ECHELLE_PRIX, ENCRE_CLAIRE, TERRE_CUITE, VERT, appliquer_theme,  # noqa: E402
                             en_tete, mise_en_forme, section, source)

from dashboard.controles_prix import MAX_COURBES, axe_temps

MOIS_COURTS = ["janv.", "févr.", "mars", "avr.", "mai", "juin",
               "juil.", "août", "sept.", "oct.", "nov.", "déc."]
PRODUITS_SUIVIS = ["tomate", "pomme de terre", "oignon", "carotte", "courgette",
                   "poireau", "pomme", "poire", "clémentine", "fraise"]  # common/schema.md, partie 4


@st.cache_data(show_spinner=False)
def charger_ecart():
    return calculs.ecart_gros_rayon()


@st.cache_data(show_spinner=False)
def charger_saison():
    return calculs.saisonnalite()


@st.cache_data(show_spinner=False)
def charger_rappels():
    return calculs.rappels() if calculs.rappels_existent() else pd.DataFrame()


# ---------------------------------------------------------------------------
# Graphiques
# ---------------------------------------------------------------------------

def graphique_coefficients(resume):
    r = resume.sort_values("coefficient_median")
    fig = go.Figure(go.Bar(
        x=r["coefficient_median"], y=[p.capitalize() for p in r["produit"]], orientation="h",
        marker_color=TERRE_CUITE,
        text=[f"× {format(c, '.1f').replace('.', ',')}" for c in r["coefficient_median"]], textposition="outside",
        customdata=r[["prix_gros_moyen", "prix_rayon_moyen"]].values,
        hovertemplate="%{y} : × %{x:.2f}<br>gros %{customdata[0]:.2f} €/kg, "
                      "rayon %{customdata[1]:.2f} €/kg<extra></extra>"))
    fig.add_vline(x=1, line_color=ENCRE_CLAIRE, line_dash="dot")
    fig.update_xaxes(title_text="Prix en rayon ÷ prix de gros (médiane)",
                     range=[0, r["coefficient_median"].max() * 1.15])
    return mise_en_forme(fig, hauteur=100 + 34 * len(r)).update_layout(separators=", ", margin_b=55)


def graphique_gros_rayon(serie):
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=serie["semaine"], y=serie["prix_rayon"], name="En rayon (GMS)",
                             mode="lines", line=dict(color=TERRE_CUITE, width=2),
                             hovertemplate="%{x|%d/%m/%Y} : %{y:.2f} €/kg<extra>rayon</extra>"))
    fig.add_trace(go.Scatter(x=serie["semaine"], y=serie["prix_gros"], name="Gros (Rungis, TTC)",
                             mode="lines", line=dict(color=VERT, width=2),
                             fill="tonexty", fillcolor="rgba(181,86,43,0.10)",
                             hovertemplate="%{x|%d/%m/%Y} : %{y:.2f} €/kg<extra>gros</extra>"))
    fig.update_yaxes(title_text="€ TTC / kg", rangemode="tozero")
    return mise_en_forme(axe_temps(fig), hauteur=420).update_layout(separators=", ")


def graphique_calendrier(saison, produits):
    tableau = (saison.pivot(index="produit", columns="mois", values="ecart_pct")
                     .reindex(index=produits, columns=range(1, 13)))
    texte = tableau.map(lambda v: "" if pd.isna(v) else f"{v:+.0f} %".replace("-", "−"))
    fig = go.Figure(go.Heatmap(
        z=tableau.values, x=MOIS_COURTS, y=[p.capitalize() for p in tableau.index],
        text=texte.values, texttemplate="%{text}", textfont=dict(size=11),
        colorscale=ECHELLE_PRIX, zmid=0, zmin=-20, zmax=20, xgap=3, ygap=3,
        colorbar=dict(title=dict(text="vs moyenne<br>de l'année", side="top"), ticksuffix=" %",
                      thickness=10, len=0.9, outlinewidth=0),
        hovertemplate="%{y}, %{x} : %{text} vs la moyenne de l'année<extra></extra>",
        hoverongaps=False))
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(showline=False, ticks="", side="top")
    return mise_en_forme(fig, hauteur=max(280, 125 + 38 * len(tableau))).update_layout(separators=", ")


# ---------------------------------------------------------------------------
# La page
# ---------------------------------------------------------------------------

def question_1():
    section(1, "De combien le prix augmente-t-il entre le gros et le rayon ?",
            "On compare, la même semaine, le prix au MIN de Rungis (converti en TTC) et le prix moyen "
            "en grande surface, en conventionnel et au kg. Attention : cet écart n'est pas la marge "
            "du magasin (transport, pertes, salaires…).")
    with chargement_cotations("Chargement : comparaison gros et rayon…"):
        ecart = charger_ecart()
    if ecart.empty:
        st.info("Il faut à la fois les prix de Rungis (`rungis.csv`, personne 4) et les prix en rayon "
                "(`gms_fruits.csv` / `gms_legumes.csv`) dans la base pour répondre.")
        return
    produits = sorted(ecart["produit"].unique())
    defaut = [p for p in PRODUITS_SUIVIS if p in produits] or produits[:8]
    choix = st.multiselect("Produits", produits, default=defaut[:MAX_COURBES], max_selections=MAX_COURBES, format_func=str.capitalize,
                           key="q1_produits")
    if not choix:
        return
    ecart = ecart[ecart["produit"].isin(choix)]
    resume = calculs.resume_ecart(ecart)

    k1, k2, k3 = st.columns(3)
    k1.metric("Ratio médian", f"× {format(ecart['coefficient'].median(), '.2f').replace('.', ',')}")
    k2.metric("Écart médian", f"{ecart['ecart_pct'].median():+.0f} %")
    k3.metric("Semaines comparées", ecart["semaine"].nunique())

    st.markdown("**Combien de fois plus cher en rayon qu'au marché de gros ?**")
    st.plotly_chart(graphique_coefficients(resume), width="stretch", config={"displayModeBar": False})
    if st.toggle("Afficher l’évolution d’un produit", key="q1_evolution"):
        dans_ecart = [p for p in choix if p in set(ecart["produit"])]
        produit = st.selectbox("Produit à suivre", dans_ecart, format_func=str.capitalize, key="q1_produit")
        st.plotly_chart(graphique_gros_rayon(ecart[ecart["produit"] == produit].sort_values("semaine")),
                        width="stretch", config={"displayModeBar": False})
    with st.expander("Le tableau des écarts par produit"):
        st.dataframe(resume, hide_index=True, width="stretch", column_config={
            "produit": "Produit", "semaines": "Semaines",
            "prix_gros_moyen": st.column_config.NumberColumn("Gros (€/kg)", format="%.2f"),
            "prix_rayon_moyen": st.column_config.NumberColumn("Rayon (€/kg)", format="%.2f"),
            "ecart_euros_moyen": st.column_config.NumberColumn("Écart (€/kg)", format="%.2f"),
            "ecart_pct_median": st.column_config.NumberColumn("Écart médian", format="%.0f %%"),
            "coefficient_median": st.column_config.NumberColumn("Coefficient", format="× %.2f"),
        })


def question_2():
    section(2, "Quand faut-il acheter ?",
            "Écart moyen au prix de l'année, mois par mois, en grande surface (conventionnel), sur "
            "toutes les années complètes. Vert : moins cher que d'habitude. Case vide : hors saison.")
    with chargement_cotations("Chargement : calendrier des prix…"):
        saison = charger_saison()
    if saison.empty:
        st.info("Pas encore assez d'années de prix en rayon dans la base (il en faut au moins 3).")
        return
    produits = sorted(saison["produit"].unique())
    defaut = [p for p in PRODUITS_SUIVIS if p in produits] or produits[:10]
    choix = st.multiselect("Produits", produits, default=defaut[:MAX_COURBES], max_selections=MAX_COURBES, format_func=str.capitalize,
                           key="q2_produits")
    if not choix:
        return
    st.plotly_chart(graphique_calendrier(saison, choix), width="stretch", config={"displayModeBar": False})

    produit = st.selectbox("Faut-il en acheter maintenant ?", choix, format_func=str.capitalize,
                           key="q2_produit")
    c = calculs.conseil_achat(produit)
    if c:
        k1, k2, k3 = st.columns(3)
        k1.metric(f"Prix semaine du {pd.Timestamp(c['semaine']):%d/%m/%Y}", f"{format(c['prix_ttc_kg'], '.2f').replace('.', ',')} €/kg",
                  delta=None if c["ecart_pct"] is None else f"{c['ecart_pct']:+.0f} % vs d'habitude",
                  delta_color="inverse")
        k2.metric("Prix habituel à cette période",
                  "—" if c["prix_habituel"] is None else f"{format(c['prix_habituel'], '.2f').replace('.', ',')} €/kg")
        k3.metric("Mois les moins chers", ", ".join(c["mois_moins_chers"]) or "—")
        st.markdown(f"**{c['verdict']}**")


def question_3():
    section(3, "Où trouver les rappels officiels ?",
            "Sur rappel.conso.gouv.fr, le site officiel de l'État. Voici les 5 derniers rappels de "
            "fruits et légumes ; la page « Rappels » donne tout le détail.")
    with chargement_cotations("Chargement : rappels officiels…"):
        df = charger_rappels()
    if df.empty:
        st.info("Données de rappels indisponibles pour le moment.")
        return
    for _, r in df.head(5).iterrows():
        date = r["date_publication"].strftime("%d/%m/%Y") if pd.notna(r["date_publication"]) else ""
        lien = f" · [fiche officielle]({r['lien_fiche']})" if r.get("lien_fiche") else ""
        st.markdown(f"- **{date}** · {r['produit']} ({r['marque']}) : {r['motif']}{lien}")


def afficher():
    appliquer_theme()
    en_tete("Les 3 réponses d'AgroWatch",
            "Du marché de gros au rayon : l'écart de prix, le bon moment pour acheter, "
            "et les rappels officiels.")
    if not calculs.base_existe():
        st.warning("Données de prix indisponibles pour le moment.")
        question_3()
        return
    question_1()
    question_2()
    afficher_historique()
    question_3()
    source("Sources : FranceAgriMer – RNM (rnm.franceagrimer.fr), marchés 123 (Rungis), 2502 et 2503 "
           "(grande surface) ; RappelConso V2, DGCCRF (Licence Ouverte 2.0). Traitement : projet AgroWatch.")


if __name__ == "__main__":
    st.set_page_config(page_title="AgroWatch · Les 3 réponses", page_icon="🥕", layout="wide")
    afficher()
