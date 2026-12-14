"""
Page « Prix des fruits » du dashboard (personne 1).

Lancer la page seule (depuis le dossier du projet, après  python common/base.py) :
    streamlit run dashboard/page_prix_fruits.py

Dans l'application complète (dashboard/app.py, personne 5) :
    from dashboard.page_prix_fruits import afficher
    afficher()

Données : table prix de data/agrowatch.db, marché RNM 2503 (fruits en grande surface),
prix en € TTC le kg uniquement. Style : dashboard/theme.py et .streamlit/config.toml.
"""

import os
import sys

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.base import CHEMIN_BASE, lire_prix
from dashboard.theme import chargement_cotations
from dashboard.theme import (ECHELLE_PRIX, ENCRE_CLAIRE, appliquer_theme, cotes, couleurs_pour,
                             en_tete, mise_en_forme, section, source)

from dashboard.controles_prix import MAX_COURBES, ajouter_depuis_rayon, axe_temps

CODE_MARCHE = 2503
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin",
        "juil.", "août", "sept.", "oct.", "nov.", "déc."]
FRUITS_SUIVIS = ["pomme", "poire", "clémentine", "fraise"]  # les fruits des 10 produits du projet
MIN_SEMAINES = 45  # une année compte pour la saisonnalité si elle a au moins 45 semaines de relevés
MIN_ANNEES = 3     # un mois n'est affiché que s'il a des prix dans au moins 3 années
ANNEES_COMPARAISON = 5  # « cette année face aux 5 années précédentes »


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


def bande_annees_precedentes(hebdo, produit, semaines_par_annee, nb_annees=ANNEES_COMPARAISON):
    """Pour le graphique « cette année face aux années précédentes ».

    Renvoie (annee_en_cours, cette_annee, bande) :
      cette_annee : prix de chaque semaine de l'année la plus récente
      bande       : pour chaque numéro de semaine (1 à 53), le minimum, la médiane et le
                    maximum des nb_annees années complètes précédentes"""
    serie = hebdo[hebdo["produit"] == produit].copy()
    if serie.empty:
        return None, serie, pd.DataFrame()
    serie["semaine"] = serie["date_debut"].dt.isocalendar().week.astype(int)
    annee_en_cours = int(serie["annee"].max())
    completes = set(semaines_par_annee[semaines_par_annee >= MIN_SEMAINES].index)
    precedentes = [a for a in range(annee_en_cours - nb_annees, annee_en_cours) if a in completes]
    cette_annee = serie[serie["annee"] == annee_en_cours].sort_values("date_debut")
    passe = serie[serie["annee"].isin(precedentes)]
    bande = (passe.groupby("semaine")["prix_ttc_kg"]
                  .agg(bas="min", mediane="median", haut="max", nb_annees="count")
                  .reset_index())
    bande = bande[bande["nb_annees"] >= MIN_ANNEES]
    bande.attrs["annees"] = precedentes
    return annee_en_cours, cette_annee, bande


# ---------------------------------------------------------------------------
# Chargement des données
# ---------------------------------------------------------------------------

@st.cache_data(show_spinner=False)
def charger():
    df = lire_prix(code_marche=CODE_MARCHE, au_kg=True)
    semaines_par_annee = df.groupby(df["date_debut"].dt.year)["date_debut"].nunique()
    return df, semaines_par_annee


def _filtres_communs(df):
    """Filtres bio / origine de la personne 3 (dashboard/filtres.py), s'ils sont déjà dans main.

    Sans ces filtres, on garde seulement le conventionnel (hors bio), comme le notebook
    1_saisonnalite_fruits : mélanger bio et conventionnel fausserait les prix et les mois.
    Renvoie (df filtré, texte qui décrit ce qui est affiché)."""
    try:
        from dashboard.filtres import afficher_filtres
    except ImportError:
        return df[~df["bio"]], "conventionnel, hors bio"
    df = afficher_filtres(df, cle="fruits")
    if df.empty:
        return df, "aucun prix"
    if df["bio"].nunique() > 1:
        st.caption("⚠️ Bio et conventionnel sont mélangés : choisissez « Bio » ou « Conventionnel » "
                   "dans les filtres pour des prix et des mois comparables.")
        return df, "bio et conventionnel mélangés"
    return df, ("bio" if df["bio"].all() else "conventionnel, hors bio")


