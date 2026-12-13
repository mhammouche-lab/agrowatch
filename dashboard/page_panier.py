"""Page Mon panier. Depuis la racine : python -m streamlit run dashboard/page_panier.py."""

from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from math import isfinite
from pathlib import Path
from statistics import median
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
            sous_total += montant_ligne(kg, valeur)
    return round(sous_total, 2), absentes


CHAMPS_REFERENCE = ("libelle_brut", "produit", "origine", "conditionnement", "bio", "variete")


def signature(ligne):
    """Une correspondance exige le même libellé et des caractéristiques connues."""
    if ligne["origine"] not in ("France", "Import") or ligne["bio"] not in (True, False):
        return None
    if any(pd.isna(ligne[c]) or not str(ligne[c]).strip() for c in CHAMPS_REFERENCE if c != "variete"):
        return None
    return tuple(" ".join(str(ligne[c] if pd.notna(ligne[c]) else "").casefold().split()) for c in CHAMPS_REFERENCE)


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


def cartes_marche(colonne, derniers):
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
    return colonne.radio("Marché", list(SOURCES), horizontal=True, key="panier_marche",
                         format_func=lambda m: marche_en_bref(m, derniers))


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


def jour_cote(jours, cible):
    if cible in jours:
        return cible
    return next((j for j in jours if semaine(j) == semaine(cible)), None) if cible else None


def marche_en_bref(marche, derniers):
    jour = derniers[marche]
    if not jour:
        return f"{marche} — Données indisponibles"
    return f"{marche} — {date.fromisoformat(jour):%d/%m/%Y}"


def prix_positive(valeur):
    return valeur is not None and isfinite(valeur) and valeur > 0


def montant_ligne(kg, prix):
    montant = Decimal(str(kg)) * Decimal(str(prix))
    return float(montant.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))


def euros(valeur):
    return f"{valeur:.2f} €".replace(".", ",")


def descriptif(ligne):
    noms = []
    for c in ("produit", "variete", "provenance"):
        valeur = ligne.get(c)
        if pd.notna(valeur) and valeur and str(valeur).casefold() not in {x.casefold() for x in noms}:
            noms.append(str(valeur).strip())
    return " ".join(noms).capitalize() or str(ligne["libelle_brut"])


def index_cotation(df, jour):
    df = df.loc[df["date_debut"].eq(jour)].drop_duplicates("libelle_brut", keep=False)
    par_ref = {}
    par_identite = {}
    for ligne in df.to_dict("records"):
        valeur = pd.to_numeric(ligne["prix_ttc_kg"], errors="coerce")
        if not prix_positive(valeur):
            continue
        ref = ligne["libelle_brut"]
        par_ref[ref] = (float(valeur), ligne)
        identite = signature(ligne)
        if identite is not None:
            par_identite.setdefault(identite, []).append(ref)
    return par_ref, {i: refs[0] for i, refs in par_identite.items() if len(refs) == 1}


def offre_panier(catalogue, marche, reference, choix):
    par_ref, par_identite = catalogue[marche]
    source, identite = choix
    if marche == source and reference in par_ref:
        direct = par_ref[reference]
        return direct if identite is None or signature(direct[1]) == identite else None
    candidat = par_identite.get(identite)
    return par_ref.get(candidat)


def repere_saisonnier(df, jour, ligne):
    """Mediane d'une cotation par semaine ISO, en excluant l'annee selectionnee."""
    identite = signature(ligne)
    # Un libellé complet et identique suffit au sein du même marché si ses champs
    # non renseignés restent identiques. Les unités non-kg ont déjà été retirées.
    ref = ligne["libelle_brut"]
    annee, num = semaine(jour)
    series = {}
    historique = df[df["libelle_brut"].eq(ref)].drop_duplicates("date_debut", keep=False)
    for entree in historique.to_dict("records"):
        cle = semaine(entree["date_debut"])
        nombre_semaines = date(cle[0], 12, 28).isocalendar().week
        ecart = abs(cle[1] - min(num, nombre_semaines))
        valeur = pd.to_numeric(entree["prix_ttc_kg"], errors="coerce")
        memes_champs = all(
            (pd.isna(entree[c]) and pd.isna(ligne[c])) or str(entree[c]) == str(ligne[c])
            for c in CHAMPS_REFERENCE
        )
        if cle[0] < annee and min(ecart, nombre_semaines - ecart) <= 2 and prix_positive(valeur) and (
            signature(entree) == identite if identite is not None else memes_champs
        ):
            series.setdefault(cle, []).append(float(valeur))
    annees = len({a for a, _ in series})
    if len(series) < 8 or annees < 3:
        return None
    return median(median(v) for v in series.values()), len(series), annees


