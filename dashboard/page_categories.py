import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from common.marches import CATEGORIES, ICONES_CATEGORIES
from dashboard import donnees, theme
from dashboard.habillage import hero


@st.cache_data(show_spinner="Calcul des indices…")
def indices(circuit, bio, annee_base):
    lignes = []
    for categorie in CATEGORIES:
        mensuel = donnees.par_mois(donnees.filtrer(categorie=categorie, circuit=circuit, bio=bio))
        if mensuel.empty:
            continue
        base = mensuel[mensuel["mois"].dt.year == annee_base].groupby("produit")["prix"].mean()
        mensuel = mensuel[mensuel["produit"].isin(base.index)].copy()
        if mensuel.empty:
            continue
        mensuel["indice"] = 100 * mensuel["prix"] / mensuel["produit"].map(base)
        par_mois = mensuel.groupby("mois").agg(indice=("indice", "median"), nb=("produit", "nunique")).reset_index()
        par_mois = par_mois[par_mois["nb"] >= 0.6 * par_mois["nb"].median()]
        par_mois["indice"] = par_mois["indice"].rolling(3, min_periods=1).mean()
        par_mois["categorie"] = categorie
        par_mois["produits"] = mensuel["produit"].nunique()
        lignes.append(par_mois)
    if not lignes:
        return None
    return pd.concat(lignes)


@st.cache_data(show_spinner=False)
def evolutions(circuit, bio):
    lignes = []
    for categorie in CATEGORIES:
        evol = donnees.evolution_un_an(donnees.par_mois(donnees.filtrer(categorie=categorie, circuit=circuit, bio=bio)))
        if len(evol):
            lignes.append({"categorie": categorie, "evolution": evol["evolution"].median(),
                           "hausse": (evol["evolution"] > 0).mean() * 100, "produits": len(evol)})
    return lignes


def graphique_indices(df, annee_base):
    fig = go.Figure()
    for categorie, s in df.groupby("categorie", sort=False):
        fig.add_trace(go.Scatter(x=s["mois"], y=s["indice"], name=f"{ICONES_CATEGORIES[categorie]} {categorie}",
                                 mode="lines", line=dict(color=donnees.couleur_categorie(categorie), width=2.4,
                                                         shape="spline", smoothing=0.6),
                                 hovertemplate="%{y:.0f}<extra>" + categorie + "</extra>"))
    fig.add_hline(y=100, line_color=theme.ENCRE_CLAIRE, line_dash="dot")
    fig.update_yaxes(title_text=f"Indice (100 = prix moyen de {annee_base})")
    fig.update_layout(hovermode="x unified")
    return theme.mise_en_forme(fig, hauteur=420)


def graphique_evolutions(lignes):
    lignes = sorted(lignes, key=lambda l: l["evolution"])
    fig = go.Figure(go.Bar(
        x=[l["evolution"] for l in lignes], y=[f"{ICONES_CATEGORIES[l['categorie']]} {l['categorie']}" for l in lignes],
        orientation="h", marker_color=[donnees.couleur_categorie(l["categorie"]) for l in lignes],
        text=[f"{l['evolution']:+.1f} %" for l in lignes], textposition="outside",
        customdata=[[l["hausse"], l["produits"]] for l in lignes],
        hovertemplate="%{y} : %{x:+.1f} %<br>%{customdata[0]:.0f} % des %{customdata[1]} produits "
                      "ont augmenté<extra></extra>"))
    fig.add_vline(x=0, line_color=theme.ENCRE_CLAIRE, line_width=1)
    valeurs = [l["evolution"] for l in lignes]
    fig.update_xaxes(ticksuffix=" %", range=[min(0, min(valeurs)) * 1.3 - 0.5, max(0, max(valeurs)) * 1.25 + 0.5])
    return theme.mise_en_forme(fig, hauteur=90 + 46 * len(lignes))


def afficher():
    theme.appliquer_theme()
    hero("Comparer les catégories",
         "Les fruits et légumes, la viande, le poisson, les produits laitiers et les fleurs : lesquels "
         "ont le plus augmenté ?",
         pastilles=[("Indice de prix", "vert"), ("FranceAgriMer – RNM", "gris")])

    c1, c2, c3 = st.columns([1, 1.3, 1])
    circuit = c1.segmented_control("Où", ["Gros", "Supermarché"], default="Gros", key="circuit_categories") or "Gros"
    with c2:
        bio = donnees.choix_bio("bio_categories")
    annee_base = c3.selectbox("Année de référence", list(range(2016, 2026)), index=3, key="base_categories")

    if circuit == "Supermarché":
        st.caption("En supermarché, nos données couvrent les fruits et légumes, la viande, le lait et les œufs.")

    df = indices(circuit, bio, annee_base)
    if df is None:
        st.info("Pas assez de prix pour ce choix.")
        return

    theme.section(None, "Un an d'évolution, catégorie par catégorie",
                  "Évolution médiane des prix des 3 derniers mois par rapport aux mêmes mois de l'an dernier.")
    lignes = evolutions(circuit, bio)
    st.plotly_chart(graphique_evolutions(lignes), width="stretch", config=donnees.SANS_GRAPHIQUE_OUTILS)

    theme.section(None, f"Depuis {annee_base}",
                  f"Chaque produit vaut 100 à son prix moyen de {annee_base}. La courbe suit le produit "
                  "médian de chaque catégorie (moyenne sur 3 mois) : on peut ainsi comparer des kilos de tomates et des bouquets de roses.")
    choisies = st.pills("Catégories affichées", list(dict.fromkeys(df["categorie"])), selection_mode="multi",
                        default=list(dict.fromkeys(df["categorie"])), key=f"pills_categories_{circuit}",
                        format_func=lambda c: f"{ICONES_CATEGORIES[c]} {c}")
    vue = df[(df["categorie"].isin(choisies)) & (df["mois"].dt.year >= annee_base - 1)]
    if vue.empty:
        st.info("Choisissez au moins une catégorie.")
    else:
        st.plotly_chart(graphique_indices(vue, annee_base), width="stretch", config=donnees.SANS_GRAPHIQUE_OUTILS)
        derniers = vue.sort_values("mois").groupby("categorie").tail(1)
        colonnes = st.columns(len(derniers))
        for col, (_, r) in zip(colonnes, derniers.iterrows()):
            col.metric(f"{ICONES_CATEGORIES[r['categorie']]} {r['categorie']}", f"{r['indice']:.0f}",
                       f"{r['indice'] - 100:+.0f} % depuis {annee_base}", delta_color="inverse")

    theme.source("Source : FranceAgriMer – RNM. Indice calculé sur les produits présents l'année de référence.")