# ---------------------------------------------------------------------------
# Graphiques
# ---------------------------------------------------------------------------

def _axe_mois(fig):
    """Axe des semaines (1 à 53) étiqueté avec les mois."""
    debuts = [1, 5, 9, 14, 18, 22, 27, 31, 36, 40, 44, 49]  # semaine qui contient le 1er du mois, environ
    fig.update_xaxes(tickmode="array", tickvals=debuts, ticktext=MOIS, range=[0.5, 53.5])


def graphique_annee(annee, cette_annee, bande, couleur):
    fig = go.Figure()
    if len(bande):
        annees = bande.attrs.get("annees", [])
        periode = f"{min(annees)}-{max(annees)}" if annees else "années précédentes"
        fig.add_trace(go.Scatter(x=bande["semaine"], y=bande["haut"], mode="lines",
                                 line=dict(width=0), hoverinfo="skip", showlegend=False))
        fig.add_trace(go.Scatter(x=bande["semaine"], y=bande["bas"], mode="lines", line=dict(width=0),
                                 fill="tonexty", fillcolor="rgba(201,165,76,0.25)",
                                 name=f"Plus bas et plus hauts {periode}", hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=bande["semaine"], y=bande["mediane"], mode="lines",
                                 line=dict(color=ENCRE_CLAIRE, width=1.4, dash="dot"),
                                 name=f"Médiane {periode}",
                                 hovertemplate="Semaine %{x} : %{y:.2f} €/kg<extra>médiane</extra>"))
    fig.add_trace(go.Scatter(x=cette_annee["semaine"], y=cette_annee["prix_ttc_kg"],
                             mode="lines+markers", line=dict(color=couleur, width=3), marker=dict(size=4),
                             name=str(annee),
                             customdata=cette_annee["date_debut"].dt.strftime("%d/%m/%Y"),
                             hovertemplate="%{customdata} : %{y:.2f} €/kg<extra>" + str(annee) + "</extra>"))
    _axe_mois(fig)
    fig.update_yaxes(title_text="€ TTC / kg", rangemode="tozero")
    return mise_en_forme(fig, hauteur=360).update_layout(separators=", ")


def graphique_calendrier(saison, produits):
    """Calendrier d'achat : une ligne par fruit, une case par mois, vert = moins cher."""
    tableau = (saison.assign(ecart=saison["indice"] - 100)
                     .pivot(index="produit", columns="mois", values="ecart")
                     .reindex(index=produits, columns=range(1, 13)))
    texte = tableau.map(lambda v: "" if pd.isna(v) else f"{v:+.0f} %".replace("-", "−"))
    fig = go.Figure(go.Heatmap(
        z=tableau.values, x=MOIS, y=[p.capitalize() for p in tableau.index],
        text=texte.values, texttemplate="%{text}", textfont=dict(size=12),
        colorscale=ECHELLE_PRIX, zmid=0, zmin=-20, zmax=20, xgap=3, ygap=3,
        colorbar=dict(title=dict(text="vs moyenne<br>de l'année", side="top"), ticksuffix=" %",
                      thickness=10, len=0.9, outlinewidth=0),
        hovertemplate="%{y}, %{x} : %{text} vs la moyenne de l'année<extra></extra>",
        hoverongaps=False))
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(showline=False, ticks="", side="top")
    return mise_en_forme(fig, hauteur=max(280, 125 + 46 * len(tableau))).update_layout(separators=", ")


