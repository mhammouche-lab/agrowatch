"""
Page « Prix de gros · Rungis » du dashboard (personne 5, données et méthode de la personne 4).

Montre le pilote Rungis de la semaine 2 (docs/methode_rungis_s2.md) :
    - combien de jours ont été récupérés à la bonne date ;
    - si le mercredi représente bien la semaine (écart aux autres jours) ;
    - et, si les prix des grandes surfaces sont dans la base, l'écart gros → rayon
      sur ces mêmes semaines (question 1 du projet).

Données : fichiers de data/clean/ écrits par  python -m analyses.4_collecte_rungis
(rungis_etude_*.csv, rungis_couverture_etude_*.csv, rungis_representativite_etude_*.csv).
Sans ces fichiers, la page affiche les résultats publiés par la personne 4.

Lancer la page seule :  python -m streamlit run dashboard/page_rungis.py
"""

import os
import sys

import plotly.express as px
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api import equipe  # noqa: E402
from dashboard.theme import (SAUGE, TERRE_CUITE, appliquer_theme, en_tete,  # noqa: E402
                             mise_en_forme, section, source)

COULEUR_STATUT = {"exact": SAUGE, "date différente": TERRE_CUITE,
                  "absent": "#B9C0B5", "page inexploitable": "#B9C0B5"}


@st.cache_data
def charger():
    return equipe.rungis_pilote()


def resultats_publies():
    publie = next(a for a in equipe.AVANCEES if a["qui"] == "Personne 4")
    for col, (valeur, texte) in zip(st.columns(4), publie["chiffres"]):
        col.metric(texte, valeur)
    for phrase in publie["a_retenir"]:
        st.markdown(f"- {phrase}")


