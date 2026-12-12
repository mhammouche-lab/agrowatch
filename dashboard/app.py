import importlib
import os
import sqlite3
import sys

import pandas as pd
import streamlit as st

DOSSIER_DASHBOARD = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(DOSSIER_DASHBOARD))

st.set_page_config(page_title="AgroWatch", layout="wide",
                   page_icon=os.path.join(DOSSIER_DASHBOARD, "assets", "icone.svg"))

from api import calculs
from common.base import CHEMIN_BASE
from dashboard.theme import appliquer_theme, cartes_kpi, en_tete, section, source
from scripts.export_json import categorie

NOMS_CATEGORIES = {
    "fruits_vegetables": "Fruits et légumes",
    "meat": "Viande",
    "fish": "Poisson",
    "dairy_eggs": "Produits laitiers et œufs",
    "flowers": "Fleurs",
}

NB_MARCHES = 40


def lire_resume():
    con = sqlite3.connect(CHEMIN_BASE)
    resume = pd.read_sql_query(
        "SELECT code_marche, marche, stade, COUNT(*) AS lignes, MIN(date_debut) AS du, MAX(date_debut) AS au "
        "FROM prix GROUP BY code_marche, marche, stade", con)
    con.close()
    resume["categorie"] = [NOMS_CATEGORIES[categorie(code)] for code in resume["code_marche"]]
    return resume


def accueil():
    appliquer_theme()
    en_tete("AgroWatch : de la ferme au rayon",
            "De combien le prix augmente-t-il entre le marché de gros et le rayon ? "
            "Quand faut-il acheter ? Où trouver les rappels officiels ?")

    resume = pd.DataFrame(columns=["code_marche", "marche", "stade", "lignes", "du", "au", "categorie"])
    if os.path.exists(CHEMIN_BASE):
        resume = lire_resume()
    else:
        st.warning("La base data/agrowatch.db n'existe pas encore : lancez python common/base.py")

    nb_rappels = 0
    dernier_rappel = "-"
    if calculs.rappels_existent():
        rappels = calculs.rappels()
        nb_rappels = len(rappels)
        dernier_rappel = rappels["date_publication"].max().strftime("%d/%m/%Y")

    nb_prix = int(resume["lignes"].sum())
    cartes_kpi([
        {"libelle": "Relevés de prix", "valeur": f"{nb_prix:,}".replace(",", " "),
         "detail": "FranceAgriMer - RNM"},
        {"libelle": "Marchés chargés", "valeur": f"{len(resume)} / {NB_MARCHES}",
         "detail": "Grandes surfaces, magasins bio et grossistes"},
        {"libelle": "Rappels officiels", "valeur": nb_rappels, "detail": "RappelConso, DGCCRF"},
        {"libelle": "Dernier rappel", "valeur": dernier_rappel, "detail": "Fruits et légumes"},
    ])

    section(None, "À propos")
    st.markdown(
        "Ce tableau de bord rassemble les prix des produits frais relevés par le "
        "**Réseau des Nouvelles des Marchés** (FranceAgriMer) : fruits et légumes, viande, poisson, "
        "produits laitiers et œufs, fleurs. Les prix viennent des grandes surfaces, des magasins bio "
        "et des grossistes de 10 villes, une date par semaine depuis 2015. "
        "On ajoute les **rappels officiels** de fruits et légumes publiés par l'État.\n\n"
        "Commencez par **Les 3 réponses**, puis choisissez une page dans le menu à gauche.")

    section(None, "Les données chargées")
    if len(resume) > 0:
        par_categorie = resume.groupby("categorie", as_index=False).agg(
            marches=("code_marche", "count"), lignes=("lignes", "sum"), du=("du", "min"), au=("au", "max"))
        st.dataframe(par_categorie, hide_index=True, width="stretch")
        with st.expander("Le détail par marché"):
            st.dataframe(resume, hide_index=True, width="stretch")

    source("Sources : FranceAgriMer - RNM (rnm.franceagrimer.fr), réutilisation autorisée avec mention "
           "de la source ; RappelConso V2, DGCCRF (Licence Ouverte 2.0). Projet M1 Data & IA, Eugenia School.")


def page_a_venir(titre, qui):
    def afficher():
        appliquer_theme()
        en_tete(titre, f"Page en cours ({qui}).")
        st.info(f"Cette page apparaîtra quand le fichier de {qui} sera dans le dossier dashboard/.")
    return afficher


def charger_page(fichier, titre, qui):
    if os.path.exists(os.path.join(DOSSIER_DASHBOARD, fichier + ".py")):
        module = importlib.import_module("dashboard." + fichier)
        return module.afficher
    return page_a_venir(titre, qui)


PAGES = [
    ("Accueil", None, "personne 5", "accueil", ":material/home:"),
    ("Les 3 réponses", "page_reponses", "personne 5", "reponses", ":material/insights:"),
    ("Prix des fruits", "page_prix_fruits", "personne 1", "fruits", ":material/nutrition:"),
    ("Prix des légumes", "page_prix_legumes", "personne 2", "legumes", ":material/eco:"),
    ("Grossistes par ville", "page_grossistes", "personne 5", "grossistes", ":material/location_city:"),
    ("Viande, poisson, laitiers, fleurs", "page_produits", "personne 5", "produits", ":material/set_meal:"),
    ("Mon panier", "page_panier", "personne 4", "panier", ":material/shopping_basket:"),
    ("Rappels", "page_rappels", "personne 5", "rappels", ":material/campaign:"),
]

pages = []
for titre, fichier, qui, adresse, icone in PAGES:
    if fichier is None:
        fonction = accueil
    else:
        fonction = charger_page(fichier, titre, qui)
    pages.append(st.Page(fonction, title=titre, url_path=adresse, icon=icone, default=(fichier is None)))

st.navigation(pages).run()
