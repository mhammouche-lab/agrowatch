"""Affiche les résultats du pilote RNM de la semaine 1."""

from pathlib import Path

import pandas as pd
import streamlit as st


DOSSIER = Path(__file__).resolve().parents[1] / "data" / "clean"
PREFIXE_BILAN = "rungis_rapprochement_s1_rnm_"
CANDIDAT = "candidat à vérifier sur les libellés"

st.set_page_config(page_title="AgroWatch · Pilote Rungis", layout="wide")
st.title("Rungis et grandes surfaces")
st.caption("AgroWatch · Démonstration du pilote de la semaine 1")

# Les noms ISO trient les collectes dans l'ordre chronologique.
bilans = sorted(DOSSIER.glob(f"{PREFIXE_BILAN}*.csv"), reverse=True)
dates = [
    fichier.stem.removeprefix(PREFIXE_BILAN)
    for fichier in bilans
    if (DOSSIER / fichier.name.replace(PREFIXE_BILAN, "rungis_echantillon_rnm_")).is_file()
]
if not dates:
    st.info("Lancez le pilote RNM pour produire les deux CSV de la démo.")
    st.code("python -m analyses.4_echantillon_rungis", language="powershell")
    st.stop()

date_collecte = st.selectbox("Date de collecte", dates)
bilan = pd.read_csv(DOSSIER / f"{PREFIXE_BILAN}{date_collecte}.csv")
rungis = pd.read_csv(DOSSIER / f"rungis_echantillon_rnm_{date_collecte}.csv")
produits = sorted(bilan["produit"].unique())
selection = st.multiselect("Produits", produits, default=produits)
bilan = bilan.loc[bilan["produit"].isin(selection)]
rungis = rungis.loc[rungis["produit"].isin(selection)]
candidats = bilan.loc[bilan["statut"].eq(CANDIDAT)]

st.metric("Paires candidates", len(candidats))
st.caption("Une paire candidate reste à vérifier sur les libellés et les caractéristiques du produit.")
onglet_bilan, onglet_rungis = st.tabs(["Rapprochement gros et rayon", "Cotations Rungis"])
with onglet_bilan:
    if st.checkbox("Afficher uniquement les paires candidates"):
        bilan = candidats
    st.dataframe(bilan, hide_index=True)
with onglet_rungis:
    colonnes = ["date_debut", "libelle_brut", "unite", "taxe", "prix_moyen", "prix_ttc_kg"]
    st.dataframe(rungis[colonnes], hide_index=True)

st.caption("Source · FranceAgriMer – Réseau des nouvelles des marchés (RNM)")
