"""
Filtres communs du dashboard : bio et origine (personne 3).

Toutes les pages les utilisent de la même façon :

    from dashboard.filtres import afficher_filtres
    df_filtre = afficher_filtres(df)          # dans la barre latérale Streamlit

La logique est dans filtrer(), une fonction pandas sans Streamlit,
qu'on peut tester et réutiliser dans les notebooks.
"""

import pandas as pd

CHOIX_BIO = ["Tous", "Bio", "Conventionnel"]
ORIGINES = ["France", "Import", "inconnue"]


def preparer_bio(df):
    """Colonne bio toujours booléenne, et True pour les magasins spécialisés bio."""
    df = df.copy()
    if df["bio"].dtype != bool:
        df["bio"] = df["bio"].astype(str).str.lower().isin(["true", "1", "vrai"])
    if "stade" in df.columns:
        df.loc[df["stade"] == "Détail magasins bio", "bio"] = True
    return df


def filtrer(df, bio="Tous", origines=None):
    """Filtre un DataFrame au format commun (common/schema.md).

    bio      : "Tous", "Bio" ou "Conventionnel"
    origines : liste parmi "France", "Import", "inconnue" (None = toutes)
    """
    if bio not in CHOIX_BIO:
        raise ValueError(f"bio doit être l'un de {CHOIX_BIO}, pas {bio!r}")
    df = preparer_bio(df)
    if bio == "Bio":
        df = df[df["bio"]]
    elif bio == "Conventionnel":
        df = df[~df["bio"]]
    if origines is not None:
        df = df[df["origine"].isin(origines)]
    return df


def afficher_filtres(df, cle="", dans_sidebar=True, bio_defaut="Conventionnel"):
    """Affiche les deux filtres dans Streamlit et renvoie le DataFrame filtré.

    cle        : un petit texte différent par page (ex. "fruits"), pour que Streamlit
                 ne confonde pas les filtres de deux pages.
    bio_defaut : choix affiché à l'ouverture. "Conventionnel" par défaut, car mélanger bio
                 et conventionnel fausse les prix moyens ; la page bio peut mettre "Tous".
    """
    import streamlit as st

    zone = st.sidebar if dans_sidebar else st
    zone.markdown("### Filtres")
    bio = zone.radio("Mode de production", CHOIX_BIO, index=CHOIX_BIO.index(bio_defaut),
                     horizontal=True, key=f"filtre_bio_{cle}")
    origines_dispo = [o for o in ORIGINES if o in set(df["origine"].dropna())]
    origines = zone.multiselect("Origine", origines_dispo, default=origines_dispo,
                                key=f"filtre_origine_{cle}")

    df_filtre = filtrer(df, bio=bio, origines=origines)
    zone.caption(f"{len(df_filtre)} prix sur {len(df)}")
    return df_filtre


if __name__ == "__main__":
    # Démo : streamlit run dashboard/filtres.py
    import os

    import streamlit as st

    dossier = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    donnees = pd.read_csv(os.path.join(dossier, "data", "fake.csv"), parse_dates=["date_debut"])
    st.title("Démo des filtres bio et origine")
    resultat = afficher_filtres(donnees, bio_defaut="Tous")
    st.dataframe(resultat[["date_debut", "stade", "produit", "origine", "bio", "unite", "prix_ttc_kg"]])
