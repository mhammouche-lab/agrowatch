"""
Page « Prix des légumes » du dashboard (personne 2).

Lancer la page seule (depuis le dossier du projet, après  python common/base.py) :
    streamlit run dashboard/page_prix_legumes.py

Dans l'application complète (dashboard/app.py, personne 5) :
    from dashboard.page_prix_legumes import afficher
    afficher()

Données : table prix de data/agrowatch.db, marché RNM 2502 (légumes en grande surface),
prix en € TTC le kg uniquement. Calculs : analyses/calculs_legumes.py (les mêmes que le
notebook 2_evolution_volatilite). Style : dashboard/theme.py et .streamlit/config.toml.
"""

import os
import sys

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from analyses.calculs_legumes import (LEGUMES_SUIVIS, annees_completes, comparaison_semaine,  # noqa: E402
                                      couper_les_trous, evolution_annuelle, prix_hebdo, volatilite)
from common.base import CHEMIN_BASE, lire_prix  # noqa: E402
from dashboard.theme import chargement_cotations
from dashboard.theme import (ENCRE_CLAIRE, SAUGE, TERRE_CUITE, appliquer_theme, cotes,  # noqa: E402
                             couleurs_pour, en_tete, mise_en_forme, section, source)

from dashboard.controles_prix import MAX_COURBES, ajouter_depuis_rayon, axe_temps

CODE_MARCHE = 2502


# ---------------------------------------------------------------------------
# Chargement des données
# ---------------------------------------------------------------------------

@st.cache_data(show_spinner=False)
def charger():
    return lire_prix(code_marche=CODE_MARCHE, au_kg=True)


def _filtres_communs(df):
    """Filtres bio / origine de la personne 3 (dashboard/filtres.py), s'ils sont déjà dans main.
    Sans eux, on garde le conventionnel (hors bio), comme le notebook 2.
    Renvoie (df filtré, garder_bio, texte qui décrit ce qui est affiché)."""
    try:
        from dashboard.filtres import afficher_filtres
    except ImportError:
        return df[~df["bio"]], False, "conventionnel, hors bio"
    df = afficher_filtres(df, cle="legumes")
    if df.empty:
        return df, True, "aucun prix"
    if df["bio"].nunique() > 1:
        st.caption("⚠️ Bio et conventionnel sont mélangés : choisissez « Bio » ou « Conventionnel » "
                   "dans les filtres pour des prix comparables.")
        return df, True, "bio et conventionnel mélangés"
    return df, True, ("bio" if df["bio"].all() else "conventionnel, hors bio")


# ---------------------------------------------------------------------------
# Graphiques
# ---------------------------------------------------------------------------

def graphique_indice(evo, couleurs, premiere):
    fig = px.line(evo, x="annee", y="indice", color="produit", markers=True,
                  color_discrete_map=couleurs, custom_data=["prix_moyen"],
                  labels={"annee": "", "indice": f"Indice (100 = {premiere})", "produit": ""})
    fig.update_traces(line_width=2.5,
                      hovertemplate="%{x} : indice %{y:.0f} · %{customdata[0]:.2f} €/kg"
                                    "<extra>%{fullData.name}</extra>")
    fig.for_each_trace(lambda t: t.update(name=t.name.capitalize()))
    fig.add_hline(y=100, line=dict(color=ENCRE_CLAIRE, width=1, dash="dot"))
    fig.update_xaxes(title_text="Année", dtick=1, automargin=True)
    return mise_en_forme(fig, hauteur=420).update_layout(separators=", ")


