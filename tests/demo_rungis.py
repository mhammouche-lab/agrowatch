"""Affiche les résultats locaux du pilote RNM de la semaine 1."""

from pathlib import Path

import pandas as pd
import streamlit as st

DOSSIER = Path(__file__).resolve().parents[1] / "data" / "clean"
PREFIXE_BILAN = "rungis_rapprochement_s1_rnm_"
PREFIXE_RUNGIS = "rungis_echantillon_rnm_"
COMPARABLE = "comparable selon les libellés"
DECISIONS = {COMPARABLE, "exploratoire", "non comparable"}

st.set_page_config(page_title="AgroWatch · Pilote Rungis", layout="wide")
st.title("Rungis et grandes surfaces")
st.caption("AgroWatch · Démonstration du pilote de la semaine 1")

collectes = [
    fichier.stem.removeprefix(PREFIXE_BILAN)
    for fichier in sorted(DOSSIER.glob(f"{PREFIXE_BILAN}*.csv"), reverse=True)
    if (DOSSIER / fichier.name.replace(PREFIXE_BILAN, PREFIXE_RUNGIS, 1)).is_file()
]
if not collectes:
    st.info("Lancez le pilote RNM pour produire les CSV de la démo.")
    st.code("python -m analyses.4_echantillon_rungis", language="powershell")
    st.stop()

collecte = st.selectbox("Collecte et semaine RNM", collectes)
bilan = pd.read_csv(DOSSIER / f"{PREFIXE_BILAN}{collecte}.csv")
rungis = pd.read_csv(DOSSIER / f"{PREFIXE_RUNGIS}{collecte}.csv")
produits = sorted(bilan["produit"].unique())
selection = st.multiselect("Produits", produits, default=produits)
bilan = bilan.loc[bilan["produit"].isin(selection)]
rungis = rungis.loc[rungis["produit"].isin(selection)]

if "motif" in bilan:
    stats = bilan["statut"].value_counts()
    for colonne, statut in zip(st.columns(3), (COMPARABLE, "exploratoire", "non comparable")):
        colonne.metric(statut.capitalize(), int(stats.get(statut, 0)))
    st.caption("Comparaison des prix au kg TTC entre deux stades, pas estimation d'une marge.")
    paires = bilan["statut"].isin(DECISIONS)
else:
    paires = bilan["statut"].eq("candidat à vérifier sur les libellés")
    st.metric("Paires candidates non qualifiées (ancien export)", int(paires.sum()))

onglet_bilan, onglet_rungis = st.tabs(["Rapprochement gros et rayon", "Cotations Rungis"])
with onglet_bilan:
    st.dataframe(bilan.loc[paires] if st.checkbox("Afficher uniquement les paires") else bilan,
                 hide_index=True)
with onglet_rungis:
    colonnes = ["date_debut", "libelle_brut", "unite", "taxe", "prix_moyen", "prix_ttc_kg"]
    st.dataframe(rungis[colonnes], hide_index=True)

st.caption("Source · FranceAgriMer – Réseau des nouvelles des marchés (RNM)")
