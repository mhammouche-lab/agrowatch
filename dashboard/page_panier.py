"""Page Mon panier. Depuis la racine : python -m streamlit run dashboard/page_panier.py."""

from datetime import date
from math import isfinite
from pathlib import Path
from unicodedata import normalize
from urllib.parse import quote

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


CHAMPS_REFERENCE = ("libelle_brut", "produit", "origine", "conditionnement", "bio")


def signature(ligne):
    """Une correspondance exige le même libellé et des caractéristiques connues."""
    if ligne["origine"] not in ("France", "Import") or ligne["bio"] not in (True, False):
        return None
    if any(pd.isna(ligne[c]) or not str(ligne[c]).strip() for c in CHAMPS_REFERENCE):
        return None
    return tuple(" ".join(str(ligne[c]).casefold().split()) for c in CHAMPS_REFERENCE)


def semaine(jour):
    return date.fromisoformat(jour).isocalendar()[:2]


ILLUSTRATIONS = (
    '<path fill="#f3d37e" d="M4 23h56v17H4z"/><path fill="#1f5a2e" d="m2 23 8-11h44l8 11z"/>'
    '<path fill="#6ba35c" d="M15 27h14v10H15zm20 0h14v10H35z"/>'
    '<path fill="#fff5ce" d="M8 40h48v3H8z"/>',
    # GMS légumes : carotte, brocoli et poivron.
    '<path fill="#377045" d="M37 24h7l-2 17h-9z"/>'
    '<path fill="#558b4d" d="M23 22a8 8 0 0 1 5-12 9 9 0 0 1 16-2 8 8 0 0 1 8 13c-3 5-7 5-11 3-5 5-10 3-13 0-2 0-4-1-5-2z"/>'
    '<path fill="#e89334" d="M20 18c6 2 6 6 2 11L7 43c-2 2-4 0-3-3l8-20c1-3 5-4 8-2z"/>'
    '<path fill="#387645" d="M16 19c-1-6-4-9-8-12 0 6 2 10 8 12zm3 0c1-5 6-7 10-7-2 5-5 7-10 7z"/>'
    '<path fill="#bd493d" d="M48 22c3-1 5 1 7 0 6-1 9 5 7 11-2 7-6 10-11 10-5 0-8-5-8-10 0-6 1-10 5-11z"/>'
    '<path fill="#387645" d="M52 24c-1-5 1-7 5-8l1 3c-3 0-3 2-3 5z"/>',
    # GMS fruits : pomme, bananes et raisin.
    '<path fill="#c94e45" d="M16 16c-6-5-13 0-13 9 0 7 5 16 11 16 2 0 3-2 5-2s3 2 5 2c5 0 9-9 9-16 0-8-6-14-13-9z"/>'
    '<path fill="#4a8047" d="M18 16C17 9 21 5 29 5c0 6-4 10-11 11z"/>'
    '<path fill="#f3c24d" d="M31 28c10 2 17-3 22-13l4 2c-2 14-13 20-27 17z"/>'
    '<path fill="#df9e32" d="M32 35c10 3 19-1 28-13l3 2c-5 13-16 19-30 17z"/>'
    '<path fill="#4c7743" d="m45 10 2-6 3 1-2 7z"/>'
    '<g fill="#775486"><circle cx="40" cy="12" r="4"/><circle cx="48" cy="12" r="4"/>'
    '<circle cx="44" cy="18" r="4"/><circle cx="36" cy="18" r="4"/><circle cx="40" cy="24" r="4"/></g>',
)