def graphique_long_terme(hebdo, couleurs):
    fig = px.line(couper_les_trous(hebdo), x="date_debut", y="prix_ttc_kg", color="produit",
                  render_mode="svg",
                  color_discrete_map=couleurs,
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
    en_tete("Prix des fruits en grande surface",
            "Ce que coûtent les fruits en supermarché, semaine après semaine depuis 2015, "
            "et le bon moment pour les acheter.")

    if not os.path.exists(CHEMIN_BASE):
        st.warning("Données de prix indisponibles pour le moment.")
        return
    with chargement_cotations("Chargement des prix des fruits…"):
        df, semaines_par_annee = charger()
    if df.empty:
        st.warning("Données de prix des fruits indisponibles pour le moment.")
        return
    date_donnees = pd.to_datetime(df["date_recuperation"]).max().strftime("%d/%m/%Y")

    df, mode = _filtres_communs(df)
    fruits = sorted(df["produit"].dropna().unique())
    defaut = [f for f in FRUITS_SUIVIS if f in fruits] or fruits[:1]
    choix = st.multiselect("Fruits suivis", fruits, default=defaut[:MAX_COURBES], max_selections=MAX_COURBES,
                           format_func=str.capitalize, placeholder="Choisir des fruits")
    if not choix:
        st.info("Choisissez au moins un fruit.")
        return
    hebdo = prix_hebdo(df[df["produit"].isin(choix)])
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
            detail = f"Hors saison · dernier relevé le {c['date']:%d/%m/%Y}"
        elif c["habituel"]:
            detail = f"Habituellement {format(c['habituel'], '.2f').replace('.', ',')} €/kg à cette période"
        else:
            detail = "Pas assez d'historique pour comparer"
        lignes.append({"nom": produit.capitalize(), "couleur": couleurs[produit], "prix": c["prix"],
                       "ecart_pct": None if hors_saison else c["ecart_pct"], "detail": detail})
    cotes(lignes)
    ajouter_depuis_rayon(df[df["produit"].isin(choix)], "GMS fruits", "fruits")

    # --- 2. Cette année face aux années précédentes ---
    section(2, "Cette année face aux années précédentes",
            "La courbe montre le prix de l'année en cours. La zone dorée va du prix le plus bas au plus "
            "haut des 5 années précédentes, à la même semaine ; le pointillé est leur médiane.")
    produit = st.selectbox("Fruit", choix, format_func=str.capitalize, key="fruit_annee")
    annee, cette_annee, bande = bande_annees_precedentes(hebdo, produit, semaines_par_annee)
    if cette_annee.empty:
        st.info("Pas de prix cette année pour ce fruit.")
    else:
        st.plotly_chart(graphique_annee(annee, cette_annee, bande, couleurs[produit]),
                        width="stretch", config={"displayModeBar": False})

    # --- 3. Le calendrier d'achat ---
    section(3, "Le calendrier d'achat",
            "Écart moyen au prix de l'année, mois par mois, sur toutes les années complètes. "
            "Vert : moins cher que d'habitude. Case vide : fruit hors saison.")
    saison = indice_par_mois(hebdo, semaines_par_annee)
    if saison.empty:
        st.info("Pas assez d'années de données pour ce choix.")
    else:
        dans_saison = [p for p in choix if p in set(saison["produit"])]
        st.plotly_chart(graphique_calendrier(saison, dans_saison),
                        width="stretch", config={"displayModeBar": False})
        meilleurs = saison.loc[saison.groupby("produit")["indice"].idxmin()].set_index("produit")
        st.markdown("**Le meilleur mois** · " + " · ".join(
            f"{p.capitalize()} : {MOIS[int(meilleurs.loc[p, 'mois']) - 1]} "
            f"(−{100 - meilleurs.loc[p, 'indice']:.0f} %)" for p in dans_saison))

    # --- 4. Dix ans de prix ---
    section(4, "Dix ans de prix",
            "Médiane de chaque semaine, toutes variétés et provenances. La courbe s'interrompt quand "
            "le fruit n'est pas relevé (hors saison, et pas de relevés de mars à septembre 2020 : Covid).")
    if st.toggle("Afficher l’historique des prix", key="voir_historique_fruits"):
        annee_min, annee_max = int(hebdo["annee"].min()), int(hebdo["annee"].max())
        periode = (annee_min, annee_max)
        if annee_min < annee_max:
            periode = st.slider("Années affichées", annee_min, annee_max,
                                (max(annee_min, annee_max - 2), annee_max), key="periode_fruits")
        vue = hebdo[hebdo["annee"].between(*periode)]
        if vue.empty:
            st.info("Aucun prix pour la période choisie.")
        else:
            st.plotly_chart(graphique_long_terme(vue, couleurs), width="stretch",
                            config={"displayModeBar": False})

    source(f"Source : FranceAgriMer – RNM, marché 2503 « Fruits France DÉTAIL GMS », prix moyens "
           f"en € TTC le kg. Données récupérées le {date_donnees}. Traitement : projet AgroWatch.")


if __name__ == "__main__":
    st.set_page_config(page_title="AgroWatch · Prix des fruits", page_icon="🍎", layout="wide")
    afficher()
