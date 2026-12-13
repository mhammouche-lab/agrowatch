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
    '<g stroke-linejoin="round" stroke-linecap="round">'
    '<path fill="#f3a342" stroke="#ab5f25" d="M37 9a5 5 0 1 1-10 0 5 5 0 1 1 10 0m11 1a5 5 0 1 1-10 0 5 5 0 1 1 10 0"/>'
    '<path fill="#639857" stroke="#31643d" d="M27 12c-7-2-9-5-8-9 5 0 9 2 10 7m13 3c2-7 6-9 11-8-1 5-5 8-11 8"/>'
    '<path fill="#e1ae6b" stroke="#82512b" stroke-width="1.5" d="M19 13h36l-4 13H22z"/>'
    '<path fill="#f3cd95" stroke="#82512b" stroke-width="1.5" d="M8 24h48l-4 16H12z"/>'
    '<path fill="none" stroke="#a46d39" stroke-width="1.5" d="M12 30h41m-40 5h39m-6-17h4M16 44h32"/>'
    '</g>',
    # GMS légumes : grande carotte, brocoli et aubergine.
    '<g stroke-linecap="round" stroke-linejoin="round">'
    '<path fill="#31643d" d="M37 24h7l-2 17h-10z"/>'
    '<path fill="#569a4c" stroke="#31643d" stroke-width="1" d="M22 18a8 8 0 0 1 7-7 8 8 0 0 1 14 0 8 8 0 0 1 8 11c-2 5-7 7-12 4-5 4-11 0-12-3-4 0-6-2-5-5z"/>'
    '<path fill="#f28d2f" stroke="#bd581a" stroke-width="1" d="M12 17c7-4 15 1 13 7-2 5-14 17-21 22-1 1-3 0-2-2l7-21z"/>'
    '<path fill="none" stroke="#c9641a" stroke-width="1.5" d="m10 30 4 2m4-11 4 2"/>'
    '<path fill="#418452" d="M17 18c-2-5-8-6-11-11 7-2 11 1 13 7 0-7 4-10 9-12 0 8-3 13-9 16z"/>'
    '<path fill="#724c87" stroke="#513463" stroke-width="1" d="M52 22c5-5 12 0 11 8-1 7-7 15-15 16-6 0-9-5-7-10 2-6 7-7 11-14z"/>'
    '<path fill="#4a8a50" d="M52 23c-1-3 1-8 7-10l1 2-4 5 5 1-4 4-2-2-4 3z"/>'
    '</g>',
    # GMS fruits : pomme rouge, orange tranchée et fraise.
    '<path fill="#cb4b42" stroke="#a23331" stroke-width="1" d="M20 15c-10-6-19 0-18 10 1 9 8 18 14 16l5-2 5 2c7 1 16-16 12-23-4-7-11-6-18-3z"/>'
    '<path stroke="#6b442d" stroke-linecap="round" stroke-width="2" d="M21 16q-1-6 2-11"/>'
    '<path fill="#46854a" d="M22 14c1-8 7-11 13-11-1 7-5 11-13 11z"/>'
    '<circle cx="47" cy="27" r="15" fill="#ed9439"/><circle cx="47" cy="27" r="12" fill="#ffc76d" stroke="#fff1d2" stroke-width="1.7"/>'
    '<path fill="none" stroke="#fff1d2" stroke-width="1.6" d="M35 27h24M47 15v24m-8.5-3.5 17-17m-17 0 17 17"/>'
    '<path fill="#dc515b" stroke="#ac3542" stroke-width="1" d="M25 29c4-5 9-2 11 0 5-1 10 2 9 7-1 6-7 12-11 11-6-2-12-12-9-18z"/>'
    '<path fill="#4b8c48" d="M30 30l-3-7 6 3 3-5 2 6 6-1-6 5-4-1-4 3z"/>'
    '<path stroke="#ffe0a8" stroke-linecap="round" d="m30 35 1 1m5-2 1 1m-3 5 1 1m4-3 1 1"/>',

)