def presenter_recherche(mot, catalogue, historiques, marche, jours):
    if not mot:
        st.caption("Saisis un nom pour afficher les articles à ajouter.")
        return
    mots = sans_accents(mot).split()
    if not mots:
        st.info("Saisis des lettres ou des chiffres pour rechercher un produit.")
        return
    panier = st.session_state["panier_articles"]
    visibles = False
    archives = []
    for autre in (marche, *(m for m in SOURCES if m != marche)):
        par_ref, _ = catalogue[autre]
        correspondances = sorted(
            ((ref, item) for ref, item in par_ref.items() if all(m in sans_accents(ref) for m in mots)),
            key=lambda paire: (descriptif(paire[1][1]), paire[0]),
        )
        if not correspondances:
            if rechercher(historiques[autre], mots):
                archives.append(autre)
            continue
        visibles = True
        st.markdown(f"**{autre} · {date.fromisoformat(jours[autre]):%d/%m/%Y}**")
        for i, (ref, (prix, ligne)) in enumerate(correspondances[:8]):
            libelle, ajout = st.columns([4, 1], vertical_alignment="center")
            libelle.write(descriptif(ligne))
            libelle.caption(f"{ref} · {euros(prix)}/kg")
            ajout.button(
                "Ajouté" if ref in panier else "Ajouter", key=f"panier_ajout:{autre}:{i}:{ref}",
                disabled=ref in panier, on_click=panier.__setitem__, args=(ref, (autre, signature(ligne))),
                help=f"Ajouter {ref} depuis {autre}",
            )
        if len(correspondances) > 8:
            st.caption("Affichage des 8 premiers résultats. Précise la recherche pour en voir d’autres.")
    if archives:
        st.info("Repéré à d’autres dates : " + ", ".join(archives) + ". Change la période pour voir les cotations.")
    if not visibles and not archives:
        st.info("Produit introuvable dans les marchés consultés.")


def comparer_panier(panier, quantites, catalogue, jours):
    if not panier:
        return
    with st.expander("Comparer mon panier côte à côte", expanded=True):
        st.caption("Même semaine et mêmes quantités. Rungis indique un prix de gros, pas une offre en magasin. "
                   "Les formats, origines, variétés et modes de production doivent correspondre.")
        valeurs = {
            marche: {ref: offre_panier(catalogue, marche, ref, choix) for ref, choix in panier.items()}
            for marche in SOURCES
        }
        lignes = []
        for ref, kg in quantites.items():
            ligne = {"Référence RNM": ref, "KG": kg}
            for marche, offres in valeurs.items():
                offre = offres[ref]
                entete = marche_en_bref(marche, jours)
                ligne[entete] = euros(montant_ligne(kg, offre[0])) if offre else "—"
            lignes.append(ligne)
        st.dataframe(lignes, hide_index=True, width="stretch")
        for marche in SOURCES:
            if marche == "Rungis":
                continue
            commun = [ref for ref in quantites if valeurs["Rungis"][ref] and valeurs[marche][ref]]
            if not commun:
                st.caption(f"Rungis ↔ {marche} : 0/{len(quantites)} article comparable, aucun écart calculé.")
                continue
            gros = sum(montant_ligne(quantites[r], valeurs["Rungis"][r][0]) for r in commun)
            rayon = sum(montant_ligne(quantites[r], valeurs[marche][r][0]) for r in commun)
            nature = "Total" if len(commun) == len(quantites) else "Sous-total comparé"
            ecart = ("+" if rayon >= gros else "−") + euros(abs(rayon - gros))
            st.write(f"**Rungis ↔ {marche} : {len(commun)}/{len(quantites)} comparable(s)** · "
                     f"{nature} : {euros(gros)} en gros / {euros(rayon)} en rayon · Écart rayon − gros : {ecart}")


