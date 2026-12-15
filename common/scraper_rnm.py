"""
Scraping commun du site du RNM (rnm.franceagrimer.fr). Tout le monde utilise ce fichier.

Le principe, en 3 étapes (comme dans le cours) :
    1. requests  : on envoie le formulaire du site (code du marché + date)   -> telecharger_page()
    2. BeautifulSoup : on lit le tableau des prix dans la page               -> lire_page()
    3. on renvoie une ligne (un dictionnaire) par prix                       -> recuperer_semaine()

Exemple :
    from common.scraper_rnm import recuperer_semaine, recuperer_historique
    lignes = recuperer_semaine(2502, "19-11-26")                   # une seule semaine
    df = recuperer_historique(2502, "2015-01-01", "2026-11-25")    # une page par semaine

Les 3 pièges du site (c'est pour eux que le code fait plus que « requests + select ») :
    Piège 1 : si on demande une date sans prix (un dimanche, une date trop ancienne), le site
              renvoie une AUTRE date sans prévenir. On garde donc la date écrite dans la page.
    Piège 2 : les prix sont en TTC ou en HT, au kg ou « les 100 pièces » : c'est écrit dans
              l'en-tête du tableau, on le lit pour ne pas mélanger les prix.
    Piège 3 : une case vide n'est pas un prix à 0 : elle reste vide (None).

Règles de politesse (à ne pas modifier) :
    - une pause de 3 secondes entre deux requêtes ;
    - un User-Agent honnête qui dit qui on est ;
    - on s'arrête si le site refuse (erreur 403 ou 429) ;
    - chaque page est gardée dans data/cache_html/ : on ne la redemande jamais.
"""

import os
import re
import time
from datetime import date, datetime, timedelta

import pandas as pd
import requests
from bs4 import BeautifulSoup

# ---------------------------------------------------------------------------
# Réglages communs
# ---------------------------------------------------------------------------

URL_PRIX = "https://rnm.franceagrimer.fr/prix"

# Adresse de contact envoyée au site avec chaque requête (politesse du scraping).
# Elle n'est pas écrite ici : chacun la met dans la variable d'environnement
# AGROWATCH_CONTACT avant de lancer la collecte, par exemple dans PowerShell :
#     $env:AGROWATCH_CONTACT = "prenom.nom@ecole.fr"
CONTACT = os.environ.get("AGROWATCH_CONTACT", "").strip()
USER_AGENT = "AgroWatch - projet etudiant Eugenia School" + (f" (contact : {CONTACT})" if CONTACT else "")

PAUSE_SECONDES = 3
DOSSIER_CACHE = "data/cache_html"

# Stade de commercialisation de chaque marché (codes vérifiés sur le site le 08/12/2026).
# Un marché absent de cette liste aura un stade vide : l'ajouter ici.
STADES = {
    # Détail en grande surface : fruits, légumes, marée, viande, lait et œufs
    2503: "Détail GMS", 2502: "Détail GMS", 2500: "Détail GMS", 2501: "Détail GMS", 2504: "Détail GMS",
    # Détail en magasins bio : fruits, légumes, lait et œufs, viande
    3026: "Détail magasins bio", 3027: "Détail magasins bio", 3028: "Détail magasins bio",
    3029: "Détail magasins bio",
    # Grossistes fruits et légumes : Rungis et les autres villes (et leurs versions bio)
    123: "Grossistes", 201: "Grossistes", 95: "Grossistes", 97: "Grossistes", 108: "Grossistes",
    30: "Grossistes", 71: "Grossistes", 72: "Grossistes", 52: "Grossistes", 110: "Grossistes",
    513: "Grossistes", 31: "Grossistes", 27: "Grossistes", 26: "Grossistes", 66: "Grossistes",
    3002: "Grossistes",
    # Grossistes Rungis : viande, marée, œufs, beurre-fromage (mensuel), restauration collective
    # (mensuel), fleurs
    162: "Grossistes", 157: "Grossistes", 159: "Grossistes", 168: "Grossistes", 153: "Grossistes",
    158: "Grossistes", 156: "Grossistes", 121: "Grossistes", 502: "Grossistes", 503: "Grossistes",
    504: "Grossistes", 505: "Grossistes", 1458: "Grossistes", 155: "Grossistes", 3017: "Grossistes",
    122: "Grossistes",
}

