import datetime
import html
import json
import os
import sqlite3

import pandas as pd
import streamlit as st

from common.base import CHEMIN_BASE, DOSSIER_PROJET
from common.marches import CATEGORIES, COULEURS_CATEGORIES, ICONES_CATEGORIES, VILLES
from dashboard import theme

FICHIER_FAVORIS = os.path.join(DOSSIER_PROJET, "data", "mes_produits.json")
CHOIX_BIO = ["Sans le bio", "Avec le bio", "Bio uniquement"]
MOIS_COURTS = ["janv.", "févr.", "mars", "avr.", "mai", "juin",
               "juil.", "août", "sept.", "oct.", "nov.", "déc."]
SANS_GRAPHIQUE_OUTILS = {"displayModeBar": False}
PALETTE = ["#1F5A2E", "#D2622A", "#3C6E91", "#F6B31B", "#6CBF4B", "#7A5195", "#B5577E", "#8A6540",
           "#9ACD4E", "#C0392B"]


def palette(noms):
    return {n: PALETTE[i % len(PALETTE)] for i, n in enumerate(noms)}


@st.cache_data(show_spinner="Chargement des prix…")
def semaines():
    if not os.path.exists(CHEMIN_BASE):
        return pd.DataFrame(columns=["semaine", "categorie", "circuit", "ville", "code_marche",
                                     "produit", "bio", "unite", "prix"])
    con = sqlite3.connect(CHEMIN_BASE)
    df = pd.read_sql_query("SELECT * FROM semaines", con)
    con.close()
    df["semaine"] = pd.to_datetime(df["semaine"])
    df["bio"] = df["bio"].astype(bool)
    df.loc[df["produit"] == "oeuf", "categorie"] = "Lait, fromage et œufs"
    return df


@st.cache_data(show_spinner=False)
def prix_habituels():
    df = semaines()
    df = df[(df["circuit"] == "Gros") & (df["unite"] == "€ TTC / kg")]
    return df.groupby(["produit", "bio"], as_index=False)["prix"].median().rename(columns={"prix": "habituel"})


def enlever_erreurs_unite(df):
    df = df.merge(prix_habituels(), on=["produit", "bio"], how="left")
    rapport = df["prix"] / df["habituel"]
    erreur = (df["circuit"] == "Gros") & (df["unite"] == "€ TTC / kg") & ((rapport > 4) | (rapport < 0.25))
    return df[~erreur].drop(columns="habituel")


def prix_comparables(df):
    df = enlever_erreurs_unite(df)
    cantines = (df["code_marche"] == 3017) & df["produit"].isin(["oeuf", "lait uht"])
    df = df[~cantines].copy()
    par_100 = (df["produit"] == "oeuf") & (df["unite"] == "€ HT / 100 pièces")
    df.loc[par_100, "prix"] = df.loc[par_100, "prix"] * 6 / 100
    df.loc[par_100, "unite"] = "€ HT / boîte de 6"
    hors_taxe = df["unite"].str.startswith("€ HT")
    tva = df["categorie"].map(lambda c: 1.10 if c == "Fleurs" else 1.055).astype(float)
    df["prix"] = df["prix"].where(~hors_taxe, df["prix"] * tva)
    df["unite"] = df["unite"].str.replace("€ HT", "€ TTC")
    return df


def filtrer(categorie=None, circuit=None, ville=None, bio="Sans le bio", produits=None):
    df = semaines()
    if categorie:
        df = df[df["categorie"] == categorie]
    if circuit:
        df = df[df["circuit"] == circuit]
    if ville and ville != "Toutes les villes":
        df = df[df["ville"] == ville]
    if bio == "Sans le bio":
        df = df[~df["bio"]]
    elif bio == "Bio uniquement":
        df = df[df["bio"]]
    if produits is not None:
        df = df[df["produit"].isin(produits)]
    return df


def unite_principale(df):
    if df.empty:
        return df
    comptes = df.groupby(["produit", "unite"]).size().reset_index(name="n")
    gardees = comptes.sort_values("n").groupby("produit").tail(1)[["produit", "unite"]]
    return df.merge(gardees, on=["produit", "unite"])


def par_semaine(df):
    df = unite_principale(df)
    return df.groupby(["produit", "unite", "semaine"], as_index=False)["prix"].median()


def par_mois(df):
    df = unite_principale(df)
    if df.empty:
        return pd.DataFrame(columns=["produit", "unite", "mois", "prix"])
    df = df.assign(mois=df["semaine"].dt.to_period("M").dt.to_timestamp())
    return df.groupby(["produit", "unite", "mois"], as_index=False)["prix"].median()


