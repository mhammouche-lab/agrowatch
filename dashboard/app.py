"""
Dashboard AgroWatch : assemble toutes les pages (personne 5).

Lancer depuis le dossier du projet :
    streamlit run dashboard/app.py

Avant, il faut les données :
    python scripts/api_rappels.py     (rappels -> data/clean/rappels.csv)
    python common/base.py             (tous les CSV de data/clean/ -> data/agrowatch.db)

Ajouter la page d'un autre membre : il écrit dashboard/page_xxx.py avec une fonction
afficher(). Elle est déjà prévue dans PAGES ci-dessous : dès que le fichier existe
dans le dossier dashboard/, la page apparaît toute seule. Sinon, on voit « à venir ».
"""

import importlib
import os
import sqlite3
import sys

import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

st.set_page_config(page_title="AgroWatch", layout="wide",
                   page_icon=os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "icone.svg"))

from api import calculs  # noqa: E402
from common.base import CHEMIN_BASE  # noqa: E402
from dashboard.theme import appliquer_theme, cartes_kpi, en_tete, section, source  # noqa: E402


def accueil():
    appliquer_theme()
    en_tete("AgroWatch : de la ferme au rayon",
            "De combien le prix augmente-t-il entre le marché de gros et le rayon ? "
            "Quand faut-il acheter ? Où trouver les rappels officiels ?")

    with st.container(key="accueil_actions"):
        panier, saison = st.columns(2)
        if panier.button("Comparer mon panier", icon=":material/shopping_basket:",
                         type="primary", width="stretch"):
            st.switch_page(pages_par_route["panier"])
        if saison.button("Voir les prix de saison", icon=":material/calendar_month:", width="stretch"):
            st.switch_page(pages_par_route["fruits"])

    # --- Chiffres clés ---
    lignes = []
    nb_prix, nb_series = 0, 0
    if os.path.exists(CHEMIN_BASE):
        con = sqlite3.connect(CHEMIN_BASE)
        for stade, code, n, du, au in con.execute(
                "SELECT stade, code_marche, COUNT(*), MIN(date_debut), MAX(date_debut) "
                "FROM prix GROUP BY stade, code_marche ORDER BY code_marche"):
            lignes.append({"Données": f"Prix · {stade} (marché {code})", "Lignes": n,
                           "Du": du, "Au": au})
            nb_prix += n
            nb_series += 1
        con.close()
    else:
        st.warning("Données de prix indisponibles pour le moment.")
    nb_rappels, dernier = 0, "—"
    if calculs.rappels_existent():
        r = calculs.rappels()
        nb_rappels = len(r)
        dernier = f"{r['date_publication'].max():%d/%m/%Y}"
        lignes.append({"Données": "Rappels · fruits et légumes", "Lignes": len(r),
                       "Du": f"{r['date_publication'].min():%Y-%m-%d}",
                       "Au": f"{r['date_publication'].max():%Y-%m-%d}"})

    cartes_kpi([
        {"motif": "mais", "libelle": "Relevés de prix", "valeur": f"{nb_prix:,}".replace(",", " "),
         "detail": "RNM · FranceAgriMer ",
         "badge": "chargés" if nb_prix else "en attente", "badge_ok": bool(nb_prix)},
        {"motif": "verger", "libelle": "Stades de marché", "valeur": f"{nb_series} / 4",
         "detail": "Gros, GMS, bio "},
        {"motif": "sillons", "libelle": "Rappels officiels", "valeur": nb_rappels,
         "detail": "RappelConso · DGCCRF ",
         "badge": "chargés" if nb_rappels else "non disponibles", "badge_ok": bool(nb_rappels)},
        {"motif": "ble", "libelle": "Dernier rappel", "valeur": dernier,
         "detail": "Fruits et légumes"},
    ])

    section(None, "À propos de ce tableau de bord")
    st.markdown(
        "Ce tableau de bord rassemble les prix des fruits et légumes relevés chaque semaine par "
        "le **Réseau des Nouvelles des Marchés** (FranceAgriMer) : au marché de gros de Rungis, "
        "en grande surface et en magasin bio, depuis 2015. Il ajoute les **rappels officiels** "
        "de produits publiés par l'État.\n\n"
        "Commencez par **Les 3 réponses**, puis explorez chaque page dans le menu à gauche.")

    section(None, "Les données chargées")
    if lignes:
        st.dataframe(lignes, hide_index=True, width="stretch")
    st.caption("Les mêmes données sont disponibles en JSON avec l'API : `uvicorn api.main:app --reload`, "
               "puis http://127.0.0.1:8000/docs")

    source("Sources : FranceAgriMer – RNM (rnm.franceagrimer.fr), réutilisation autorisée avec mention "
           "de la source ; RappelConso V2, DGCCRF (Licence Ouverte 2.0). "
           "Projet M1 Data & IA, Eugenia School.")


