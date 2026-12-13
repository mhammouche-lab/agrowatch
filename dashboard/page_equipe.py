"""
Page « Avancées de l'équipe » du dashboard (personne 5).

Résume en un seul endroit ce que chaque membre a ajouté sur GitHub : les conclusions de son
notebook, ses chiffres clés et ses figures, avec un lien vers la page qui va plus loin.
Les textes et chiffres viennent de api/equipe.py (AVANCEES), recopiés de leurs notebooks.

Lancer la page seule :  python -m streamlit run dashboard/page_equipe.py
"""

import os
import sys

import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api import equipe  # noqa: E402
from dashboard.theme import appliquer_theme, en_tete, section, source  # noqa: E402

# Page du dashboard qui va plus loin pour chaque membre (adresse dans dashboard/app.py)
PAGE_DETAIL = {"Personne 2": ("legumes", "Explorer les prix des légumes"),
               "Personne 3": ("bio", "Comparer bio et conventionnel"),
               "Personne 4": ("rungis", "Voir le pilote Rungis")}


def _lien(adresse, texte):
    """Lien vers une autre page, si dashboard/app.py l'a déclarée (sinon rien).
    app.py range ses pages dans st.session_state["pages_agrowatch"]."""
    pages = st.session_state.get("pages_agrowatch", {})
    if adresse in pages:
        st.page_link(pages[adresse], label=texte + " →")


def bloc(avancee, numero):
    section(numero, f"{avancee['sujet']}",
            f"{avancee['qui']} · mis à jour le {avancee['date']} · {avancee['ou']}")
    if avancee["chiffres"]:
        for col, (valeur, texte) in zip(st.columns(len(avancee["chiffres"])), avancee["chiffres"]):
            col.metric(texte, valeur)
    for phrase in avancee["a_retenir"]:
        st.markdown(f"- {phrase}")
    figures = equipe.figures_disponibles(avancee["figures"])
    if figures:
        for col, chemin in zip(st.columns(len(figures)), figures):
            col.image(chemin, width="stretch")
    adresse, texte = PAGE_DETAIL.get(avancee["qui"], (None, None))
    if adresse:
        _lien(adresse, texte)
    st.caption(f"Source : {avancee['source']}")


def afficher():
    appliquer_theme()
    en_tete("Avancées de l'équipe",
            "Ce que chaque membre a ajouté au projet cette semaine : nouvelles données, "
            "méthodes et premiers résultats.")
    for numero, avancee in enumerate(equipe.AVANCEES, 1):
        bloc(avancee, numero)
    source("Source : FranceAgriMer - RNM (rnm.franceagrimer.fr), réutilisation autorisée avec mention "
           "de la source. Résultats des notebooks de l'équipe AgroWatch.")


if __name__ == "__main__":
    st.set_page_config(page_title="AgroWatch · Avancées de l'équipe", layout="wide")
    afficher()