CLASSIQUES = {
    "Fruits et légumes": ["tomate", "pomme", "carotte", "pomme de terre"],
    "Viande": ["boeuf", "porc", "poulet", "agneau"],
    "Produits de la mer": ["saumon", "cabillaud", "crevette", "huître"],
    "Lait, fromage et œufs": ["beurre", "camembert", "comté", "oeuf"],
    "Fleurs": ["rose", "tulipe", "chrysanthème", "orchidée"],
}


def produits_les_plus_suivis(df, combien=4):
    if df.empty:
        return []
    presents = set(df["produit"])
    classiques = [p for p in CLASSIQUES.get(df["categorie"].iloc[0], []) if p in presents]
    if len(classiques) >= 2:
        return classiques[:combien]
    recents = df[df["semaine"] >= df["semaine"].max() - pd.Timedelta(days=365)]
    return list(recents.groupby("produit")["semaine"].nunique().sort_values(ascending=False).head(combien).index)


def evolution_un_an(mensuel):
    lignes = []
    for (produit, unite), s in mensuel.groupby(["produit", "unite"]):
        s = s.set_index("mois")["prix"]
        fin = s.index.max()
        recent = s[s.index > fin - pd.DateOffset(months=3)]
        avant = s[(s.index > fin - pd.DateOffset(months=15)) & (s.index <= fin - pd.DateOffset(months=12))]
        if len(recent) and len(avant):
            lignes.append({"produit": produit, "unite": unite, "prix": recent.iloc[-1],
                           "mois": fin, "evolution": (recent.mean() / avant.mean() - 1) * 100})
    return pd.DataFrame(lignes, columns=["produit", "unite", "prix", "mois", "evolution"])


def saisonnalite(df):
    hebdo = par_semaine(df)
    if hebdo.empty:
        return pd.DataFrame(columns=["produit", "mois", "ecart_pct"])
    hebdo["annee"] = hebdo["semaine"].dt.year
    hebdo["mois"] = hebdo["semaine"].dt.month
    semaines_par_an = hebdo.groupby(["produit", "annee"])["semaine"].nunique()
    completes = semaines_par_an[semaines_par_an >= 40].reset_index()[["produit", "annee"]]
    hebdo = hebdo.merge(completes, on=["produit", "annee"])
    if hebdo.empty:
        return pd.DataFrame(columns=["produit", "mois", "ecart_pct"])
    hebdo["indice"] = hebdo["prix"] / hebdo.groupby(["produit", "annee"])["prix"].transform("mean")
    par_an = hebdo.groupby(["produit", "annee", "mois"], as_index=False)["indice"].mean()
    saison = par_an.groupby(["produit", "mois"]).agg(indice=("indice", "mean"),
                                                     annees=("annee", "nunique")).reset_index()
    saison = saison[saison["annees"] >= 3]
    saison["ecart_pct"] = (saison["indice"] - 1) * 100
    return saison[["produit", "mois", "ecart_pct"]]


def conseil(hebdo_produit):
    s = hebdo_produit.sort_values("semaine")
    if s.empty:
        return None, None
    dernier = s.iloc[-1]
    jour = dernier["semaine"].day_of_year
    annee = dernier["semaine"].year
    avant = s[s["semaine"].dt.year.between(annee - 3, annee - 1)]
    proches = avant[(avant["semaine"].dt.day_of_year - jour).abs() <= 14]
    if proches.empty:
        return dernier, None
    return dernier, (dernier["prix"] / proches["prix"].median() - 1) * 100


def choix_bio(cle, defaut="Sans le bio"):
    choix = st.segmented_control("Bio", CHOIX_BIO, default=defaut, key=cle)
    return choix or defaut


def choix_categorie(cle, disponibles=None):
    disponibles = disponibles or CATEGORIES
    demande = st.session_state.pop("categorie_demandee", None)
    if demande in disponibles:
        st.session_state[cle] = demande
    if st.session_state.get(cle) not in disponibles:
        st.session_state[cle] = disponibles[0]
    choix = st.segmented_control("Catégorie", disponibles, key=cle,
                                 format_func=lambda c: f"{ICONES_CATEGORIES[c]}  {c}")
    return choix or disponibles[0]


def choix_periode(cle, df, defaut=5):
    if df.empty:
        return df
    premiere, derniere = int(df["semaine"].dt.year.min()), int(df["semaine"].dt.year.max())
    if premiere == derniere:
        return df
    debut, fin = st.slider("Période", premiere, derniere, (max(premiere, derniere - defaut), derniere), key=cle)
    return df[df["semaine"].dt.year.between(debut, fin)]


