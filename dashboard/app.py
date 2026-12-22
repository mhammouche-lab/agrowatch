import datetime
import sqlite3
import os
import sys

import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

st.set_page_config(page_title="AgroWatch", layout="wide",
                   page_icon=os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "icone.svg"))

from dashboard.preparer_donnees import base_prete, preparer  # noqa: E402

if not base_prete():
    with st.spinner("Première visite : téléchargement des prix et préparation de la base, "
                                        "cela peut prendre quelques minutes…"):
        preparer()

from api import calculs  # noqa: E402
from common.marches import CATEGORIES, ICONES_CATEGORIES  # noqa: E402
from dashboard import donnees  # noqa: E402
from dashboard.composants import cartes_rappels, style_composants  # noqa: E402
from dashboard.habillage import (appliquer_habillage, barre_haute, carte_etat, hero, icone,  # noqa: E402
                                 installer_graphiques)
from dashboard.theme import appliquer_theme, section, source  # noqa: E402

installer_graphiques()

from dashboard import (page_calendrier, page_categories, page_comparer, page_panier, page_mes_produits,  # noqa: E402
                       page_prix, page_prix_fruits, page_prix_legumes, page_rappels, page_simulateur,
                       page_villes)

MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
        "septembre", "octobre", "novembre", "décembre"]

CARTES = [
    ("Prix de gros", "Les prix au marché de gros, catégorie par catégorie.", "gros", "feuille"),
    ("Prix en supermarché", "Ce que vous payez en rayon, semaine après semaine.", "supermarche", "graphique"),
    ("Gros ou supermarché ?", "Combien de fois plus cher entre le gros et le rayon.", "comparer", "couches"),
    ("Comparer les catégories", "Viande, poisson, fruits… qui a le plus augmenté ?", "categories", "curseurs"),
    ("Comparer les villes", "Lille, Lyon, Marseille… sur une carte de France.", "villes", "boussole"),
    ("Mes produits et mon panier", "Suivez vos produits et le prix de votre panier.", "mes-produits", "panier"),
    ("Le calendrier d'achat", "Les mois où chaque produit est le moins cher.", "calendrier", "calendrier"),
    ("Les rappels", "Les produits rappelés par l'État et pourquoi.", "rappels", "alerte"),
]


@st.cache_data
def charger_rappels():
    return calculs.rappels()


def chiffres():
    df = donnees.semaines()
    nb_prix = 0
    if calculs.base_existe():
        con = sqlite3.connect(calculs.CHEMIN_BASE)
        nb_prix = con.execute("SELECT COUNT(*) FROM prix").fetchone()[0]
        con.close()
    return df, nb_prix


def cartes_pages():
    for depart in range(0, len(CARTES), 4):
        for i, (col, (titre, texte, adresse, ico)) in enumerate(zip(st.columns(4), CARTES[depart:depart + 4])):
            with col.container(height=176, key=f"p5carte_{depart + i}"):
                st.markdown(f'<span style="width:36px;height:36px;border-radius:10px;background:#EAF3E6;'
                            f'display:grid;place-items:center">{icone(ico)}</span>'
                            f'<div style="font-weight:600;font-size:1rem;margin:12px 0 4px 0">{titre}</div>'
                            f'<div style="color:#5B675E;font-size:.86rem;line-height:1.45">{texte}</div>',
                            unsafe_allow_html=True)
                donnees.lien(adresse, "Ouvrir →")


