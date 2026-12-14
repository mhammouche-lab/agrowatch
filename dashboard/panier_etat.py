"""État du panier, indépendant des widgets et des pages."""
from datetime import date
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import re
from time import monotonic
from uuid import uuid4

import streamlit as st

DOSSIER = Path(__file__).resolve().parents[1] / ".panier-etats"
JETON = "panier_jeton"
PARAMETRE = "panier"
CLE = "panier_v2"
PREFERENCES = ("panier_date", "panier_marche_actif", "panier_reference_gros",
               "panier_circuit", "panier_type", "panier_production", "panier_mode",
               "panier_debut", "panier_fin", "panier_mode_periode", "panier_famille")


def _fichier(jeton):
    return DOSSIER / f"{jeton}.json"


def _lier(jeton):
    if st.query_params.get(PARAMETRE) != jeton:
        st.query_params[PARAMETRE] = jeton


def hydrater():
    etat = st.session_state.get(CLE)
    if etat is not None:
        if st.session_state.get(JETON):
            _lier(st.session_state[JETON])
        return etat
    etat = {"articles": {}, "preferences": {}, "total": None, "couverture": 0}
    jeton = st.query_params.get(PARAMETRE, "")
    if re.fullmatch(r"[a-f0-9]{32}", jeton) and _fichier(jeton).is_file():
        try:
            lu = json.loads(_fichier(jeton).read_text(encoding="utf-8"))
            st.session_state[JETON] = jeton
            if isinstance(lu.get("articles"), dict):
                etat.update(lu)
        except (OSError, ValueError, TypeError, AttributeError):
            pass
    st.session_state[CLE] = etat
    for cle, valeur in etat["preferences"].items():
        if cle in PREFERENCES:
            st.session_state.setdefault(cle, valeur)
    return etat


def sauvegarder():
    etat = hydrater()
    etat["preferences"] = {cle: st.session_state[cle] for cle in PREFERENCES
                           if cle in st.session_state}
    if not etat["articles"] and not st.session_state.get(JETON):
        return
    jeton = st.session_state.setdefault(JETON, uuid4().hex)
    DOSSIER.mkdir(parents=True, exist_ok=True)
    fichier = _fichier(jeton)
    contenu = json.dumps(etat, ensure_ascii=False, default=str)
    if len(contenu.encode()) > 180000:
        raise ValueError("Le panier dépasse la taille maximale.")
    temporaire = fichier.with_suffix(f".{uuid4().hex}.tmp")
    temporaire.write_text(contenu, encoding="utf-8")
    temporaire.replace(fichier)
    _lier(jeton)


def articles():
    return hydrater()["articles"]


def id_article(marche, reference, date_iso):
    return sha256(json.dumps([marche, reference, str(date_iso)], ensure_ascii=False).encode()).hexdigest()[:24]


def ajouter_article(marche, reference, date_iso, *, signature=None, kg=1.0, prix=None):
    date_iso = date.fromisoformat(str(date_iso)).isoformat()
    kg = float(kg)
    if not isfinite(kg) or not 0.1 <= kg <= 50:
        raise ValueError("La quantité doit être comprise entre 0,1 et 50 kg.")
    identifiant = id_article(marche, reference, date_iso)
    if len(articles()) >= 100 and identifiant not in articles():
        st.toast("Le panier est limité à 100 articles.")
        return identifiant
    articles().setdefault(identifiant, {"marche": marche, "reference": reference, "date": date_iso,
                                        "signature": signature, "kg": kg, "prix": prix})
    sauvegarder()
    st.toast("Ajouté au panier")
    return identifiant


def retirer_article(identifiant):
    article = articles().pop(identifiant, None)
    if article is not None:
        st.session_state["panier_annulation"] = (monotonic() + 10, identifiant, article)
        sauvegarder()
        st.toast("Article retiré")


def annuler_retrait():
    retrait = st.session_state.pop("panier_annulation", None)
    if retrait and monotonic() < retrait[0]:
        articles()[retrait[1]] = retrait[2]
        sauvegarder()


def annulation_disponible():
    retrait = st.session_state.get("panier_annulation")
    return bool(retrait and monotonic() < retrait[0])


def compter_articles():
    return len(articles())


def fixer_total(montant, couverture):
    etat = hydrater()
    if (montant, couverture) != (etat["total"], etat["couverture"]):
        etat.update(total=montant, couverture=couverture)
        sauvegarder()


def total_courant():
    return hydrater()["total"]


def couverture_courante():
    return hydrater()["couverture"], compter_articles()