MOIS = {"janvier": 1, "février": 2, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6, "juillet": 7,
        "août": 8, "aout": 8, "septembre": 9, "octobre": 10, "novembre": 11, "décembre": 12, "decembre": 12}

# Colonnes du CSV brut, dans cet ordre (voir common/schema.md)
COLONNES = [
    "date_debut", "code_marche", "marche", "stade", "taxe", "unite_page",
    "libelle_brut", "prix_moyen", "variation", "prix_min", "prix_max",
    "date_demandee", "date_recuperation",
]

session = requests.Session()
session.headers.update({"User-Agent": USER_AGENT})


# ---------------------------------------------------------------------------
# Étape 1 : télécharger une page (requests)
# ---------------------------------------------------------------------------

def telecharger_page(code_marche, date_jjmmaa):
    """Envoie le formulaire du site (MARCHE + DATE) et renvoie le HTML de la page.

    date_jjmmaa : la date au format du site, par exemple "19-11-26".
    """
    fichier_cache = os.path.join(DOSSIER_CACHE, f"{code_marche}_{date_jjmmaa}.html")

    # Page déjà téléchargée : on la relit, sans rien demander au site
    if os.path.exists(fichier_cache):
        with open(fichier_cache, encoding="utf-8") as f:
            return f.read()

    reponse = session.post(URL_PRIX, data={"MARCHE": code_marche, "DATE": date_jjmmaa}, timeout=30)
    if reponse.status_code in (403, 429):
        raise RuntimeError(f"Le site a refusé la requête (code {reponse.status_code}). On arrête la collecte.")
    reponse.raise_for_status()
    reponse.encoding = "utf-8"

    os.makedirs(DOSSIER_CACHE, exist_ok=True)
    with open(fichier_cache, "w", encoding="utf-8") as f:
        f.write(reponse.text)
    time.sleep(PAUSE_SECONDES)
    return reponse.text


# ---------------------------------------------------------------------------
# Étape 2 : lire une page (BeautifulSoup)
# ---------------------------------------------------------------------------

def en_nombre(texte):
    """" 1.80" -> 1.8. Une case vide ou "=" -> None (piège 3 : jamais 0)."""
    texte = texte.replace("\xa0", " ").strip()
    try:
        return float(texte.replace(",", "."))
    except ValueError:
        return None


def lire_nom_marche(soupe):
    """Le titre h1, sans le petit texte "(cours Détail)"."""
    titre = soupe.select_one("h1")
    if titre is None:
        return ""
    if titre.small is not None:
        titre.small.extract()
    return titre.get_text(" ", strip=True)


def lire_date(texte_page):
    """Piège 1 : la date ÉCRITE dans la page (jamais la date demandée), au format AAAA-MM-JJ.

    3 façons de l'écrire selon le marché :
        "semaine 47 du 16-11-2026"   grandes surfaces (chaque semaine)
        "marché du 18-11-2026"       grossistes (chaque jour)
        "mois : novembre 2026"       marchés mensuels (155, 3017) -> le 1er du mois
    """
    jour = (re.search(r"semaine \d+ du (\d{2}-\d{2}-\d{4})", texte_page)
            or re.search(r"marché du\s+(\d{2}-\d{2}-\d{4})", texte_page))
    if jour:
        return datetime.strptime(jour.group(1), "%d-%m-%Y").date().isoformat()

    mois = re.search(r"mois\s*:\s*([a-zéû]+)\s+(\d{4})", texte_page, re.IGNORECASE)
    if mois and mois.group(1).lower() in MOIS:
        return date(int(mois.group(2)), MOIS[mois.group(1).lower()], 1).isoformat()
    return None