def courbes(mensuel, titre_y=None, couleurs=None, hauteur=380):
    import plotly.graph_objects as go
    produits = list(dict.fromkeys(mensuel["produit"]))
    couleurs = couleurs or palette(produits)
    fig = go.Figure()
    for produit in produits:
        s = mensuel[mensuel["produit"] == produit]
        unite = s["unite"].iloc[0]
        fig.add_trace(go.Scatter(x=s["mois"], y=s["prix"], name=produit.capitalize(), mode="lines",
                                 line=dict(color=couleurs.get(produit), width=2.4, shape="spline", smoothing=0.6),
                                 hovertemplate=f"%{{x|%b %Y}} : %{{y:.2f}} {unite}<extra>{produit}</extra>"))
    unites = mensuel["unite"].unique()
    fig.update_yaxes(title_text=titre_y or (unites[0] if len(unites) == 1 else "Prix"), rangemode="tozero")
    fig.update_layout(hovermode="x unified", legend=dict(orientation="h", y=1.08, x=0))
    return theme.mise_en_forme(fig, hauteur=hauteur)


def calendrier(saison, produits):
    import plotly.graph_objects as go
    tableau = saison.pivot(index="produit", columns="mois", values="ecart_pct").reindex(
        index=produits, columns=range(1, 13))
    texte = tableau.map(lambda v: "" if pd.isna(v) else f"{v:+.0f} %".replace("-", "−"))
    fig = go.Figure(go.Heatmap(
        z=tableau.values, x=MOIS_COURTS, y=[p.capitalize() for p in tableau.index],
        text=texte.values, texttemplate="%{text}", textfont=dict(size=11),
        colorscale=theme.ECHELLE_PRIX, zmid=0, zmin=-20, zmax=20, xgap=3, ygap=3, showscale=False,
        hovertemplate="%{y}, %{x} : %{text} par rapport à la moyenne de l'année<extra></extra>",
        hoverongaps=False))
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(showline=False, ticks="", side="top")
    mois = datetime.date.today().month - 1
    fig.add_shape(type="rect", xref="x", yref="paper", x0=mois - 0.5, x1=mois + 0.5, y0=0, y1=1,
                  line=dict(color=theme.VERT_FORET, width=2), fillcolor="rgba(0,0,0,0)")
    fig = theme.mise_en_forme(fig, hauteur=70 + 38 * len(tableau))
    fig.update_layout(margin=dict(l=16, r=16, t=40, b=14))
    return fig


def cartes_prix(lignes):
    blocs = []
    for l in lignes:
        if l.get("evolution") is None or pd.isna(l.get("evolution")):
            ecart = '<span class="ecart">—</span>'
        else:
            e = l["evolution"]
            classe = "aw-plus" if e > 0 else "aw-moins"
            fleche = "▲" if e > 0 else "▼"
            ecart = f'<span class="ecart {classe}">{fleche} {abs(e):.0f} % {html.escape(l.get("texte_ecart", "en un an"))}</span>'
        unite = html.escape(l["unite"].replace("€ ", "").replace("TTC / ", ""))
        blocs.append(
            f'<div class="aw-cote"><div class="nom"><span class="pastille" style="background:{l["couleur"]}">'
            f'</span>{html.escape(l["nom"])}</div>'
            f'<div class="prix">{prix_fr(l["prix"])} € <small>/ {unite}</small></div>{ecart}'
            f'<div class="detail">{html.escape(l.get("detail", ""))}</div></div>')
    st.markdown(f'<div class="aw-cotes">{"".join(blocs)}</div>', unsafe_allow_html=True)


def lien(adresse, texte, icone=None):
    pages = st.session_state.get("pages_agrowatch", {})
    if adresse in pages:
        st.page_link(pages[adresse], label=texte, icon=icone)


def aller(adresse, categorie=None):
    if categorie:
        st.session_state["categorie_demandee"] = categorie
    st.switch_page(st.session_state["pages_agrowatch"][adresse])


def lire_favoris():
    if os.path.exists(FICHIER_FAVORIS):
        with open(FICHIER_FAVORIS, encoding="utf-8") as f:
            return json.load(f)
    return ["tomate", "pomme", "pomme de terre", "poulet", "saumon"]


def ecrire_favoris(produits):
    with open(FICHIER_FAVORIS, "w", encoding="utf-8") as f:
        json.dump(produits, f, ensure_ascii=False, indent=2)


def couleur_categorie(categorie):
    return COULEURS_CATEGORIES.get(categorie, theme.VERT)


def coordonnees():
    return pd.DataFrame([{"ville": v, "lat": la, "lon": lo} for v, (la, lo) in VILLES.items()])


def prix_fr(p):
    return f"{p:.2f}".replace(".", ",")


def date_fr(d):
    return f"{MOIS_COURTS[d.month - 1]} {d.year}"