def page_a_venir(titre, qui):
    def afficher():
        appliquer_theme()
        en_tete(titre, "Cette rubrique est indisponible pour le moment.")
        st.info("Données indisponibles. Retrouvez les relevés chargés dans Mon panier.")
    return afficher


def charger_page(module, titre, qui):
    """Renvoie la fonction afficher() de dashboard/<module>.py, ou une page « à venir »."""
    try:
        return importlib.import_module(f"dashboard.{module}").afficher
    except ModuleNotFoundError as erreur:
        if erreur.name != f"dashboard.{module}":
            raise  # le fichier existe mais il lui manque une bibliothèque : on veut voir l'erreur
        return page_a_venir(titre, qui)


# (titre dans le menu, fichier dans dashboard/, auteur, adresse, icône)
PAGES = [
    ("Accueil", None, "personne 5", "accueil", ":material/space_dashboard:"),
    ("Les 3 réponses", "page_reponses", "personne 5", "reponses", ":material/insights:"),
    ("Prix des fruits", "page_prix_fruits", "personne 1", "fruits", ":material/nutrition:"),
    ("Prix des légumes", "page_prix_legumes", "personne 2", "legumes", ":material/eco:"),
    ("Mon panier (gros → rayon)", "page_panier", "personne 4", "panier", ":material/shopping_basket:"),
    ("Rappels", "page_rappels", "personne 5", "rappels", ":material/campaign:"),
]

try:
    from dashboard.panier_etat import hydrater, compter_articles, total_courant, couverture_courante
except ModuleNotFoundError as erreur:
    if erreur.name != "dashboard.panier_etat":
        raise
    hydrater = lambda: None
    compter_articles = lambda: 0
    total_courant = lambda: None
    couverture_courante = lambda: (0, 0)
hydrater()
nombre_panier = compter_articles()
montant_panier = total_courant()
badge = ""
if nombre_panier:
    badge = f" ({nombre_panier} article{'s' if nombre_panier > 1 else ''}"
    if montant_panier is not None:
        couverture = couverture_courante()
        prefixe = " · sous-total " if couverture and len(set(couverture)) > 1 else " · "
        badge += prefixe + f"{montant_panier:.2f} €".replace(".", ",")
    badge += ")"

pages = []
pages_par_route = {}
for titre, module, qui, adresse, icone in PAGES:
    fonction = accueil if module is None else charger_page(module, titre, qui)
    if adresse == "panier" and badge:
        titre = "Mon panier" + badge
    pages.append(st.Page(fonction, title=titre, url_path=adresse, icon=icone,
                         default=(module is None)))
    pages_par_route[adresse] = pages[-1]

st.html("""
<style>
.st-key-accueil_actions {
    padding:1rem 1.2rem; border:1px solid #1f5a2e3b; border-radius:16px;
    background:linear-gradient(130deg,#3e9b3a12,#f6b31b12);
}
.st-key-accueil_actions button {
    min-height:3.3rem; border-radius:12px; font-weight:650;
}
.st-key-accueil_actions button[kind="primary"] {
    background:#1f5a2e; border-color:#1f5a2e; color:white;
}
.st-key-accueil_actions button[kind="secondary"] {
    background:#fff; border:2px solid #1f5a2e; color:#1f5a2e;
}
[data-testid="stSidebarNavLink"] {min-height:44px;height:auto;white-space:normal;}
[data-testid="stSidebarNavLink"] span {white-space:normal;overflow-wrap:anywhere;}
.st-key-agrowatch_retour button {color:#1f5a2e;font-weight:650;min-height:44px;}
</style>
""")
page = st.navigation(pages)
accueil_route = pages_par_route["accueil"].url_path
pages_par_url = {p.url_path: p for p in pages}
historique = st.session_state.setdefault("agrowatch_historique", [])
if not historique or historique[-1] != page.url_path:
    historique.append(page.url_path)

if page.url_path != accueil_route:
    with st.container(key="agrowatch_retour"):
        precedente = historique[-2] if len(historique) > 1 else accueil_route
        if st.button("Retour", type="tertiary", icon=":material/arrow_back:", key="agrowatch_retour_action"):
            historique[:] = historique[:-2] if len(historique) > 1 else []
            st.switch_page(pages_par_url[precedente])

page.run()