def lire_taxe_et_unite(soupe):
    """Piège 2 : l'en-tête du tableau dit « en € TTC le kg », « en € HT les 10 tiges »...
    Renvoie ("TTC" ou "HT", "kg" ou "10 tiges"...). L'unité sert d'unité par défaut au nettoyage."""
    entete = soupe.select_one("th.thcot")
    texte = entete.get_text(" ", strip=True) if entete else ""

    taxe = "TTC" if "TTC" in texte else ("HT" if "HT" in texte else None)
    unite = re.search(r"€\s*(?:HT|TTC)\s+(?:les|le|la|l')\s*([^*]+)", texte)
    return taxe, (" ".join(unite.group(1).split()) if unite else None)


def lire_page(html, code_marche):
    """Lit le tableau de prix d'une page RNM. Renvoie une liste de lignes (dictionnaires)."""
    soupe = BeautifulSoup(html, "html.parser")
    marche = lire_nom_marche(soupe)
    date_debut = lire_date(soupe.get_text(" ", strip=True))
    taxe, unite_page = lire_taxe_et_unite(soupe)

    lignes = []
    # Une ligne de prix = un <tr> dont la première case a la classe "tdcotl" (le libellé)
    for case_libelle in soupe.select("td.tdcotl"):
        cases = case_libelle.find_parent("tr").select("td")
        if len(cases) < 5:
            continue
        # cases : 0 libellé | 1 prix moyen | 2 variation | 3 prix mini | 4 prix maxi
        lignes.append({
            "date_debut": date_debut,
            "code_marche": code_marche,
            "marche": marche,
            "stade": STADES.get(code_marche, ""),
            "taxe": taxe,
            "unite_page": unite_page,
            "libelle_brut": case_libelle.get_text(" ", strip=True),
            "prix_moyen": en_nombre(cases[1].get_text()),
            "variation": cases[2].get_text(strip=True),
            "prix_min": en_nombre(cases[3].get_text()),
            "prix_max": en_nombre(cases[4].get_text()),
        })
    return lignes


# ---------------------------------------------------------------------------
# Étape 3 : les fonctions à utiliser
# ---------------------------------------------------------------------------

def recuperer_semaine(code_marche, date_jjmmaa):
    """Télécharge et lit une page. Renvoie une liste de lignes."""
    lignes = lire_page(telecharger_page(code_marche, date_jjmmaa), code_marche)
    aujourd_hui = date.today().isoformat()
    for ligne in lignes:
        ligne["date_demandee"] = date_jjmmaa
        ligne["date_recuperation"] = aujourd_hui
    return lignes


def recuperer_historique(code_marche, debut, fin, pas_en_jours=7):
    """Récupère une page tous les pas_en_jours jours entre deux dates ("AAAA-MM-JJ").

    Pour choisir les dates à partir de celles publiées par le site, utiliser plutôt
    python -m scripts.collecter <nom> (même méthode pour tout le groupe).
    """
    jour = datetime.strptime(debut, "%Y-%m-%d").date()
    jour_fin = datetime.strptime(fin, "%Y-%m-%d").date()
    toutes_les_lignes = []

    while jour <= jour_fin:
        date_site = jour.strftime("%d-%m-%y")
        try:
            lignes = recuperer_semaine(code_marche, date_site)
            toutes_les_lignes.extend(lignes)
            print(f"{code_marche} {date_site} : {len(lignes)} prix")
        except requests.RequestException as erreur:
            # Erreur réseau ponctuelle : on note et on continue (relancer reprendra grâce au cache)
            print(f"{code_marche} {date_site} : erreur, à relancer ({erreur})")
        jour += timedelta(days=pas_en_jours)

    df = pd.DataFrame(toutes_les_lignes, columns=COLONNES)
    # Piège 1 : deux dates demandées peuvent renvoyer la même page -> un seul exemplaire de chaque prix
    return df.drop_duplicates(subset=["date_debut", "code_marche", "libelle_brut"])


if __name__ == "__main__":
    # Petit test : une seule semaine du marché Légumes GMS
    print(pd.DataFrame(recuperer_semaine(2502, "19-11-26")).head())