def afficher():
    appliquer_theme()
    en_tete("Prix de gros · Rungis",
            "Le marché de gros de Rungis, premier maillon de la chaîne : quel jour relever les prix, "
            "et combien le prix augmente jusqu'au rayon.")
    pilote = charger()
    resume = equipe.resume_pilote(pilote)

    # --- 1. Le pilote en chiffres ---
    section(1, "Le pilote de 3 semaines",
            "Tous les jours ouvrés du 9 au 27 novembre 2026 ont été demandés au RNM. Une page n'est gardée "
            "que si sa date, son marché, son unité et sa taxe sont les bons.")
    if resume is None:
        st.info("Les fichiers du pilote ne sont pas sur cet ordinateur : voici les résultats publiés par "
                "la personne 4 le 02/12/2026. Pour les recalculer : `python -m analyses.4_collecte_rungis`.")
        resultats_publies()
        source("Source : FranceAgriMer – RNM, marché 123 (MIN de Rungis). Méthode : personne 4 "
               "(docs/methode_rungis_s2.md). Traitement : projet AgroWatch.")
        return

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Jours à la bonne date", f"{resume['jours_exacts']} / {resume['jours_demandes']}")
    c2.metric("Cotations Rungis", f"{resume['cotations']:,}".replace(",", " "))
    if resume["ecart_median_pct"] is not None:
        c3.metric("Écart médian du mercredi", f"{resume['ecart_median_pct']:.2f} %".replace(".", ","))
        c4.metric("Comparaisons au-dessus de 10 %",
                  f"{resume['au_dessus_10_pct']} / {resume['comparaisons']}")

    couverture = pilote["couverture"]
    fig = px.bar(couverture, x="date_demandee", y="cotations", color="statut",
                 color_discrete_map=COULEUR_STATUT,
                 labels={"date_demandee": "", "cotations": "Cotations gardées", "statut": ""})
    fig.update_traces(hovertemplate="%{x} : %{y} cotations<extra>%{fullData.name}</extra>")
    st.plotly_chart(mise_en_forme(fig, hauteur=300), width="stretch", config={"displayModeBar": False})
    st.caption("« date différente » : le site a renvoyé un autre jour que celui demandé ; "
               "la page est gardée en preuve mais pas comptée.")

    # --- 2. Le mercredi suffit-il ? ---
    section(2, "Un relevé par semaine : le mercredi suffit-il ?",
            "Pour chaque produit, on compare le prix du mercredi à la médiane des autres jours de la même "
            "semaine. Plus l'écart est petit, plus le mercredi représente bien la semaine.")
    par_produit = equipe.ecart_mercredi_par_produit(pilote["representativite"])
    if par_produit.empty:
        st.info("Pas de comparaison possible (fichier de représentativité absent ou vide).")
    else:
        fig = px.bar(par_produit.sort_values("ecart_median_pct"), x="ecart_median_pct",
                     y=par_produit.sort_values("ecart_median_pct")["produit"].str.capitalize(),
                     orientation="h", custom_data=["ecart_max_pct", "comparaisons"],
                     labels={"ecart_median_pct": "Écart médian du mercredi (%)", "y": ""})
        fig.update_traces(marker_color=SAUGE, hovertemplate="%{y} : %{x:.2f} % (max %{customdata[0]:.1f} %, "
                                                            "%{customdata[1]} comparaisons)<extra></extra>")
        st.plotly_chart(mise_en_forme(fig, hauteur=90 + 30 * len(par_produit)),
                        width="stretch", config={"displayModeBar": False})

    # --- 3. Gros → rayon sur ces semaines ---
    section(3, "Du gros au rayon, sur les semaines du pilote",
            "Même semaine, même produit, même origine, conventionnel. Le prix de Rungis est converti "
            "de HT en TTC. L'écart n'est pas la marge du magasin : il paie aussi le transport, "
            "les pertes et les salaires.")
    ecart = equipe.ecart_gros_rayon_pilote(pilote["cotations"])
    if ecart.empty:
        st.info("Il faut aussi les prix des grandes surfaces de ces semaines dans la base "
                "(`gms_fruits.csv`, `gms_legumes.csv`, puis `python common/base.py`).")
    else:
        produits = sorted(ecart["produit"].unique())
        choix = st.multiselect("Produits", produits, default=produits[:6], format_func=str.capitalize,
                               key="rungis_produits")
        vue = ecart[ecart["produit"].isin(choix)]
        resume_produit = (vue.groupby("produit", as_index=False)
                             .agg(prix_gros=("prix_gros", "median"), prix_rayon=("prix_rayon", "median"),
                                  coefficient=("coefficient", "median")))
        longue = resume_produit.melt(id_vars=["produit", "coefficient"], value_vars=["prix_gros", "prix_rayon"],
                                     var_name="stade", value_name="prix")
        longue["stade"] = longue["stade"].map({"prix_gros": "Rungis (gros)", "prix_rayon": "Grande surface"})
        fig = px.bar(longue, x="produit", y="prix", color="stade", barmode="group",
                     color_discrete_map={"Rungis (gros)": SAUGE, "Grande surface": TERRE_CUITE},
                     labels={"produit": "", "prix": "€ TTC / kg", "stade": ""})
        st.plotly_chart(mise_en_forme(fig, hauteur=360), width="stretch", config={"displayModeBar": False})
        st.dataframe(vue.rename(columns={"produit": "Produit", "origine": "Origine", "semaine": "Semaine",
                                         "prix_gros": "Rungis (€/kg TTC)", "prix_rayon": "Rayon (€/kg TTC)",
                                         "ecart_pct": "Écart (%)", "coefficient": "Coefficient"}),
                     hide_index=True, width="stretch")

    source("Source : FranceAgriMer – RNM, marché 123 (MIN de Rungis, prix HT convertis en TTC) et "
           "DÉTAIL GMS. Méthode : personne 4 (docs/methode_rungis_s2.md). Fichiers : "
           + ", ".join(pilote["fichiers"]) + ". Traitement : projet AgroWatch.")


if __name__ == "__main__":
    st.set_page_config(page_title="AgroWatch · Rungis", layout="wide")
    afficher()
