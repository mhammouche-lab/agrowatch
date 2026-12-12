"""
Fonction de scraping commune pour le site du RNM (rnm.franceagrimer.fr).

Tout le monde utilise ce fichier : chacun change seulement le code du marché.

Exemple :
    from common.scraper_rnm import recuperer_semaine, recuperer_historique
    lignes = recuperer_semaine(2502, "19-11-26")        # une seule semaine
    df = recuperer_historique(2502, "2015-01-01", "2026-11-25")  # tout l'historique

Codes des marchés (vérifiés le 25/11/2026) :
    2503 = Fruits France DETAIL GMS            (€ TTC le kg, chaque semaine)
    2502 = Légumes France DETAIL GMS           (€ TTC le kg, chaque semaine)
    3026 = Fruits magasins spécialisés bio     (€ TTC le kg, depuis mars 2022)
    3027 = Légumes magasins spécialisés bio    (€ TTC le kg)
    123  = MIN de Rungis, fruits et légumes    (€ HT le kg, chaque jour)

Règles de politesse (à ne pas modifier) :
    - une pause de 3 secondes entre deux requêtes
    - un User-Agent honnête qui dit qui on est
    - on s'arrête si le site refuse (erreur 403 ou 429)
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

# Dossier où l'on garde chaque page téléchargée. Si le script plante,
# on ne retélécharge pas les pages déjà récupérées.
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
# 1. Télécharger une page
# ---------------------------------------------------------------------------

def telecharger_page(code_marche, date_jjmmaa):
    """Envoie le formulaire du RNM et renvoie le HTML de la page.

    date_jjmmaa : la date au format du site, par exemple "19-11-26".
    """
    # Si la page est déjà dans le cache, on la relit au lieu de la retélécharger
    os.makedirs(DOSSIER_CACHE, exist_ok=True)
    fichier_cache = os.path.join(DOSSIER_CACHE, f"{code_marche}_{date_jjmmaa}.html")
    if os.path.exists(fichier_cache):
        with open(fichier_cache, encoding="utf-8") as f:
            return f.read()

    # Sinon, on envoie le formulaire : deux champs, MARCHE et DATE
    reponse = session.post(URL_PRIX, data={"MARCHE": code_marche, "DATE": date_jjmmaa}, timeout=30)

    # Le site refuse : on arrête tout, on ne force jamais
    if reponse.status_code in (403, 429):
        raise RuntimeError(f"Le site a refusé la requête (code {reponse.status_code}). On arrête la collecte.")
    reponse.raise_for_status()

    # Le site est en UTF-8
    reponse.encoding = "utf-8"
    html = reponse.text

    # On garde la page dans le cache, puis on fait une pause
    with open(fichier_cache, "w", encoding="utf-8") as f:
        f.write(html)
    time.sleep(PAUSE_SECONDES)
    return html


# ---------------------------------------------------------------------------
# 2. Lire une page
# ---------------------------------------------------------------------------

def _texte_vers_nombre(texte):
    """Transforme " 1.80" en 1.8. Renvoie None si la cellule est vide ou "="."""
    texte = texte.replace("\xa0", " ").strip()
    if texte in ("", "="):
        return None
    try:
        return float(texte.replace(",", "."))
    except ValueError:
        return None


def lire_page(html, code_marche):
    """Lit le tableau de prix d'une page RNM et renvoie une liste de lignes (dictionnaires)."""
    soupe = BeautifulSoup(html, "html.parser")

    # Nom du marché : le titre h1, sans le petit texte "(cours Détail)"
    titre = soupe.find("h1")
    if titre is not None and titre.small is not None:
        titre.small.extract()
    marche = titre.get_text(" ", strip=True) if titre else ""

    # Date AFFICHÉE par le site. Attention : si on demande une date trop ancienne
    # ou un dimanche, le site renvoie une autre date sans prévenir.
    # On garde donc toujours la date écrite dans la page, jamais la date demandée.
    texte_page = soupe.get_text(" ", strip=True)
    trouve = re.search(r"semaine \d+ du (\d{2}-\d{2}-\d{4})", texte_page)
    if trouve is None:
        trouve = re.search(r"marché du\s+(\d{2}-\d{2}-\d{4})", texte_page)
    date_debut = datetime.strptime(trouve.group(1), "%d-%m-%Y").date().isoformat() if trouve else None
    if trouve is None:
        # Marchés mensuels (Rungis beurre-fromage 155, restauration collective 3017) :
        # "mois : novembre 2026" -> le 1er du mois
        mensuel = re.search(r"mois\s*:\s*([a-zéû]+)\s+(\d{4})", texte_page, re.IGNORECASE)
        if mensuel and mensuel.group(1).lower() in MOIS:
            date_debut = date(int(mensuel.group(2)), MOIS[mensuel.group(1).lower()], 1).isoformat()

    # Taxe et unité : écrites dans l'en-tête du tableau ("en € TTC le kg", "en € HT les 100 pièces",
    # "en € HT les 10 tiges"). L'unité sert d'unité par défaut au nettoyage.
    entete = soupe.find("th", class_="thcot")
    texte_entete = entete.get_text(" ", strip=True) if entete else ""
    taxe = "TTC" if "TTC" in texte_entete else ("HT" if "HT" in texte_entete else None)
    unite = re.search(r"€\s*(?:HT|TTC)\s+(?:les|le|la|l')\s*([^*]+)", texte_entete)
    unite_page = " ".join(unite.group(1).split()) if unite else None

    # Les lignes de prix : chaque <tr> qui contient une cellule "tdcotl"
    lignes = []
    for cellule_libelle in soupe.find_all("td", class_="tdcotl"):
        tr = cellule_libelle.find_parent("tr")
        cellules = tr.find_all("td")
        if len(cellules) < 5:
            continue
        lignes.append({
            "date_debut": date_debut,
            "code_marche": code_marche,
            "marche": marche,
            "stade": STADES.get(code_marche, ""),
            "taxe": taxe,
            "unite_page": unite_page,
            "libelle_brut": cellule_libelle.get_text(" ", strip=True),
            "prix_moyen": _texte_vers_nombre(cellules[1].get_text()),
            "variation": cellules[2].get_text(strip=True),
            "prix_min": _texte_vers_nombre(cellules[3].get_text()),
            "prix_max": _texte_vers_nombre(cellules[4].get_text()),
        })
    return lignes