def afficher():
    appliquer_theme()
    en_tete("Mon panier", "FranceAgriMer - RNM | Cotations en € TTC/kg")
    historiques, pilotes = {}, set()
    for marche in SOURCES:
        chemin, pilote = fichier_marche(marche)
        historiques[marche] = lire_cotations(chemin, chemin.stat().st_mtime_ns if chemin else 0)
        if pilote:
            pilotes.add(marche)
    dates = {m: sorted(df["date_debut"].unique(), reverse=True) for m, df in historiques.items()}
    derniers = {m: jours[0] if jours else None for m, jours in dates.items()}
    colonne_marche, colonne_date = st.columns([3, 2])
    marche = cartes_marche(colonne_marche, derniers)
    if marche in pilotes:
        st.warning("Mode pilote : échantillon de novembre 2026, pas un prix actuel.")
    if not dates[marche]:
        st.info("Données indisponibles pour ce marché.")

    cible = st.session_state.get("panier_date") or derniers[marche] or next((j for j in derniers.values() if j), None)
    jours = {m: jour_cote(dates[m], cible) for m in SOURCES}
    jour = jours[marche]
    if cible:
        st.session_state["panier_date"] = cible
        st.session_state["panier_calendrier"] = date.fromisoformat(cible)

        def choisir_date():
            choisie = st.session_state["panier_calendrier"]
            if choisie is not None:
                st.session_state["panier_date"] = choisie.isoformat()

        st.html("""
        <style>
        .st-key-panier_carte_calendrier {
            border-radius: 16px; padding: .85rem 1rem;
            background: linear-gradient(140deg, #1f5a2e0d, #f6b31b0d);
        }
        .st-key-panier_carte_calendrier [data-testid="stDateInput"] input {
            font-weight: 650; font-variant-numeric: tabular-nums;
        }
        </style>
        """)
        calendrier = colonne_date.container(border=True, key="panier_carte_calendrier")
        calendrier.markdown("#### 📅 Période des prix")
        periode = dates[marche]
        calendrier.date_input(
            "Date choisie", min_value=date.fromisoformat(min(cible, periode[-1] if periode else cible)),
            max_value=date.fromisoformat(max(cible, periode[0] if periode else cible)),
            format="DD/MM/YYYY", key="panier_calendrier", on_change=choisir_date,
            help="Choisissez une date dans le calendrier ou saisissez-la au format JJ/MM/AAAA.",
        )
        if jour is None:
            calendrier.info("Aucune cotation cette semaine.")
        else:
            calendrier.caption(f"Relevé affiché : {date.fromisoformat(jour):%d/%m/%Y}.")
        date_base = jour or cible
        avant = next((j for j in periode if j < date_base), None)
        apres = next((j for j in reversed(periode) if j > date_base), None)
        for col, etiquette, suivant in zip(calendrier.columns(2), ("Relevé précédent", "Relevé suivant"), (avant, apres)):
            col.button(etiquette, disabled=suivant is None, on_click=st.session_state.__setitem__,
                       args=("panier_date", suivant), width="stretch")

    catalogue = {m: index_cotation(historiques[m], jours[m]) for m in SOURCES}
    panier = st.session_state.setdefault("panier_articles", {})
    total = st.empty()
    mot = st.text_input("Rechercher un produit dans les trois marchés", placeholder="Ex. kiwi, poireau ou framboise")
    presenter_recherche(mot, catalogue, historiques, marche, jours)
    if not panier:
        st.info("Ajoute un article depuis la recherche pour commencer le panier.")
        return
    st.caption("Chaque clic sur + ou − change le poids de 0,5 KG. Repères au kilo : 🟢 < 5 € · "
               "🟡 5 à < 10 € · 🟠 10 à < 20 € · 🔴 20 € et plus.")
    quantites, prix = {}, {}
    with st.container(height=320, border=True):
        for ref, choix in panier.items():
            article, quantite, cout = st.columns([3, 2, 1.8], vertical_alignment="center")
            offre = offre_panier(catalogue, marche, ref, choix)
            ligne = offre[1] if offre else None
            article.write(descriptif(ligne) if ligne else ref)
            if ligne:
                article.caption(ref)
            article.button("Retirer", key=f"panier_retire:{ref}", on_click=panier.pop, args=(ref,), help=f"Retirer {ref}")
            kg = quantite.number_input(f"Quantité de {ref} (kg)", min_value=0.1, value=1.0, step=0.5,
                                       format="%.2f", key=f"panier_kg:{ref}", label_visibility="collapsed")
            quantites[ref] = kg
            if not offre:
                cout.write("Prix indisponible")
                continue
            valeur = prix[ref] = offre[0]
            au_kilo = round(valeur, 2)
            pastille = ("🟢 Bas" if au_kilo < 5 else "🟡 Modéré" if au_kilo < 10
                        else "🟠 Élevé" if au_kilo < 20 else "🔴 Très élevé")
            cout.write(f"**{euros(montant_ligne(kg, valeur))}**")
            cout.caption(f"{euros(au_kilo)}/kg · {pastille}")
            repere = repere_saisonnier(historiques[marche], jour, ligne) if marche not in pilotes else None
            if repere:
                habituel, n, annees = repere
                ecart = (valeur / habituel - 1) * 100
                cout.caption(f"Habituel en saison : {euros(habituel)}/kg · écart {ecart:+.0f} % · {n} semaines / {annees} ans")
            else:
                cout.caption("Pas assez d’historique pour un repère de saison.")

    montant, absentes = totaliser(quantites, prix)
    if len(absentes) == len(quantites):
        total.warning("Total indisponible : aucun article sélectionné n’a de prix exploitable. Veuillez changer de marché ou de période.")
    else:
        libelle = f"Sous-total : {len(quantites) - len(absentes)}/{len(quantites)} article(s)" if absentes else "Total du panier"
        total.metric(libelle, euros(montant))
    with st.expander("Comment est calculé le prix habituel ?"):
        st.caption("Médiane des prix hebdomadaires de la même référence sur ce marché, à ± 2 semaines "
                   "de la période choisie, sur les années précédentes. Minimum : 8 semaines distinctes "
                   "sur au moins 3 ans. Les prix ambigus ou manquants ne sont pas estimés.")
    comparer_panier(panier, quantites, catalogue, jours)


if __name__ == "__main__":
    afficher()