def graphique_volatilite(vol):
    classe = vol.sort_values("cv_moyen_pct")
    mediane = classe["cv_moyen_pct"].median()
    couleurs = [TERRE_CUITE if v >= mediane else SAUGE for v in classe["cv_moyen_pct"]]
    fig = go.Figure(go.Bar(
        x=classe["cv_moyen_pct"], y=classe["produit"].str.capitalize(), orientation="h",
        marker_color=couleurs, text=[f"{v:.0f} %" for v in classe["cv_moyen_pct"]],
        textposition="outside", cliponaxis=False,
        customdata=classe[["prix_min_annee", "prix_max_annee", "variation_hebdo_pct"]].values,
        hovertemplate="%{y} : %{x:.0f} %<br>Dans une année, de %{customdata[0]:.2f} à "
                      "%{customdata[1]:.2f} €/kg en moyenne<br>D'une semaine à l'autre : "
                      "%{customdata[2]:.1f} %<extra></extra>"))
    fig.update_xaxes(title_text="Coefficient de variation moyen dans l'année (%)", rangemode="tozero")
    fig.update_yaxes(showgrid=False)
    return mise_en_forme(fig, hauteur=80 + 28 * len(classe)).update_layout(separators=", ")


def graphique_hebdo(hebdo, couleurs):
    fig = px.line(couper_les_trous(hebdo), x="date_debut", y="prix_ttc_kg", color="produit",
                  render_mode="svg", color_discrete_map=couleurs,
                  labels={"date_debut": "", "prix_ttc_kg": "€ TTC / kg", "produit": ""})
    fig.update_traces(line_width=1.5,
                      hovertemplate="%{x|%d/%m/%Y} : %{y:.2f} €/kg<extra>%{fullData.name}</extra>")
    fig.for_each_trace(lambda t: t.update(name=t.name.capitalize()))
    fig.update_yaxes(rangemode="tozero")
    return mise_en_forme(axe_temps(fig), hauteur=420).update_layout(separators=", ")


# ---------------------------------------------------------------------------
# La page
# ---------------------------------------------------------------------------