# ---------------------------------------------------------------------------
# 3. Fonctions à utiliser
# ---------------------------------------------------------------------------

def recuperer_semaine(code_marche, date_jjmmaa):
    """Télécharge et lit une page. Renvoie une liste de lignes."""
    html = telecharger_page(code_marche, date_jjmmaa)
    lignes = lire_page(html, code_marche)
    aujourd_hui = date.today().isoformat()
    for ligne in lignes:
        ligne["date_demandee"] = date_jjmmaa
        ligne["date_recuperation"] = aujourd_hui
    return lignes


def recuperer_historique(code_marche, debut, fin, pas_en_jours=7):
    """Récupère toutes les semaines entre deux dates (format "AAAA-MM-JJ").

    pas_en_jours=7 : une page par semaine. Pour Rungis (prix quotidiens),
    on garde aussi 7 : un jour par semaine suffit pour nos analyses.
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
            # Erreur réseau ponctuelle : on note et on continue.
            # Relancer le script plus tard reprendra grâce au cache.
            print(f"{code_marche} {date_site} : erreur, à relancer ({erreur})")
        jour += timedelta(days=pas_en_jours)

    df = pd.DataFrame(toutes_les_lignes, columns=COLONNES)
    # Si le site a renvoyé deux fois la même semaine (date trop ancienne, dimanche...),
    # on ne garde qu'un exemplaire de chaque prix.
    df = df.drop_duplicates(subset=["date_debut", "code_marche", "libelle_brut"])
    return df


if __name__ == "__main__":
    # Petit test : une seule semaine du marché Légumes GMS
    exemple = recuperer_semaine(2502, "19-11-26")
    print(pd.DataFrame(exemple).head())
