"""Comparaison de cotations RNM détaillées, distincte des favoris du groupe."""

from hashlib import sha256
from html import escape
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from math import isfinite
from pathlib import Path
import sqlite3
from contextlib import closing
from statistics import median
from time import monotonic
from unicodedata import normalize
from urllib.parse import quote

import pandas as pd
import streamlit as st
from dashboard.donnees import lien
from dashboard.habillage import hero
from common.base import CHEMIN_BASE


MARCHES_SPECIALISES = {123: "Rungis", 2502: "GMS légumes", 2503: "GMS fruits"}
SOURCES = tuple(MARCHES_SPECIALISES.values())


DELAI_ANNULATION = 30


def articles():
    """Le panier reste disponible pendant la session Streamlit."""
    return st.session_state.setdefault("comparateur_reference_articles", {})


def id_article(marche, reference, jour):
    cle = (marche, reference, str(jour))
    return sha256(repr(cle).encode()).hexdigest()[:24]


def ajouter_article(marche, reference, jour, *, signature=None, prix=None):
    jour = date.fromisoformat(str(jour)).isoformat()
    identifiant = id_article(marche, reference, jour)
    panier = articles()
    if identifiant in panier:
        return
    if len(panier) >= 100:
        st.toast("Le panier est limité à 100 articles.")
        return
    panier[identifiant] = {"marche": marche, "reference": reference, "date": jour,
                           "signature": signature, "kg": 1.0, "prix": prix}
    st.toast("Ajouté au panier")


def retirer_article(identifiant):
    article = articles().pop(identifiant)
    st.session_state["comparateur_reference_annulation"] = (monotonic() + DELAI_ANNULATION, identifiant, article)
    st.toast("Article retiré")


def retrait_recent():
    retrait = st.session_state.get("comparateur_reference_annulation")
    return retrait if retrait and monotonic() < retrait[0] else None


def annuler_retrait():
    retrait = retrait_recent()
    st.session_state.pop("comparateur_reference_annulation", None)
    if retrait:
        _, identifiant, article = retrait
        articles().setdefault(identifiant, article)


def totaliser(selection, prix):
    """Renvoie le sous-total et les références sans prix; jamais 0 pour un prix absent."""
    sous_total, absentes = Decimal("0"), []
    for reference, kg in selection.items():
        kg = float(kg)
        if not isfinite(kg) or kg <= 0:
            raise ValueError("La quantité doit être strictement positive et finie.")
        valeur = prix.get(reference)
        if valeur is None or not isfinite(valeur) or valeur <= 0:
            absentes.append(reference)
        else:
            sous_total += Decimal(str(montant_ligne(kg, valeur)))
    return float(sous_total), absentes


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


NOMS_GROS = {
    108: "Lille-Euralimentaire", 110: "Nantes", 27: "Strasbourg",
    30: "Avignon-Cavaillon", 31: "Nice", 52: "Marseille", 66: "Toulouse",
    71: "Bordeaux-Brienne", 95: "Lyon-Corbas légumes", 97: "Lyon-Corbas fruits",
    201: "Rungis bio", 513: "Nantes bio", 26: "Strasbourg bio", 3002: "France bio",
}
TEINTES = (
    ("#108470", "#b9e6d3"), ("#35699c", "#d0e6f4"), ("#a64f60", "#f7d8df"),
    ("#af623c", "#fae2c7"), ("#907030", "#f9edc7"), ("#67539b", "#e7ddf6"),
)


