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

pages = []
pages_par_route = {}
for titre, module, qui, adresse, icone in PAGES:
    fonction = accueil if module is None else charger_page(module, titre, qui)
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
 .st-key-agrowatch_retour {
    position:fixed; top:calc(3.3rem + 3px); width:max-content; z-index:20;
}
.st-key-agrowatch_retour button {
    min-height:0; padding:2px 7px; border:0; border-radius:999px; font-size:.86rem;
    background:#1f5a2e; color:#fff; box-shadow:none; font-weight:650;
}
.st-key-agrowatch_retour button:hover:not(:disabled) {background:#164724; color:#fff;}
.st-key-agrowatch_retour button:focus-visible {outline:2px solid #1f5a2e; outline-offset:2px;}
.st-key-agrowatch_retour button:disabled {opacity:1; background:#e8f0e5; color:#39543d;}
@media (max-width:768px) {
    .st-key-agrowatch_retour {margin-inline-start:2.5rem;}
}
</style>
""")
page = st.navigation(pages)
accueil_route = pages_par_route["accueil"].url_path
pages_par_url = {p.url_path: p for p in pages}
historique = st.session_state.setdefault("agrowatch_historique", [])
if not historique or historique[-1] != page.url_path:
    historique.append(page.url_path)

with st.container(key="agrowatch_retour"):
    precedente = historique[-2] if len(historique) > 1 else accueil_route
    if st.button("Retour", type="tertiary", key="agrowatch_retour_action",
                 disabled=len(historique) == 1 and page.url_path == accueil_route):
        historique.pop()
        st.switch_page(pages_par_url[precedente])

page.run()