def cartes_categories(df):
    evolutions = {l["categorie"]: l["evolution"] for l in page_categories.evolutions("Gros", "Sans le bio")}
    for col, categorie in zip(st.columns(len(CATEGORIES)), CATEGORIES):
        produits = df.loc[df["categorie"] == categorie, "produit"].nunique()
        evol = evolutions.get(categorie)
        if evol is None:
            texte_evol = ""
        else:
            couleur = "#9A3E14" if evol > 0 else "#24621F"
            chiffre = f"{abs(evol):.1f}".replace(".", ",")
            texte_evol = (f'<div style="color:{couleur};font-weight:600;font-size:.9rem;margin-top:6px">'
                          f'{"▲" if evol > 0 else "▼"} {chiffre} % en un an</div>')
        with col.container(key=f"p5carte_cat_{categorie}"):
            st.markdown(f'<div style="font-size:1.8rem;line-height:1">{ICONES_CATEGORIES[categorie]}</div>'
                        f'<div style="font-weight:600;font-size:1rem;margin:10px 0 2px 0">{categorie}</div>'
                        f'<div style="color:#5B675E;font-size:.82rem">{produits} produits suivis</div>{texte_evol}',
                        unsafe_allow_html=True)
            if st.button("Voir les prix", key=f"bouton_{categorie}", type="tertiary"):
                donnees.aller("gros", categorie)


def bons_plans():
    mois = datetime.date.today().month
    saison = page_calendrier.saison("Fruits et légumes", "Supermarché", "Sans le bio")
    ce_mois = saison[(saison["mois"] == mois) & (saison["ecart_pct"] <= -3)].sort_values("ecart_pct").head(3)
    if ce_mois.empty:
        st.caption("Aucun produit nettement moins cher que d'habitude ce mois-ci.")
        return
    hebdo = donnees.par_semaine(donnees.filtrer(circuit="Supermarché", produits=list(ce_mois["produit"])))
    derniers = hebdo.sort_values("semaine").groupby("produit").tail(1).set_index("produit")
    couleurs = {p: c for p, c in zip(ce_mois["produit"], ["#3E9B3A", "#6CBF4B", "#9ACD4E", "#1F5A2E"])}
    donnees.cartes_prix([{"nom": p.capitalize(), "couleur": couleurs[p], "prix": derniers.loc[p, "prix"],
                          "unite": derniers.loc[p, "unite"], "evolution": e,
                          "texte_ecart": f"en {MOIS[mois - 1]} en moyenne",
                          "detail": f"Dernier prix en supermarché, semaine du {derniers.loc[p, 'semaine']:%d/%m}"}
                         for p, e in zip(ce_mois["produit"], ce_mois["ecart_pct"]) if p in derniers.index])
    donnees.lien("calendrier", "Voir tout le calendrier d'achat →")


def accueil():
    appliquer_theme()
    style_composants()
    df, nb_prix = chiffres()
    nb_rappels = len(charger_rappels()) if calculs.rappels_existent() else 0
    dernier = donnees.date_fr(df["semaine"].max()) if len(df) else "—"

    hero("AgroWatch : de la ferme au rayon",
         "Suivez le prix de ce que vous mangez, du marché de gros jusqu'au supermarché, "
         "pour savoir quoi acheter, où et quand.",
         pastilles=[(f"Prix à jour : {dernier}", "vert"), ("FranceAgriMer – RNM", "gris"), ("RappelConso", "gris")],
         stats=[(f"{nb_prix / 1e6:.1f} million".replace(".", ","), "prix relevés", "graphique"),
                (df["produit"].nunique(), "produits", "panier"),
                (df.loc[df["ville"] != "France", "ville"].nunique(), "villes", "boussole"),
                ((df["semaine"].min() + datetime.timedelta(days=7)).year if len(df) else "—", "suivi depuis", "calendrier"),
                (nb_rappels, "rappels officiels", "alerte")])

    if df.empty:
        st.warning("Les prix ne sont pas encore chargés : lancez `python common/base.py`.")
        return

    section(None, "Les grandes catégories", "Évolution des prix au marché de gros sur un an (produit médian).")
    cartes_categories(df)

    section(None, "Ce que vous pouvez faire ici")
    cartes_pages()

    gauche, droite = st.columns([1.4, 1])
    with gauche:
        section(None, f"Les bons plans de {MOIS[datetime.date.today().month - 1]}",
                "Fruits et légumes moins chers que d'habitude à cette période.")
        bons_plans()
    with droite:
        section(None, "Les derniers rappels")
        if nb_rappels:
            cartes_rappels(charger_rappels().head(2))
            donnees.lien("rappels", "Tous les rappels →")

    source("Sources : FranceAgriMer – RNM (rnm.franceagrimer.fr), réutilisation autorisée avec mention "
           "de la source ; RappelConso, DGCCRF (Licence Ouverte 2.0). Projet M1 Data & IA, Eugenia School.")