def cartes_marche(colonne):
    """Sélecteur natif : clic sur la carte ou navigation au clavier."""
    images = []
    for indice, dessin in enumerate(ILLUSTRATIONS, start=1):
        svg = quote(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 48">{dessin}</svg>', safe="")
        images.append(
            f'.st-key-panier_marche [role="radiogroup"] label:nth-child({indice})::before'
            f'{{background-image:url("data:image/svg+xml,{svg}");}}'
        )
    st.html("""
    <style>
    .st-key-panier_marche [role="radiogroup"] {
        display:grid !important; grid-template-columns:repeat(3,minmax(0,1fr)); width:100%;
        gap:.5rem;
    }
    .st-key-panier_marche [role="radiogroup"] label {
        display:grid; grid-template-columns:auto minmax(0,1fr); align-items:center; min-width:0; gap:.3rem;
        margin:0; padding:.4rem; overflow-wrap:anywhere; border:1px solid #1f5a2e45; border-radius:14px;
        background:#1f5a2e09; cursor:pointer; box-sizing:border-box;
    }
    .st-key-panier_marche [role="radiogroup"] label::before {
        content:""; grid-column:1/-1; display:block; height:3.1rem;
        background-size:contain; background-position:center; background-repeat:no-repeat;
    }
    .st-key-panier_marche [role="radiogroup"] label:hover,
    .st-key-panier_marche [role="radiogroup"] label:focus-within {outline:2px solid #3e783e;}
    .st-key-panier_marche [role="radiogroup"] label:has(input:checked) {
        background:#3e9b3a26; border-color:#1f5a2e; box-shadow:inset 0 0 0 1px #1f5a2e;
    }
    """ + "".join(images) + "</style>")
    return colonne.radio("Marché", list(SOURCES), horizontal=True, key="panier_marche")


def fichier_marche(marche):
    final, pilote = SOURCES[marche]
    if (DONNEES / final).is_file():
        return DONNEES / final, False
    if pilote and (DONNEES / pilote).is_file():
        return DONNEES / pilote, True
    return None, False


@st.cache_data(show_spinner=False, max_entries=8)
def lire_cotations(chemin, modification):
    colonnes = ["date_debut", "unite", "prix_ttc_kg", *CHAMPS_REFERENCE]
    df = pd.read_csv(chemin, usecols=colonnes) if chemin else pd.DataFrame(columns=colonnes)
    return df.loc[df["unite"].eq("kg") & df["libelle_brut"].notna()].dropna(subset=["date_debut"])


def sans_accents(texte):
    return normalize("NFKD", texte.casefold()).encode("ascii", "ignore").decode("ascii")


def rechercher(df, mots):
    noms = df["libelle_brut"].drop_duplicates()
    normalises = noms.map(sans_accents)
    resultat = pd.Series(True, index=noms.index)
    for mot in mots:
        resultat &= normalises.str.contains(mot, regex=False)
    return set(noms[resultat])


def afficher():
    appliquer_theme()
    en_tete("Mon panier", "FranceAgriMer - RNM | Cotations en € TTC/kg")
    colonne_marche, colonne_date = st.columns([3, 2])
    marche = cartes_marche(colonne_marche)
    chemin, pilote = fichier_marche(marche)
    if pilote:
        st.warning("Mode pilote : échantillon de novembre 2026, pas un prix actuel.")
    elif chemin is None:
        st.info("Aucune donnée disponible pour ce marché.")
    df = lire_cotations(chemin, chemin.stat().st_mtime_ns if chemin else 0)
    jours = sorted(df["date_debut"].unique(), reverse=True)
    date_voulue = st.session_state.get("panier_date")
    jour = None
    if jours:
        date_voulue = date_voulue or jours[0]
        st.session_state["panier_date"] = date_voulue
        st.session_state["panier_calendrier"] = date.fromisoformat(date_voulue)

        def choisir_date():
            choisie = st.session_state["panier_calendrier"]
            if choisie is not None:
                st.session_state["panier_date"] = choisie.isoformat()

        st.html("""
        <style>
        .st-key-panier_carte_calendrier {
            border-radius: 16px;
            padding: .85rem 1rem;
            background: linear-gradient(140deg, #1f5a2e0d, #f6b31b0d);
        }
        .st-key-panier_carte_calendrier [data-testid="stDateInput"] input {
            font-weight: 650;
            font-variant-numeric: tabular-nums;
        }
        </style>
        """)
        calendrier = colonne_date.container(border=True, key="panier_carte_calendrier")
        calendrier.markdown("#### 📅 Période des prix")
        calendrier.date_input(
            "Date choisie", min_value=date.fromisoformat(min(jours[-1], date_voulue)),
            max_value=date.fromisoformat(max(jours[0], date_voulue)),
            format="DD/MM/YYYY", key="panier_calendrier", on_change=choisir_date,
            help="Choisissez une date dans le calendrier ou saisissez-la au format JJ/MM/AAAA.",
        )
        meme_semaine = [j for j in jours if semaine(j) == semaine(date_voulue)]
        jour = date_voulue if date_voulue in jours else next(iter(meme_semaine), None)
        if jour is None:
            calendrier.info("Aucune cotation cette semaine. Choisissez une autre date.")
        else:
            calendrier.caption(f"Relevé affiché : {date.fromisoformat(jour):%d/%m/%Y}.")

    cotations = df.loc[df["date_debut"].eq(jour)]
    labels = sorted(cotations["libelle_brut"].unique())
    recherche = st.text_input("Rechercher un produit dans les trois marchés",
                              placeholder="Ex. kiwi, poireau ou framboise")
    mots = sans_accents(recherche).split()
    if mots:
        ici, ailleurs = [], []
        for autre in SOURCES:
            autre_chemin, _ = fichier_marche(autre)
            if autre_chemin is None:
                continue
            donnees = df if autre == marche else lire_cotations(autre_chemin, autre_chemin.stat().st_mtime_ns)
            correspondances = donnees.loc[donnees["libelle_brut"].isin(rechercher(donnees, mots))]
            if correspondances.empty:
                continue
            dates = correspondances["date_debut"].unique()
            if date_voulue and any(semaine(j) == semaine(date_voulue) for j in dates):
                ici.append(autre)
            else:
                ailleurs.append(autre)
        if ici:
            st.success("Cette semaine : " + ", ".join(ici) + ". Clique sur une carte pour voir les prix.")
        if ailleurs:
            st.info("À d’autres dates : " + ", ".join(ailleurs) + ".")
        if not (ici or ailleurs):
            st.info("Produit introuvable dans les marchés consultés.")
        offres = rechercher(cotations, mots)
        labels = [ref for ref in labels if ref in offres]

    uniques = cotations.drop_duplicates("libelle_brut", keep=False).set_index("libelle_brut", drop=False)
    prix_locaux = pd.to_numeric(uniques["prix_ttc_kg"], errors="coerce").to_dict()
    signatures = {ref: signature(ligne) for ref, ligne in uniques.iterrows()}

    panier = st.session_state.setdefault("panier_articles", {})
    st.session_state["panier_choix"] = list(panier)

    def enregistrer_panier():
        st.session_state["panier_articles"] = {
            ref: panier.get(ref, (marche, signatures.get(ref)))
            for ref in st.session_state["panier_choix"]
        }

    total = st.empty()
    st.caption("Quantités en kg · chaque clic sur + ou − change le poids de 0,5 KG.")
    references = st.multiselect("Articles à ajouter", list(dict.fromkeys([*panier, *labels])),
                                key="panier_choix", on_change=enregistrer_panier)
    if not references:
        st.info("Sélectionne les références à ajouter au panier.")
        return

    par_signature = {}
    for ref, identite in signatures.items():
        if identite is not None:
            par_signature.setdefault(identite, []).append(ref)

    prix = {}
    for ref, (source, identite) in panier.items():
        candidats = par_signature.get(identite, [])
        if source == marche:
            prix[ref] = prix_locaux.get(ref)
        elif len(candidats) == 1:
            prix[ref] = prix_locaux.get(candidats[0])

    st.caption("Repères indicatifs au kilo : 🟢 moins de 5 € · 🟡 de 5 à moins de 10 € · "
               "🟠 de 10 à moins de 20 € · 🔴 20 € et plus.")
    quantites = {}
    with st.container(height=320, border=True):
        for ref in references:
            article, quantite, cout = st.columns([3, 2, 1.4], vertical_alignment="center")
            article.write(ref)
            kg = quantite.number_input(
                f"Quantité de {ref} (kg)", min_value=0.1, value=1.0, step=0.5,
                format="%.2f", key=f"panier_kg:{ref}", label_visibility="collapsed",
            )
            quantites[ref] = kg
            valeur = prix.get(ref)
            if valeur is None or not isfinite(valeur) or valeur <= 0:
                cout.write("Prix indisponible")
            else:
                cout.write(f"**{kg * valeur:.2f} €**".replace(".", ","))
                au_kilo = round(valeur, 2)
                pastille = ("🟢 Bas" if au_kilo < 5 else "🟡 Modéré" if au_kilo < 10
                            else "🟠 Élevé" if au_kilo < 20 else "🔴 Très élevé")
                cout.caption(f"{au_kilo:.2f} €/kg".replace(".", ",") + f" {pastille}")

    montant, absentes = totaliser(quantites, prix)
    if len(absentes) == len(references):
        total.warning("Total indisponible : aucun article sélectionné n’a de prix exploitable. Veuillez changer de marché.")
    else:
        libelle = "Sous-total (prix manquants)" if absentes else "Total du panier"
        total.metric(libelle, f"{montant:.2f} €".replace(".", ","))
    st.caption("Estimation pour le marché affiché. Seules les références équivalentes sont chiffrées.")


if __name__ == "__main__":
    afficher()
