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

st.set_page_config(page_title="AgroWatch", page_icon="🥕", layout="wide")

from api import calculs  # noqa: E402
from common.base import CHEMIN_BASE  # noqa: E402
from dashboard.theme import appliquer_theme, en_tete, section, source  # noqa: E402


def accueil():
    appliquer_theme()
    en_tete("AgroWatch : de la ferme au rayon",
            "De combien le prix augmente-t-il entre le marché de gros et le rayon ? "
            "Quand faut-il acheter ? Où trouver les rappels officiels ?")
    st.markdown(
        "Ce tableau de bord rassemble les prix des fruits et légumes relevés chaque semaine par "
        "le **Réseau des Nouvelles des Marchés** (FranceAgriMer) : au marché de gros de Rungis, "
        "en grande surface et en magasin bio, depuis 2015. Il ajoute les **rappels officiels** "
        "de produits publiés par l'État.\n\n"
        "Commencez par **Les 3 réponses**, puis explorez chaque page dans le menu à gauche.")

    section(None, "Les données chargées")
    lignes = []
    if os.path.exists(CHEMIN_BASE):
        con = sqlite3.connect(CHEMIN_BASE)
        for stade, code, n, du, au in con.execute(
                "SELECT stade, code_marche, COUNT(*), MIN(date_debut), MAX(date_debut) "
                "FROM prix GROUP BY stade, code_marche ORDER BY code_marche"):
            lignes.append({"Données": f"Prix · {stade} (marché {code})", "Lignes": n,
                           "Du": du, "Au": au})
        con.close()
    else:
        st.warning("La base `data/agrowatch.db` n'existe pas encore : lancez `python common/base.py`.")
    if calculs.rappels_existent():
        r = calculs.rappels()
        lignes.append({"Données": "Rappels · fruits et légumes", "Lignes": len(r),
                       "Du": f"{r['date_publication'].min():%Y-%m-%d}",
                       "Au": f"{r['date_publication'].max():%Y-%m-%d}"})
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
        en_tete(titre, f"Page en cours de construction ({qui}).")
        st.info(f"Cette page apparaîtra dès que le fichier de {qui} sera dans le dossier `dashboard/`.")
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
    ("Accueil", None, "personne 5", "accueil", "🏠"),
    ("Les 3 réponses", "page_reponses", "personne 5", "reponses", "🎯"),
    ("Prix des fruits", "page_prix_fruits", "personne 1", "fruits", "🍎"),
    ("Prix des légumes", "page_prix_legumes", "personne 2", "legumes", "🥕"),
    ("Mon panier (gros → rayon)", "page_panier", "personne 4", "panier", "🧺"),
    ("Rappels", "page_rappels", "personne 5", "rappels", "⚠️"),
]

pages = []
for titre, module, qui, adresse, icone in PAGES:
    fonction = accueil if module is None else charger_page(module, titre, qui)
    pages.append(st.Page(fonction, title=titre, url_path=adresse, icon=icone,
                         default=(module is None)))

st.navigation(pages).run()