PAGES = [
    ("Découvrir", "Accueil", accueil, "accueil", ":material/space_dashboard:"),
    ("Les prix", "Prix de gros", page_prix.gros, "gros", ":material/warehouse:"),
    ("Les prix", "Prix en supermarché", page_prix.supermarche, "supermarche", ":material/storefront:"),
    ("Les prix", "Gros ou supermarché ?", page_comparer.afficher, "comparer", ":material/compare_arrows:"),
    ("Les prix", "Prix des fruits", page_prix_fruits.afficher, "fruits", ":material/nutrition:"),
    ("Les prix", "Prix des légumes", page_prix_legumes.afficher, "legumes", ":material/eco:"),
    ("Comparer", "Les catégories", page_categories.afficher, "categories", ":material/category:"),
    ("Comparer", "Les villes", page_villes.afficher, "villes", ":material/map:"),
    ("Pour moi", "Mes produits et panier", page_mes_produits.afficher, "mes-produits", ":material/shopping_basket:"),
    ("Pour moi", "Comparer des références", page_panier.afficher,
     "comparer-references", ":material/compare_arrows:"),
    ("Pour moi", "Le calendrier d'achat", page_calendrier.afficher, "calendrier", ":material/calendar_month:"),
    ("Pour moi", "Les rappels", page_rappels.afficher, "rappels", ":material/campaign:"),
    ("Outils", "Simulateur de prix", page_simulateur.afficher, "simulateur", ":material/tune:"),
]

PAGES_PAR_ADRESSE = {}
pages = {}
for rubrique, titre, fonction, adresse, symbole in PAGES:
    page = st.Page(fonction, title=titre, url_path=adresse, icon=symbole, default=(adresse == "accueil"))
    pages.setdefault(rubrique, []).append(page)
    PAGES_PAR_ADRESSE[adresse] = page
st.session_state["pages_agrowatch"] = PAGES_PAR_ADRESSE

navigation = st.navigation(pages)
appliquer_habillage()


def lancer_recherche():
    st.session_state["recherche_rappels"] = st.session_state["recherche_globale"]
    st.session_state["aller_aux_rappels"] = bool(st.session_state["recherche_globale"].strip())
    st.session_state["recherche_globale"] = ""


if calculs.rappels_existent():
    carte_etat("Données à jour", f"Dernier rappel le {charger_rappels()['date_publication'].max():%d/%m/%Y}. "
               "Prix : FranceAgriMer – RNM.")
milieu = barre_haute(navigation.title, liens=[("Source RNM", "https://rnm.franceagrimer.fr")])
milieu.text_input("Rechercher", key="recherche_globale", on_change=lancer_recherche,
                  placeholder="Rechercher un produit ou une marque dans les rappels…",
                  label_visibility="collapsed", icon=":material/search:")
if st.session_state.pop("aller_aux_rappels", False):
    st.switch_page(PAGES_PAR_ADRESSE["rappels"])


def afficher_retour():
    adresse = navigation.url_path or "accueil"
    historique = st.session_state.setdefault("historique_pages", [])
    if not historique or historique[-1] != adresse:
        historique.append(adresse)
    if adresse == "accueil":
        return
    with st.container(key="navigation_retour"):
        st.html("""
        <style>
        .st-key-navigation_retour button {
            padding: 0; min-height: 1.5rem; border: 0; background: transparent;
        }
        .st-key-navigation_retour button { translate: 18px -7px; }
        .st-key-navigation_retour button p { color: #34763e; font-weight: 400; }
        </style>
        """)
        if st.button("← Retour", type="tertiary"):
            historique.pop()
            st.switch_page(PAGES_PAR_ADRESSE[historique[-1] if historique else "accueil"])


afficher_retour()
navigation.run()
