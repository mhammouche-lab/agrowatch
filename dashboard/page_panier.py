"""Page Mon panier. Depuis la racine : python -m streamlit run dashboard/page_panier.py."""

from math import isfinite
from pathlib import Path

import pandas as pd
import streamlit as st

from dashboard.theme import appliquer_theme, en_tete


RACINE = Path(__file__).resolve().parents[1]
DONNEES = RACINE / "data" / "clean"
SOURCES = {
    "Rungis": ("rungis.csv", "rungis_echantillon_rnm_2026-12-02_s2026-11-23.csv"),
    "GMS légumes": ("gms_legumes.csv", "gms_echantillon_rnm_2026-12-02_s2026-11-23.csv"),
    "GMS fruits": ("gms_fruits.csv", None),
}


def totaliser(selection, prix):
    """Renvoie le sous-total et les références sans prix; jamais 0 pour un prix absent."""
    sous_total, absentes = 0.0, []
    for reference, kg in selection.items():
        kg = float(kg)
        if not isfinite(kg) or kg <= 0:
            raise ValueError("La quantité doit être strictement positive et finie.")
        valeur = prix.get(reference)
        if valeur is None or not isfinite(valeur) or valeur <= 0:
            absentes.append(reference)
        else:
            sous_total += kg * valeur
    return round(sous_total, 2), absentes


def afficher():
    appliquer_theme()
    en_tete("Mon panier", "FranceAgriMer - RNM | Cotations en € TTC/kg")
    marche = st.selectbox("Marché", list(SOURCES))
    final, pilote = SOURCES[marche]
    chemin = DONNEES / final
    if not chemin.is_file():
        if not pilote or not (DONNEES / pilote).is_file():
            st.info("Aucune donnée disponible pour ce marché.")
            return
        chemin = DONNEES / pilote
        st.warning("Mode pilote : échantillon de novembre 2026, pas un prix actuel.")
    df = pd.read_csv(chemin, usecols=["date_debut", "unite", "libelle_brut", "prix_ttc_kg"])
    df = df.loc[df["unite"].eq("kg") & df["libelle_brut"].notna()].dropna(subset=["date_debut"])
    if df.empty:
        st.info("Aucune cotation au kilo dans cet export.")
        return
    jours = sorted(df["date_debut"].unique(), reverse=True)
    jour = st.selectbox("Date de cotation", jours)
    df["prix_ttc_kg"] = pd.to_numeric(df["prix_ttc_kg"], errors="coerce")
    prix = df.loc[df["date_debut"].eq(jour)].groupby("libelle_brut")["prix_ttc_kg"].agg(
        lambda s: s.iloc[0] if len(s) == 1 else float("nan")
    ).to_dict()
    references = st.multiselect("Références", list(prix))
    if not references:
        st.info("Sélectionne les références à ajouter au panier.")
        return
    quantites = {
        ref: st.number_input(f"{ref} (kg)", min_value=0.1, value=1.0, step=0.1, key=ref)
        for ref in references
    }
    montant, absentes = totaliser(quantites, prix)
    if len(absentes) == len(references):
        st.warning("Total indisponible : aucun article sélectionné n’a de prix exploitable.")
    else:
        st.metric("Sous-total des articles cotés" if absentes else "Total du panier",
                  f"{montant:.2f} €".replace(".", ","))
    if absentes:
        st.caption("Sans prix exploitable : " + ", ".join(absentes))
    st.caption("Estimation à partir des cotations d’un seul marché. Ce n’est pas un devis.")


if __name__ == "__main__":
    afficher()