def cartes_marche(colonne):
    """Sélecteur natif : clic sur la carte ou navigation au clavier."""
    images = []
    for indice, dessin in enumerate(ILLUSTRATIONS, start=1):
        svg = quote(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 48">{dessin}</svg>', safe="")
        images.append(
            f'.st-key-panier_marche [role="radiogroup"] > :nth-child({indice}) > label::before'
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
    .st-key-panier_marche [role="radiogroup"] label::before {height:3.85rem;}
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
    mots = [m[:-1] if m.endswith("eaux") else m for m in mots]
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
        for i, (ref, (prix, ligne)) in enumerate(correspondances):
            libelle, ajout = st.columns([4, 1], vertical_alignment="center")
            libelle.write(descriptif(ligne))
            libelle.caption(f"{ref} · {euros(prix)}/kg")
            ajout.button(
                "Ajouté" if ref in panier else "Ajouter", type="tertiary",
                key=f"panier_ajout:{autre}:{i}:{ref}",
                disabled=ref in panier, on_click=panier.__setitem__, args=(ref, (autre, signature(ligne))),
                help=f"Ajouter {ref} depuis {autre}",
            )
    if archives:
        st.info("Repéré à d’autres dates : " + ", ".join(archives) + ". Change la période pour voir les cotations.")
    if not visibles and not archives:
        st.info("Produit introuvable dans les marchés consultés.")


def cotations_periode(historiques, bornes, *, mots=(), panier=None):
    deb, fin = (j.isoformat() for j in bornes)
    resultats = []
    for marche, df in historiques.items():
        extrait = df.loc[df["date_debut"].between(deb, fin)]
        refs = set(panier) if panier is not None else rechercher(extrait, mots)
        extrait = extrait.loc[extrait["libelle_brut"].isin(refs)].drop_duplicates(
            ["date_debut", "libelle_brut"], keep=False,
        )
        for ligne in extrait.to_dict("records"):
            prix = pd.to_numeric(ligne["prix_ttc_kg"], errors="coerce")
            if not prix_positive(prix):
                continue
            ref = ligne["libelle_brut"]
            identite = signature(ligne)
            if panier is not None:
                source, attendue = panier[ref]
                if not (identite == attendue and (marche == source or attendue is not None)):
                    continue
            resultats.append((ligne["date_debut"], marche, ref, float(prix), identite))
    return sorted(resultats, key=lambda ligne: ligne[:3], reverse=True)


def tableau_periode(cotations, quantites=None):
    lignes = []
    for jour, marche, ref, prix, _ in cotations:
        ligne = {"Date du relevé": date.fromisoformat(jour), "Marché": marche,
                 "Référence RNM": ref, "Prix TTC / kg": prix}
        if quantites is not None:
            ligne["Coût de l’article"] = montant_ligne(quantites[ref], prix)
        lignes.append(ligne)
    st.dataframe(pd.DataFrame(lignes), hide_index=True, width="stretch", height=245,
                 column_config={"Date du relevé": st.column_config.DateColumn(format="DD/MM/YYYY"),
                                "Prix TTC / kg": st.column_config.NumberColumn(format="%.2f €"),
                                "Coût de l’article": st.column_config.NumberColumn(format="%.2f €")})


def recherche_periode(mot, historiques, bornes, panier):
    mots = [m[:-1] if m.endswith("eaux") else m for m in sans_accents(mot).split()]
    cotations = cotations_periode(historiques, bornes, mots=mots) if mots else []
    if not cotations:
        st.info("Aucune cotation exploitable pour cette recherche sur la période choisie.")
        return
    nombre = f"{len(cotations):,}".replace(",", " ")
    st.caption(f"{nombre} cotation(s) sur la période, tous marchés confondus.")
    tableau_periode(cotations)
    choix = {}
    for _, marche, ref, _, identite in cotations:
        choix.setdefault((marche, ref), identite)
    disponibles = sorted(cle for cle in choix if cle[1] not in panier)
    if disponibles:
        selection = st.selectbox("Référence à ajouter", disponibles, index=None,
                                 format_func=lambda cle: f"{cle[1]} · {cle[0]}")
        if selection:
            marche, ref = selection
            st.button("Ajouter", type="tertiary", key="panier_ajout_periode",
                      on_click=panier.__setitem__, args=(ref, (marche, choix[selection])))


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
    marche = cartes_marche(colonne_marche)
    if marche in pilotes:
        st.warning("Mode pilote : échantillon de novembre 2026, pas un prix actuel.")
    if not dates[marche]:
        st.info("Données indisponibles pour ce marché.")

    cible = st.session_state.get("panier_date") or derniers[marche] or next((j for j in derniers.values() if j), None)
    bornes = ()
    mode = "Date"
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
        mode = calendrier.radio("Choix de la période", ("Date", "Période"),
                                horizontal=True, label_visibility="collapsed",
                                key="panier_mode_periode")
        if mode == "Période":
            ensemble = [j for relevés in dates.values() for j in relevés]
            bornes = calendrier.date_input(
                "Dates de début et de fin", value=(),
                min_value=date.fromisoformat(min(ensemble)), max_value=date.fromisoformat(max(ensemble)),
                format="DD/MM/YYYY", key="panier_intervalle",
                help="Cliquez sur le premier jour puis sur le dernier.",
            )
            if len(bornes) == 2:
                deb, fin = (j.isoformat() for j in bornes)
                dates = {m: [j for j in ds if deb <= j <= fin] for m, ds in dates.items()}
                cible = next(iter(dates[marche]), fin)
                n = sum(len(ds) for ds in dates.values())
                calendrier.caption(f"{n} relevé(s) de marché du {bornes[0]:%d/%m/%Y} au {bornes[1]:%d/%m/%Y}.")
            else:
                calendrier.caption("Choisis un début et une fin pour afficher les cotations.")
        else:
            calendrier.date_input(
                "Date choisie", min_value=date.fromisoformat(min(cible, periode[-1] if periode else cible)),
                max_value=date.fromisoformat(max(cible, periode[0] if periode else cible)),
                format="DD/MM/YYYY", key="panier_calendrier", on_change=choisir_date,
                help="Choisissez une date dans le calendrier ou saisissez-la au format JJ/MM/AAAA.",
            )

    jours = {m: jour_cote(dates[m], cible) for m in SOURCES}
    jour = jours[marche]
    if cible and mode == "Date":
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
    produits = sorted({str(nom) for df in historiques.values()
                       for nom in df["produit"].dropna().unique() if str(nom).strip()}, key=sans_accents)
    mot = st.selectbox("Rechercher un produit dans les trois marchés", produits, index=None,
                       placeholder="Ex. kiwi, poireau ou framboise", accept_new_options=True,
                       format_func=lambda nom: f"{nom} · {nom}x" if nom.endswith("eau") else nom,
                       key="panier_recherche_suggestions")
    st.html("""
    <style>
    .st-key-panier_resultats,
    .st-key-panier_resultats [data-testid="stVerticalBlock"] {gap:.26rem;}
    .st-key-panier_resultats [data-testid="stHorizontalBlock"] {padding:.1rem 0;}
    .st-key-panier_resultats [data-testid="stBaseButton-tertiary"],
    .st-key-panier_lignes [data-testid="stBaseButton-tertiary"] {
        color:#526655; min-height:1.55rem; padding:.06rem .32rem; font-size:.82rem;
    }
    .st-key-panier_resultats [data-testid="stBaseButton-tertiary"]:hover,
    .st-key-panier_lignes [data-testid="stBaseButton-tertiary"]:hover {
        color:#1f5a2e; background:#3e9b3a12; text-decoration:underline;
    }
    </style>
    """)
    if mode == "Période" and len(bornes) != 2:
        return
    if mot and bornes:
        recherche_periode(mot, historiques, bornes, panier)
    elif mot:
        with st.container(height=245, border=True, key="panier_resultats"):
            presenter_recherche(mot, catalogue, historiques, marche, jours)
    else:
        presenter_recherche(mot, catalogue, historiques, marche, jours)
    if not panier:
        st.info("Ajoute un article depuis la recherche pour commencer le panier.")
        return
    if bornes:
        st.caption(
            f"Le total du panier utilise le dernier relevé de {marche} dans la période : {date.fromisoformat(jour):%d/%m/%Y}."
            if jour else f"Aucun relevé de {marche} sur cette période. Aucun total n’est calculé pour ce marché."
        )
    st.caption("Chaque clic sur + ou − change le poids de 0,5 KG. Repères au kilo : 🟢 < 5 € · "
               "🟡 5 à < 10 € · 🟠 10 à < 20 € · 🔴 20 € et plus.")
    quantites, prix = {}, {}
    quantites_mem = st.session_state.setdefault("panier_quantites", {})

    def retenir_quantite(ref, cle):
        quantites_mem[ref] = st.session_state[cle]

    def retirer_article(ref):
        panier.pop(ref, None)
        quantites_mem.pop(ref, None)
        st.session_state.pop(f"panier_kg:{ref}", None)
    with st.container(height=320, border=True, key="panier_lignes"):
        for ref, choix in panier.items():
            article, quantite, cout = st.columns([3, 2, 1.8], vertical_alignment="center")
            offre = offre_panier(catalogue, marche, ref, choix)
            ligne = offre[1] if offre else None
            article.write(descriptif(ligne) if ligne else ref)
            if ligne:
                article.caption(ref)
            article.button("Retirer", type="tertiary", key=f"panier_retire:{ref}",
                           on_click=retirer_article, args=(ref,), help=f"Retirer {ref}")
            cle = f"panier_kg:{ref}"
            st.session_state.setdefault(cle, quantites_mem.get(ref, 1.0))
            kg = quantite.number_input(f"Quantité de {ref} (kg)", min_value=0.1, step=0.5,
                                       format="%.2f", key=cle, label_visibility="collapsed",
                                       on_change=retenir_quantite, args=(ref, cle))
            quantites[ref] = quantites_mem[ref] = kg
            if not offre:
                cout.write("Prix indisponible")
                autres = [m for m in SOURCES if m != marche and offre_panier(catalogue, m, ref, choix)]
                if autres:
                    cout.caption("Prix disponible : " + ", ".join(autres) + ".")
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
    if bornes:
        with st.expander("Toutes les cotations de mes articles sur la période", expanded=True):
            cotations = cotations_periode(historiques, bornes, panier=panier)
            if cotations:
                tableau_periode(cotations, quantites)
            else:
                st.info("Aucune cotation exploitable pour ces articles sur la période.")
    comparer_panier(panier, quantites, catalogue, jours)


if __name__ == "__main__":
    afficher()