def image_marche(nom):
    if nom in SOURCES:
        return ILLUSTRATIONS[list(SOURCES).index(nom)]
    code = int(nom.rsplit("(", 1)[1][:-1])
    i = list(NOMS_GROS).index(code) if code in NOMS_GROS else 0
    fort, doux = TEINTES[i % len(TEINTES)]
    bio = " bio" in nom.casefold()
    toit = ("M9 22l13-10h20l13 10z", "M9 22q23-25 46 0z", "M9 22v-9l13 5 10-7 12 7 11-5v9z")[i // len(TEINTES) % 3]
    facade = (f'<rect x="3" y="4" width="58" height="41" rx="14" fill="{doux}"/>'
              f'<path d="{toit}" fill="{fort}"/>'
              f'<path d="M12 23h40v15H12z" fill="#fffdf5" stroke="{fort}"/>'
              f'<path d="M25 25h14v13H25zM15 26h7v7h-7zM42 26h7v7h-7z" fill="{fort}"/>')
    feuille = '<path d="M49 42q-3-13 12-14 1 11-12 14z" fill="#397748"/><path d="M46 43l9-10" stroke="#fffdf5"/>'
    if code in (95, 97):
        accent = (ILLUSTRATIONS[1 if code == 95 else 2])
        return facade + f'<g transform="translate(40 20) scale(.34)">{accent}</g>'
    return facade + (feuille if bio else '<path d="M8 41h48" stroke="#5d5036" stroke-width="2" stroke-linecap="round"/>')


def nom_carte(nom):
    if nom in SOURCES:
        return nom
    code = int(nom.rsplit("(", 1)[1][:-1])
    return NOMS_GROS.get(code, nom)


def cartes_marche(colonne, historiques):
    """Cartes illustrées dans un cadre défilant indépendant."""
    production = colonne.radio("Type de production", ["Tous", "Conventionnel", "Bio"],
                               horizontal=True, key="comparateur_reference_production")
    visibles = [nom for nom, df in historiques.items()
                if production == "Tous" or df["bio"].eq(production == "Bio").any()]
    if not visibles:
        colonne.info("Aucun marché disponible pour ce type de production.")
        visibles = list(historiques)
    actif = st.session_state.get("comparateur_reference_marche_actif", "Rungis")
    if actif not in visibles:
        actif = visibles[0]
    st.session_state["comparateur_reference_marche_actif"] = actif
    st.session_state["comparateur_reference_marche"] = actif

    def retenir_marche():
        st.session_state["comparateur_reference_marche_actif"] = st.session_state["comparateur_reference_marche"]

    images = []
    for indice, nom in enumerate(visibles, start=1):
        dessin = image_marche(nom)
        svg = quote(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 48">{dessin}</svg>', safe="")
        images.append(
            f'.st-key-comparateur_reference_marche [role="radiogroup"] > :nth-child({indice}) > label::before'
            f'{{background-image:url("data:image/svg+xml,{svg}");}}'
        )
    st.html("""
    <style>
    .st-key-comparateur_reference_cartes_scroll {
        overscroll-behavior-y:contain; scrollbar-gutter:stable; container-type:inline-size;
    }
    .st-key-comparateur_reference_marche [role="radiogroup"] {
        display:grid !important; grid-template-columns:repeat(3,minmax(0,1fr)); width:100%;
        gap:.5rem;
    }
    .st-key-comparateur_reference_marche [role="radiogroup"] label {
        display:grid; grid-template-columns:auto minmax(0,1fr); align-items:center; min-width:0; gap:.3rem;
        margin:0; padding:.4rem; min-height:44px; border:1px solid #1f5a2e45; border-radius:14px;
        background:#1f5a2e09; cursor:pointer; box-sizing:border-box;
    }
    .st-key-comparateur_reference_marche [role="radiogroup"] label::before {
        content:""; grid-column:1/-1; display:block; height:3.85rem;
        background-size:contain; background-position:center; background-repeat:no-repeat;
    }
    .st-key-comparateur_reference_marche [role="radiogroup"] label:hover,
    .st-key-comparateur_reference_marche [role="radiogroup"] label:focus-within {outline:2px solid #3e783e;}
    .st-key-comparateur_reference_marche [role="radiogroup"] label:has(input:checked) {
        background:#3e9b3a26; border-color:#1f5a2e; box-shadow:inset 0 0 0 1px #1f5a2e;
    }
    .st-key-comparateur_reference_marche label p {white-space:normal; overflow-wrap:anywhere; hyphens:none;}
    @container (max-width: 480px) {
        .st-key-comparateur_reference_marche [role="radiogroup"] {grid-template-columns:repeat(2,minmax(0,1fr));}
    }
    @container (max-width: 250px) {
        .st-key-comparateur_reference_marche [role="radiogroup"] {grid-template-columns:minmax(0,1fr);}
    }
    """ + "".join(images) + "</style>")
    nom = escape(nom_carte(actif))
    svg = image_marche(actif)
    colonne.html(f"""<div class="aw-marche-actif"><svg aria-hidden="true" viewBox="0 0 64 48">{svg}</svg>
      <span><small>Marché actif</small><br><strong>{nom}</strong></span></div>
      <style>.aw-marche-actif{{display:flex;align-items:center;gap:.8rem;padding:.45rem .7rem;
      border:1px solid #19703f;border-radius:12px;background:#eff6e8;color:#184629;overflow-wrap:normal;}}
      .aw-marche-actif svg{{width:57px;height:44px;flex-shrink:0;}}</style>""")
    colonne.caption("Marchés · Faites défiler les cartes")
    cadre = colonne.container(height=264, border=True, key="comparateur_reference_cartes_scroll")
    marche = cadre.radio("Marché", visibles, horizontal=True, key="comparateur_reference_marche",
                         label_visibility="collapsed", format_func=nom_carte, on_change=retenir_marche)
    return marche, production


@st.cache_resource(show_spinner="Lecture des cotations détaillées…", max_entries=2)
def cotations_detaillees(chemin, modification):
    codes = tuple(sorted({*NOMS_GROS, *MARCHES_SPECIALISES}))
    colonnes = ("date_debut", "code_marche", "marche", "unite", "prix_ttc_kg", "provenance", *CHAMPS_REFERENCE)
    sql = (f"SELECT {', '.join(colonnes)} FROM prix WHERE unite = ? AND "
           f"code_marche IN ({','.join('?' for _ in codes)}) AND libelle_brut IS NOT NULL")
    with closing(sqlite3.connect(Path(chemin).resolve().as_uri() + "?mode=ro", uri=True)) as con:
        df = pd.read_sql_query(sql, con, params=("kg", *codes))
    df["bio"] = df["bio"].map({0: False, 1: True})
    groupes = {}
    for code, serie in df.groupby("code_marche", sort=True):
        noms = serie["marche"].dropna().mode()
        nom = MARCHES_SPECIALISES.get(code, f"{noms.iat[0] if not noms.empty else 'Marché'} ({code})")
        groupes[nom] = serie.reset_index(drop=True)
    return groupes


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


def presenter_recherche(mot, catalogue, jours):
    if not mot:
        st.caption("Saisissez un aliment pour afficher les articles à ajouter.")
        return
    mots = [m[:-1] if m.endswith("eaux") else m for m in sans_accents(mot).split()]
    visibles = False
    for autre in catalogue:
        par_ref, _ = catalogue[autre]
        correspondances = sorted(
            ((ref, item) for ref, item in par_ref.items() if mots and all(m in sans_accents(ref) for m in mots)),
            key=lambda paire: (descriptif(paire[1][1]), paire[0]),
        )
        if not correspondances:
            continue
        visibles = True
        jour = jours[autre]
        st.markdown(f"**{nom_carte(autre)} · {date.fromisoformat(jour):%d/%m/%Y}**")
        for ref, (prix, ligne) in correspondances[:12]:
            libelle, ajout = st.columns([3, 2], vertical_alignment="center")
            libelle.write(descriptif(ligne))
            libelle.caption(f"{ref} · {euros(prix)}/kg")
            id = id_article(autre, ref, jour)
            ajout.button("Ajouté" if id in articles() else "Ajouter", key=f"comparateur_reference_ajout:{id}",
                         disabled=id in articles(), on_click=ajouter_article,
                         args=(autre, ref, jour), kwargs={"signature": signature(ligne), "prix": prix},
                         help=f"Ajouter {ref} depuis {nom_carte(autre)}", width="stretch")
        if len(correspondances) > 12:
            st.caption("12 résultats affichés. Précisez votre recherche pour affiner.")
    if not visibles:
        st.info(f"Aucun résultat pour « {mot} » avec ces filtres. Vérifiez l’orthographe ou essayez « pomme », « poireau » ou « kiwi ».")


def saisir_quantite(id):
    cle = f"comparateur_reference_saisie:{id}"
    try:
        valeur = float(st.session_state[cle].strip().replace(",", "."))
    except ValueError:
        valeur = float("nan")
    if not isfinite(valeur) or not 0.1 <= valeur <= 50:
        st.session_state[f"comparateur_reference_erreur:{id}"] = "Entrez une quantité comprise entre 0,1 et 50 kg."
        st.session_state[cle] = f'{articles()[id]["kg"]:g}'.replace(".", ",")
        return
    articles()[id]["kg"] = valeur
    st.session_state.pop(f"comparateur_reference_erreur:{id}", None)


def ajuster_quantite(id, pas):
    article = articles()[id]
    article["kg"] = max(0.1, min(50.0, round(article["kg"] + pas, 4)))
    st.session_state[f"comparateur_reference_saisie:{id}"] = f'{article["kg"]:g}'.replace(".", ",")
    st.session_state.pop(f"comparateur_reference_erreur:{id}", None)


def afficher_quantite(id, kg):
    with st.container(key=f"aw_pas_{id}"):
        moins, plus = st.columns(2)
        moins.button("Diminuer de 0,5 kg", key=f"comparateur_reference_moins:{id}", disabled=kg <= 0.1,
                     on_click=ajuster_quantite, args=(id, -.5), width="stretch")
        plus.button("Augmenter de 0,5 kg", key=f"comparateur_reference_plus:{id}", disabled=kg >= 50,
                    on_click=ajuster_quantite, args=(id, .5), width="stretch")
    with st.form(key=f"comparateur_reference_quantite_forme:{id}", border=False):
        cle = f"comparateur_reference_saisie:{id}"
        st.session_state.setdefault(cle, f"{kg:g}".replace(".", ","))
        st.text_input("Quantité (kg)", key=cle, help="De 0,1 à 50 kg. Entrée pour valider.")
        st.caption("Entrée pour valider · de 0,1 à 50 kg")
        st.form_submit_button("Valider", on_click=saisir_quantite, args=(id,))
    if erreur := st.session_state.get(f"comparateur_reference_erreur:{id}"):
        st.error(erreur)


def afficher_article(id, choix, historiques):
    ref, marche, jour = (choix[c] for c in ("reference", "marche", "date"))
    kg = choix["kg"]
    par_ref, _ = index_cotation(historiques[marche], jour) if marche in historiques else ({}, {})
    offre = par_ref.get(ref)
    identite = signature(offre[1]) if offre else None
    if choix.get("signature") is not None and tuple(choix["signature"]) != identite:
        offre = None
    with st.container(border=True):
        st.write(f"**{descriptif(offre[1]) if offre else ref}**")
        st.caption(f"{nom_carte(marche)} · {date.fromisoformat(jour):%d/%m/%Y}")
        st.button("Retirer", icon=":material/delete:", key=f"comparateur_reference_retire:{id}",
                  on_click=retirer_article, args=(id,), help=f"Retirer {ref}")
        if offre:
            valeur = offre[0]
            classe = ("🟢 Bas" if valeur < 5 else "🟡 Modéré" if valeur < 10
                      else "🟠 Élevé" if valeur < 20 else "🔴 Très élevé")
            couleur = "#167047" if valeur < 5 else "#ad7100" if valeur < 10 else "#b95615" if valeur < 20 else "#a91b28"
            st.html(f'<div><strong>{euros(montant_ligne(kg, valeur))}</strong> · {euros(valeur)}/kg TTC '
                    f'<span style="display:inline-block;width:.7rem;height:.7rem;border-radius:50%;background:{couleur}" aria-hidden="true"></span> {classe.split(" ",1)[-1]}</div>')
        else:
            st.warning("— Prix indisponible pour le relevé sélectionné.")
        with st.expander("Détail de la cotation"):
            st.write(ref)
            if offre:
                repere = repere_saisonnier(historiques[marche], jour, offre[1])
                if repere:
                    habituel, n, annees = repere
                    st.caption(f"Habituel en saison : {euros(habituel)}/kg · {n} semaines / {annees} ans.")
        afficher_quantite(id, kg)
    return offre[0] if offre else None


def afficher_total(total, panier, quantites, prix):
    montant, absentes = totaliser(quantites, prix)
    if prix:
        etiquette = f"Sous-total ({len(prix)}/{len(quantites)} articles chiffrés)" if absentes else "Total du panier TTC"
        total.metric(etiquette, euros(montant))
        offres_source = {}
        for id, valeur in prix.items():
            marche = panier[id]["marche"]
            offres_source[marche] = offres_source.get(marche, 0) + montant_ligne(quantites[id], valeur)
        for marche, somme in offres_source.items():
            st.caption(f"{nom_carte(marche)} : {euros(somme)}")
    elif panier:
        total.warning("Total indisponible pour ces cotations.")


def panneau_panier(panier, historiques, colonne):
    quantites, prix = {}, {}
    with colonne.container(border=True, key="comparateur_reference_lignes"):
        st.markdown("#### Votre panier")
        total = st.empty()
        st.caption("Observatoire des prix TTC. Aucun achat, paiement, frais de livraison, supplément de TVA ou remise appliqué.")
        if retrait_recent():
            st.caption(f"Article retiré. Annulation possible pendant {DELAI_ANNULATION} secondes.")
            st.button("Annuler le retrait", on_click=annuler_retrait)
        if not panier:
            st.info("🧺 Votre panier est vide. Recherchez un article ou découvrez les relevés par rayon.")
            lien("supermarche", "Voir les prix en supermarché")
            lien("gros", "Voir les prix de gros")
        for identifiant, choix in panier.items():
            quantites[identifiant] = choix["kg"]
            valeur = afficher_article(identifiant, choix, historiques)
            if valeur is not None:
                prix[identifiant] = valeur
        afficher_total(total, panier, quantites, prix)


def cotations_periode(historiques, bornes, mots):
    deb, fin = (j.isoformat() for j in bornes)
    resultats = []
    for marche, df in historiques.items():
        extrait = df.loc[df["date_debut"].between(deb, fin)]
        refs = rechercher(extrait, mots)
        extrait = extrait.loc[extrait["libelle_brut"].isin(refs)].drop_duplicates(
            ["date_debut", "libelle_brut"], keep=False,
        )
        for ligne in extrait.to_dict("records"):
            prix = pd.to_numeric(ligne["prix_ttc_kg"], errors="coerce")
            if not prix_positive(prix):
                continue
            ref = ligne["libelle_brut"]
            identite = signature(ligne)
            resultats.append((ligne["date_debut"], marche, ref, float(prix), identite))
    return sorted(resultats, key=lambda ligne: ligne[:3], reverse=True)


def tableau_periode(cotations):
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
        st.info(f"Aucun résultat pour « {mot} » sur cette période. Essayez « pomme » ou « poireau ».")
        return
    nombre = f"{len(cotations):,}".replace(",", " ")
    st.caption(f"{nombre} cotation(s) sur la période · {len(historiques)} marché(s) recherché(s).")
    tableau_periode(cotations)
    disponibles = [(jour, marche, ref, prix, identite) for jour, marche, ref, prix, identite in cotations
                   if id_article(marche, ref, jour) not in panier][:250]
    if disponibles:
        choix = st.selectbox("Référence à ajouter", disponibles, index=None,
                             format_func=lambda ligne: f"{ligne[2]} · {nom_carte(ligne[1])} · {ligne[0]}")
        if choix:
            jour, m, ref, prix, identite = choix
            st.button("Ajouter", key="comparateur_reference_ajout_periode", on_click=ajouter_article,
                      args=(m, ref, jour), kwargs={"signature": identite, "prix": prix})


def afficher_tableau_comparatif(lignes):
    """Tableau sur ordinateur, lignes empilées sans défilement horizontal sur mobile."""
    colonnes = list(lignes[0])
    entete = "".join(f'<th scope="col" role="columnheader">{escape(c)}</th>' for c in colonnes)
    corps = "".join(
        "<tr role=\"row\">" + "".join(
            f'<td role="cell"><span aria-hidden="true">{escape(c)}</span>{escape(str(ligne[c]))}</td>'
            for c in colonnes
        ) + "</tr>" for ligne in lignes
    )
    st.html(f"""<table class="aw-comparatif" role="table" aria-label="Prix du panier par marché">
    <thead role="rowgroup"><tr role="row">{entete}</tr></thead><tbody role="rowgroup">{corps}</tbody></table>
    <style>
    .aw-comparatif {{width:100%;border-collapse:collapse;table-layout:fixed;color:#213b2a;}}
    .aw-comparatif :is(th,td) {{text-align:left;padding:.6rem;overflow-wrap:anywhere;border-bottom:1px solid #cbd9c9;}}
    .aw-comparatif th {{background:#edf5e6;}}
    .aw-comparatif td span {{display:none;}}
    @media(max-width:640px) {{
      .aw-comparatif,.aw-comparatif tbody,.aw-comparatif tbody tr {{display:block;}}
      .aw-comparatif thead {{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);}}
      .aw-comparatif tbody tr {{margin:.7rem 0;border:1px solid #cbd9c9;border-radius:10px;overflow:hidden;}}
      .aw-comparatif td {{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);gap:.45rem;}}
      .aw-comparatif td span {{display:block;font-weight:650;}}
    }}
    </style>""")


def identite_comparative(ligne):
    """Le libellé complet protège aussi contre les différences de calibre et de catégorie."""
    if ligne.get("unite") != "kg" or not prix_positive(ligne["prix_ttc_kg"]):
        return None
    if not pd.notna(ligne["conditionnement"]) or not str(ligne["conditionnement"]).strip():
        # Le RNM précise la présentation « grappe » dans le libellé de certaines tomates
        # sans renseigner la colonne structurée. Ne rien déduire d'un simple champ vide.
        mots = sans_accents(str(ligne["libelle_brut"])).split()
        if ligne["produit"] != "tomate" or "grappe" not in mots:
            return None
        ligne = {**ligne, "conditionnement": "grappe"}
    identite = signature(ligne)
    provenance = ligne.get("provenance")
    return (*identite, str(provenance).strip().casefold() if pd.notna(provenance) else "") if identite else None


def construire_comparatif(panier, historiques, dates, marches):
    """Regroupe les cotations ajoutées par référence stricte et semaine réelle."""
    caches, groupes = {}, {}

    def bourse(marche, jour):
        cle = (marche, jour)
        if cle not in caches:
            df = historiques.get(marche)
            caches[cle] = index_cotation(df, jour)[0] if df is not None and jour else {}
        return caches[cle]

    for id, choix in panier.items():
        marche, jour, ref = (choix[c] for c in ("marche", "date", "reference"))
        offre = bourse(marche, jour).get(ref)
        identite = identite_comparative(offre[1]) if offre else None
        if choix.get("signature") is not None and (not offre or tuple(choix["signature"]) != signature(offre[1])):
            offre = identite = None
        cle = (identite, semaine(jour)) if identite else (id, semaine(jour))
        groupe = groupes.setdefault(cle, {"reference": ref, "jour": jour, "articles": [], "identite": identite})
        groupe["articles"].append((marche, jour, choix["kg"], offre))

    lignes = []
    for groupe in groupes.values():
        reference, cible = groupe["reference"], groupe["jour"]
        kg = sorted({q for _, _, q, _ in groupe["articles"]})
        prix = {}
        for marche in marches:
            sources = [(d, offre) for m, d, _, offre in groupe["articles"] if m == marche]
            if sources:
                # Si deux dates distinctes ont été ajoutées pour ce marché dans cette semaine,
                # ne pas choisir arbitrairement l'une d'entre elles.
                jours_ajoutes = {d for d, _ in sources}
                if len(jours_ajoutes) == 1 and sources[0][1]:
                    j, offre = sources[0]
                    prix[marche] = (j, offre[0])
            elif groupe["identite"] is not None:
                j = jour_cote(dates.get(marche, []), cible)
                candidats = [offre for offre in bourse(marche, j).values()
                             if identite_comparative(offre[1]) == groupe["identite"]]
                if len(candidats) == 1:
                    prix[marche] = (j, candidats[0][0])
        lignes.append((reference, cible, kg, prix))
    return lignes


def comparer_panier(panier, historiques, dates, gros):
    if not panier:
        return
    marches = list(dict.fromkeys([gros, *(a["marche"] for a in panier.values()), "GMS légumes", "GMS fruits"]))
    groupes = construire_comparatif(panier, historiques, dates, marches)
    with st.expander("Comparer mon panier côte à côte", expanded=True):
        st.caption("Prix en € TTC/kg. Une ligne par référence comparable et par semaine de cotation. "
                   "Chaque prix indique sa date RNM. Les quantités du panier ne sont pas modifiées.")
        lignes = []
        for reference, cible, poids, prix in groupes:
            annee, num = semaine(cible)
            ligne = {"Référence RNM": reference, "Semaine": f"{num:02d}/{annee}",
                     "Quantité (kg)": " / ".join(f"{kg:g}".replace(".", ",") for kg in poids)}
            base = prix.get(gros)
            for marche in marches:
                if marche not in prix:
                    ligne[nom_carte(marche)] = "—"
                    continue
                jour, valeur = prix[marche]
                cellule = f"{euros(valeur)}/kg · {date.fromisoformat(jour):%d/%m/%Y}"
                if base and marche != gros:
                    delta = Decimal(str(valeur)) - Decimal(str(base[1]))
                    cellule += f" · écart {delta:+.2f}".replace(".", ",") + " €/kg"
                ligne[nom_carte(marche)] = cellule
            lignes.append(ligne)
        afficher_tableau_comparatif(lignes)
        for marche in marches:
            if marche == gros:
                continue
            afficher_ecart(groupes, gros, marche)


def afficher_ecart(groupes, gros, rayon):
    commun = [(poids, prix) for _, _, poids, prix in groupes if gros in prix and rayon in prix]
    titre = (f"**{nom_carte(gros)} ↔ {nom_carte(rayon)} : "
             f"{len(commun)}/{len(groupes)} référence(s) comparable(s)**")
    if not commun:
        st.caption(titre + " · aucun écart calculé.")
        return
    quantites = [(poids[0], prix) for poids, prix in commun if len(poids) == 1]
    if not quantites:
        st.markdown(titre + " · écarts au kilo uniquement : quantités différentes.")
        return
    total_gros, total_rayon = (sum(montant_ligne(kg, prix[marche][1]) for kg, prix in quantites)
                               for marche in (gros, rayon))
    nature = "Total comparé" if len(quantites) == len(groupes) else "Sous-total comparé"
    ecart = ("+" if total_rayon >= total_gros else "-") + euros(abs(total_rayon - total_gros))
    st.markdown(f"{titre} · {nature} sur {len(quantites)} référence(s) de même quantité : "
                f"{euros(total_gros)} / {euros(total_rayon)} · écart : {ecart}")


def choisir_periode(colonne_date, dates, derniers, marche):
    cible = st.session_state.get("comparateur_reference_date") or derniers[marche] or next((j for j in derniers.values() if j), None)
    dates_filtrees = dates
    bornes = ()
    mode = "Date"
    if cible:
        st.session_state["comparateur_reference_date"] = cible
        st.session_state["comparateur_reference_calendrier"] = date.fromisoformat(cible)

        def choisir_date():
            choisie = st.session_state["comparateur_reference_calendrier"]
            if choisie is not None:
                st.session_state["comparateur_reference_date"] = choisie.isoformat()

        st.html("""
        <style>
        .st-key-comparateur_reference_carte_calendrier {
            border-radius: 16px; padding: .85rem 1rem;
            background: linear-gradient(140deg, #1f5a2e0d, #f6b31b0d);
        }
        .st-key-comparateur_reference_carte_calendrier [data-testid="stDateInput"] input {
            font-weight: 650; font-variant-numeric: tabular-nums;
        }
        </style>
        """)
        calendrier = colonne_date.container(border=True, key="comparateur_reference_carte_calendrier")
        calendrier.markdown("#### 📅 Période des prix")
        if derniers[marche]:
            calendrier.caption(f"Dernier relevé disponible : {date.fromisoformat(derniers[marche]):%d/%m/%Y}.")
        periode = dates[marche]
        mode = calendrier.radio("Choix de la période", ("Date", "Période"),
                                horizontal=True, label_visibility="collapsed",
                                key="comparateur_reference_mode_periode")
        if mode == "Période":
            ensemble = [j for relevés in dates.values() for j in relevés]
            bornes = calendrier.date_input(
                "Dates de début et de fin",
                value=(date.fromisoformat(st.session_state["comparateur_reference_debut"]),
                       date.fromisoformat(st.session_state["comparateur_reference_fin"]))
                      if st.session_state.get("comparateur_reference_debut") and st.session_state.get("comparateur_reference_fin")
                      else (max(date.fromisoformat(min(ensemble)), date.fromisoformat(cible) - timedelta(days=6)),
                            date.fromisoformat(cible)),
                min_value=date.fromisoformat(min(ensemble)), max_value=date.fromisoformat(max(ensemble)),
                format="DD/MM/YYYY", key="comparateur_reference_intervalle",
                help="Cliquez sur le premier jour puis sur le dernier.",
            )
            if len(bornes) == 2:
                deb, fin = (j.isoformat() for j in bornes)
                st.session_state.update(comparateur_reference_debut=deb, comparateur_reference_fin=fin)
                dates_filtrees = {m: [j for j in ds if deb <= j <= fin] for m, ds in dates.items()}
                cible = next(iter(dates_filtrees[marche]), fin)
                n = sum(len(ds) for ds in dates_filtrees.values())
                calendrier.caption(f"{n} relevé(s) de marché du {bornes[0]:%d/%m/%Y} au {bornes[1]:%d/%m/%Y}.")
            else:
                calendrier.caption("Choisissez un début et une fin pour afficher les cotations.")
        else:
            calendrier.date_input(
                "Date choisie", min_value=date.fromisoformat(min(cible, periode[-1] if periode else cible)),
                max_value=date.fromisoformat(max(cible, periode[0] if periode else cible)),
                format="DD/MM/YYYY", key="comparateur_reference_calendrier", on_change=choisir_date,
                help="Choisissez une date dans le calendrier ou saisissez-la au format JJ/MM/AAAA.",
            )

    jours = {m: jour_cote(releves, cible) for m, releves in dates_filtrees.items()}
    jour = jours[marche]
    if cible and mode == "Date":
        if jour is None:
            calendrier.info("Aucune cotation cette semaine.")
        else:
            calendrier.caption(f"Relevé affiché : {date.fromisoformat(jour):%d/%m/%Y}.")
        date_base = jour or cible
        avant = next((j for j in periode if j < date_base), None)
        apres = next((j for j in reversed(periode) if j > date_base), None)
        def changer_releve(suivant):
            st.session_state["comparateur_reference_date"] = suivant

        for etiquette, suivant in zip(("← Relevé précédent", "Relevé suivant →"), (avant, apres)):
            calendrier.button(etiquette, disabled=suivant is None, on_click=changer_releve, args=(suivant,), width="stretch")

    return jours, bornes


RECHERCHE_DIRECTE = st.components.v2.component(
    "agrowatch_recherche_reference",
    html='<label for="agro-search">Rechercher un aliment</label>'
         '<input id="agro-search" type="search" maxlength="80" placeholder="Ex. kiwi, poireau ou framboise" />',
    css="""
    label {display:block; margin-bottom:.35rem; font-size:.9rem;}
    input {box-sizing:border-box; width:100%; min-height:44px; padding:.5rem .75rem; border-radius:.5rem;
           border:1px solid var(--st-border-color,#aaa); color:var(--st-text-color,#202020);
           background:var(--st-secondary-background-color,#fff); font:inherit;}
    """,
    js="""
    export default function({parentElement, setStateValue}) {
        const input = parentElement.querySelector("input");
        if (!input) return;
        let timer;
        const change = () => {
            clearTimeout(timer);
            timer = setTimeout(() => setStateValue("texte", input.value), 325);
        };
        input.addEventListener("input", change);
        return () => { clearTimeout(timer); input.removeEventListener("input", change); };
    }
    """,
)


def afficher_recherche(gauche, recherche, jours, marche, bornes, panier):
    gauche.caption("Repères au kilo : bas < 5 €, modéré de 5 à moins de 10 €, élevé de 10 à moins de 20 €, très élevé à partir de 20 €.")
    with gauche:
        valeur = RECHERCHE_DIRECTE(key="comparateur_reference_live", on_texte_change=lambda: None)
        mot = getattr(valeur, "texte", None) or ""
    st.html("""
    <style>
    .st-key-comparateur_reference_resultats,
    .st-key-comparateur_reference_resultats [data-testid="stVerticalBlock"] {gap:.26rem;}
    .st-key-comparateur_reference_resultats [data-testid="stHorizontalBlock"] {padding:.1rem 0;}
    .st-key-comparateur_reference_resultats button, .st-key-comparateur_reference_lignes button {
        min-height:44px; height:auto; white-space:normal; padding:.45rem .65rem;
    }
    .st-key-comparateur_reference_resultats button p, .st-key-comparateur_reference_lignes button p {
        white-space:normal !important; overflow:visible !important; text-overflow:clip !important;
        overflow-wrap:normal; line-height:1.2;
    }
    [class*="st-key-aw_pas_"] button p {word-break:normal !important; overflow-wrap:normal !important;}
    [class*="st-key-aw_pas_"] button {padding-inline:.25rem;}
    [class*="st-key-aw_pas_"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
        flex:1 1 calc(50% - .5rem) !important; min-width:0 !important;
    }
    </style>
    """)
    with gauche.container(key="comparateur_reference_resultats", height=245 if mot and not bornes else "content",
                          border=bool(mot and not bornes)):
        elargir = st.checkbox("Élargir la recherche aux autres marchés", value=False,
                              key="comparateur_reference_recherche_large")
        autres = [marche, *(m for m in recherche if m != marche)] if elargir else [marche]
        if elargir:
            st.caption("Recherche élargie : le marché sélectionné apparaît en premier. Les autres résultats sont groupés par marché.")
        if mot and bornes:
            recherche_periode(mot, {m: recherche[m] for m in autres}, bornes, panier)
        elif mot:
            # Rechercher sur le relevé réellement affiché, même si sa date diffère
            # de la date choisie (un autre jour de la même semaine RNM).
            index = {m: index_cotation(recherche[m], jours[m]) for m in autres}
            presenter_recherche(mot, index, jours)
        else:
            st.caption("Saisissez un aliment pour commencer.")


RETOUR_COMPARATEUR = st.components.v2.component(
    "agrowatch_retour_comparateur",
    html='<button type="button">← Retour</button>',
    css="""
    button {
        border:0; border-radius:999px; padding:2px 7px; cursor:pointer;
        background:#1f5a2e; color:white; font:650 .86rem/1.5 system-ui;
    }
    button:hover {background:#164724;}
    button:focus-visible {outline:2px solid #1f5a2e; outline-offset:2px;}
    """,
    js="""
    export default function({parentElement, setTriggerValue}) {
        const bouton = parentElement.querySelector("button");
        bouton.onclick = () => {
            const nav = window.navigation;
            const precedente = nav?.entries().find(e => e.index === nav.currentEntry.index - 1);
            const url = precedente?.url ? new URL(precedente.url) : null;
            const chemin = url?.origin === location.origin ? url.pathname : "/";
            setTriggerValue("retour", chemin);
        };
        return () => { bouton.onclick = null; };
    }
    """,
)


def afficher_retour():
    pages = st.session_state.get("pages_agrowatch", {})
    if not pages:
        return
    st.html("""
    <style>
    .st-key-comparateur_retour_fixe {
        position:fixed; top:calc(4.5rem + 3px); z-index:1001; width:max-content;
    }
    </style>
    <div aria-hidden="true" style="height:24px"></div>
    """)
    with st.container(key="comparateur_retour_fixe"):
        action = RETOUR_COMPARATEUR(key="comparateur_retour_action", on_retour_change=lambda: None)
    if getattr(action, "retour", None):
        adresse = action.retour.rstrip("/").rsplit("/", 1)[-1]
        cible = pages.get(adresse) if adresse != "comparer-references" else None
        st.switch_page(cible or pages["accueil"])


def afficher():
    afficher_retour()
    hero("Comparer des références", "Cotations RNM détaillées et comparables en € TTC/kg. "
         "Les favoris restent dans Mes produits.")
    chemin = Path(CHEMIN_BASE)
    if not chemin.is_file():
        st.info("La base des cotations détaillées n’est pas disponible.")
        return
    try:
        historiques = cotations_detaillees(chemin, chemin.stat().st_mtime_ns)
    except (sqlite3.Error, pd.errors.DatabaseError):
        st.error("Impossible de lire la table des cotations détaillées.")
        return
    if not historiques:
        st.info("Aucune cotation au kilo dans les marchés pris en charge.")
        return
    pilotes = set()
    dates = {m: sorted(df["date_debut"].unique(), reverse=True) for m, df in historiques.items()}
    derniers = {m: jours[0] if jours else None for m, jours in dates.items()}
    colonne_marche, colonne_date = st.columns([3, 2])
    marche, production = cartes_marche(colonne_marche, historiques)
    if marche not in ("GMS fruits", "GMS légumes"):
        st.session_state["comparateur_reference_reference_gros"] = marche
    if not dates[marche]:
        st.info("Données indisponibles pour ce marché.")

    jours, bornes = choisir_periode(colonne_date, dates, derniers, marche)
    recherche = historiques
    if production != "Tous":
        recherche = {m: df.loc[df["bio"].eq(production == "Bio")] for m, df in historiques.items()}
    panier = articles()
    gauche, droite = st.columns([3, 2])
    if panier:
        st.sidebar.markdown("[Voir mon panier](#votre-panier)")
    st.html("""
    <style>
    .st-key-comparateur_reference_lignes [data-testid="InputInstructions"] {display:none;}
    .st-key-comparateur_reference_lignes [data-testid="stForm"] {padding:0;}
    .st-key-comparateur_reference_lignes button, .st-key-comparateur_reference_resultats button {min-height:44px;}
    @media(min-width:1050px) {
      [data-testid="stColumn"]:has(.st-key-comparateur_reference_lignes) {
        position:sticky;top:3.75rem;align-self:start;max-height:calc(100dvh - 4.5rem);overflow-y:auto;
      }
    }
    </style>
    """)
    afficher_recherche(gauche, recherche, jours, marche, bornes, panier)
    panneau_panier(panier, historiques, droite)
    gros = st.session_state.get("comparateur_reference_reference_gros", "Rungis")
    if gros not in historiques:
        gros = "Rungis"
    comparer_panier(panier, historiques, dates, gros)


if __name__ == "__main__":
    afficher()
