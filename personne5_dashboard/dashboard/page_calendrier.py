import datetime

import streamlit as st

from common.marches import CATEGORIES
from dashboard import donnees, theme
from dashboard.habillage import hero, pastille

MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
        "septembre", "octobre", "novembre", "décembre"]


@st.cache_data(show_spinner="Calcul du calendrier…")
def saison(categorie, circuit, bio):
    return donnees.saisonnalite(donnees.filtrer(categorie=categorie, circuit=circuit, bio=bio))


def afficher():
    theme.appliquer_theme()
    mois = datetime.date.today().month
    hero("Le calendrier d'achat",
         "Chaque produit a ses mois où il est moins cher. Le calendrier les montre en vert, mois par mois.",
         pastilles=[(f"Nous sommes en {MOIS[mois - 1]}", "vert"), ("Moyenne de plusieurs années", "gris")])

    c1, c2 = st.columns([1, 1.3])
    circuit = c1.segmented_control("Où", ["Supermarché", "Gros"], default="Supermarché", key="circuit_calendrier") or "Supermarché"
    with c2:
        bio = donnees.choix_bio("bio_calendrier")
    disponibles = [c for c in CATEGORIES if len(donnees.filtrer(categorie=c, circuit=circuit, bio="Avec le bio"))]
    categorie = donnees.choix_categorie("cat_calendrier", disponibles)

    tableau = saison(categorie, circuit, bio)
    if tableau.empty:
        st.info("Pas assez d'années complètes pour ce choix.")
        return

    ce_mois = tableau[tableau["mois"] == mois].sort_values("ecart_pct")
    bons = ce_mois[ce_mois["ecart_pct"] <= -3].head(6)
    theme.section(None, f"Les bons plans de {MOIS[mois - 1]}",
                  "Les produits qui sont, en moyenne, le moins chers ce mois-ci par rapport au reste de l'année.")
    if bons.empty:
        st.caption("Aucun produit de cette catégorie n'est nettement moins cher ce mois-ci.")
    else:
        st.markdown('<div style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:8px">' + "".join(
            pastille(f"{p.capitalize()}  {e:+.0f} %".replace("-", "−"), "vert") for p, e in
            zip(bons["produit"], bons["ecart_pct"])) + "</div>", unsafe_allow_html=True)

    produits = sorted(tableau["produit"].unique())
    cle = f"produits_calendrier_{circuit}_{categorie}"
    if cle not in st.session_state:
        st.session_state[cle] = list(ce_mois["produit"].head(4)) + list(ce_mois["produit"].tail(4))
    choix = st.multiselect("Produits", produits, key=cle, format_func=str.capitalize)
    if st.toggle("Afficher tous les produits de la catégorie", key=f"tous_{cle}"):
        choix = produits
    if not choix:
        return
    theme.section(None, "Le calendrier",
                  "Vert : moins cher que la moyenne de l'année. Orange : plus cher. Les cases vides manquent de données.")
    st.plotly_chart(donnees.calendrier(tableau, choix), width="stretch", config=donnees.SANS_GRAPHIQUE_OUTILS)

    theme.source("Méthode : pour chaque année complète, prix de chaque mois comparé à la moyenne de l'année, "
                 "puis moyenne sur au moins 3 années. Source : FranceAgriMer – RNM.")