def afficher():
    appliquer_theme()
    en_tete("Prix des légumes en grande surface",
            "Ce que coûtent les légumes en supermarché depuis 2015 : la hausse sur dix ans, "
            "et les légumes dont le prix bouge le plus.")

    if not os.path.exists(CHEMIN_BASE):
        st.warning("Données de prix indisponibles pour le moment.")
        return
    with chargement_cotations("Chargement des prix des légumes…"):
        df = charger()
    if df.empty:
        st.warning("Données de prix des légumes indisponibles pour le moment.")
        return
    date_donnees = pd.to_datetime(df["date_recuperation"]).max().strftime("%d/%m/%Y")
    annees = annees_completes(df)

    df, garder_bio, mode = _filtres_communs(df)
    legumes = sorted(df["produit"].dropna().unique())
    defaut = [p for p in LEGUMES_SUIVIS if p in legumes] or legumes[:1]
    choix = st.multiselect("Légumes suivis", legumes, default=defaut[:MAX_COURBES], max_selections=MAX_COURBES,
                           format_func=str.capitalize, placeholder="Choisir des légumes")
    if not choix:
        st.info("Choisissez au moins un légume.")
        return
    hebdo_tous = prix_hebdo(df, garder_bio=garder_bio)
    hebdo = hebdo_tous[hebdo_tous["produit"].isin(choix)]
    if hebdo.empty:
        st.info("Pas de prix pour ce choix (filtres trop stricts ?).")
        return
    couleurs = couleurs_pour(choix)
    derniere_semaine = hebdo["date_debut"].max()

    # --- 1. Les prix de la semaine ---
    section(1, f"Les prix de la semaine du {derniere_semaine:%d/%m/%Y}",
            f"Prix moyen relevé en rayon ({mode}), comparé à la même période des 3 années précédentes.")
    lignes = []
    for produit in choix:
        c = comparaison_semaine(hebdo, produit)
        if c is None:
            continue
        hors_saison = (derniere_semaine - c["date"]).days > 21
        if hors_saison:
            detail = f"Pas relevé récemment · dernier prix le {c['date']:%d/%m/%Y}"
        elif c["habituel"]:
            detail = f"Habituellement {format(c['habituel'], '.2f').replace('.', ',')} €/kg à cette période"
        else:
            detail = "Pas assez d'historique pour comparer"
        lignes.append({"nom": produit.capitalize(), "couleur": couleurs[produit], "prix": c["prix"],
                       "ecart_pct": None if hors_saison else c["ecart_pct"], "detail": detail})
    cotes(lignes)
    ajouter_depuis_rayon(df[df["produit"].isin(choix)], "GMS légumes", "legumes")

    if len(annees) < 2:
        st.info("Il faut au moins deux années complètes de relevés pour les sections suivantes : "
                "lancez la collecte complète (`python scripts/collecte_gms_legumes.py`).")
        return

    # --- 2. Dix ans de hausse ---
    premiere = min(annees)
    section(2, "Dix ans de hausse",
            f"Prix moyen de chaque année, en base 100 en {premiere} : 130 veut dire 30 % plus cher "
            f"qu'en {premiere}. Seules les années complètes comptent (pas 2020, Covid, ni l'année en cours).")
    evo = evolution_annuelle(hebdo, annees)
    if evo.empty:
        st.info("Pas assez de relevés pour ce choix.")
    else:
        st.plotly_chart(graphique_indice(evo, couleurs, premiere),
                        width="stretch", config={"displayModeBar": False})
        derniere = evo[evo["annee"] == evo["annee"].max()].sort_values("indice", ascending=False)
        st.markdown(f"**Entre {premiere} et {int(evo['annee'].max())}** · " + " · ".join(
            f"{p.capitalize()} : {i - 100:+.0f} %".replace("-", "−")
            for p, i in zip(derniere["produit"], derniere["indice"])))

    # --- 3. Les prix les plus instables ---
    section(3, "Les prix les plus instables",
            "Coefficient de variation : de combien le prix s'écarte de sa moyenne au fil d'une année, "
            "en %. En rouge, la moitié la plus instable. Jusqu’à 12 légumes, classés selon leur instabilité.")
    vol = volatilite(hebdo_tous, annees)
    if vol.empty:
        st.info("Pas assez d'années de relevés pour classer les légumes.")
    else:
        st.plotly_chart(graphique_volatilite(vol.head(12)), width="stretch", config={"displayModeBar": False})
        plus, moins = vol.iloc[0], vol.iloc[-1]
        st.markdown(f"**Le plus instable** · {plus['produit'].capitalize()} : entre "
                    f"{format(plus['prix_min_annee'], '.2f').replace('.', ',')} et {format(plus['prix_max_annee'], '.2f').replace('.', ',')} €/kg dans une même année, "
                    f"en moyenne. **Le plus stable** · {moins['produit'].capitalize()}.")

    # --- 4. Semaine après semaine ---
    section(4, "Semaine après semaine",
            "Médiane de chaque semaine, toutes variétés et provenances. La courbe s'interrompt quand "
            "le légume n'est pas relevé (pas de relevés de mars à septembre 2020 : Covid).")
    if st.toggle("Afficher l’historique des prix", key="voir_historique_legumes"):
        annee_min, annee_max = int(hebdo["annee"].min()), int(hebdo["annee"].max())
        periode = (annee_min, annee_max)
        if annee_min < annee_max:
            periode = st.slider("Années affichées", annee_min, annee_max,
                                (max(annee_min, annee_max - 2), annee_max), key="periode_legumes")
        vue = hebdo[hebdo["annee"].between(*periode)]
        if vue.empty:
            st.info("Aucun prix pour la période choisie.")
        else:
            st.plotly_chart(graphique_hebdo(vue, couleurs), width="stretch",
                            config={"displayModeBar": False})

    source(f"Source : FranceAgriMer – RNM, marché 2502 « Légumes France DÉTAIL GMS », prix moyens "
           f"en € TTC le kg. Données récupérées le {date_donnees}. Traitement : projet AgroWatch.")


if __name__ == "__main__":
    st.set_page_config(page_title="AgroWatch · Prix des légumes", page_icon="🥕", layout="wide")
    afficher()
