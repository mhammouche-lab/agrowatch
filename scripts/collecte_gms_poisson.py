import os
import re
import sys
import time
from datetime import date, datetime, timedelta

import pandas as pd
import requests
from bs4 import BeautifulSoup

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.nettoyage import nettoyer

URL = "https://rnm.franceagrimer.fr/prix"
CODE_MARCHE = 2500
DEBUT = date(2015, 1, 7)
FIN = date.today()
CONTACT = os.environ.get("AGROWATCH_CONTACT", "")
ENTETES = {"User-Agent": "AgroWatch - projet etudiant Eugenia School (contact : " + CONTACT + ")"}
COLONNES = ["date_debut", "code_marche", "marche", "stade", "taxe", "unite_page", "libelle_brut",
            "prix_moyen", "variation", "prix_min", "prix_max", "date_demandee", "date_recuperation"]


def en_nombre(texte):
    texte = texte.replace("\xa0", " ").strip()
    if texte == "" or texte == "=":
        return None
    try:
        return float(texte.replace(",", "."))
    except ValueError:
        return None


def telecharger(date_site):
    os.makedirs("data/cache_html", exist_ok=True)
    fichier = "data/cache_html/" + str(CODE_MARCHE) + "_" + date_site + ".html"
    if os.path.exists(fichier):
        with open(fichier, encoding="utf-8") as f:
            return f.read()

    reponse = requests.post(URL, data={"MARCHE": CODE_MARCHE, "DATE": date_site}, headers=ENTETES, timeout=30)
    if reponse.status_code == 403 or reponse.status_code == 429:
        sys.exit("Le site a refusé la requête, on arrête.")
    reponse.raise_for_status()
    reponse.encoding = "utf-8"
    html = reponse.text

    with open(fichier, "w", encoding="utf-8") as f:
        f.write(html)
    time.sleep(3)
    return html


def lire_page(html, date_site):
    soupe = BeautifulSoup(html, "html.parser")

    titre = soupe.find("h1")
    if titre is not None and titre.small is not None:
        titre.small.extract()
    marche = ""
    if titre is not None:
        marche = titre.get_text(" ", strip=True)

    texte_page = soupe.get_text(" ", strip=True)
    trouve = re.search(r"semaine \d+ du (\d{2}-\d{2}-\d{4})", texte_page)
    if trouve is None:
        return []
    date_debut = datetime.strptime(trouve.group(1), "%d-%m-%Y").date().isoformat()

    entete = soupe.find("th", class_="thcot")
    texte_entete = ""
    if entete is not None:
        texte_entete = entete.get_text(" ", strip=True)
    taxe = None
    if "TTC" in texte_entete:
        taxe = "TTC"
    elif "HT" in texte_entete:
        taxe = "HT"
    unite_page = None
    unite = re.search(r"€\s*(?:HT|TTC)\s+(?:les|le|la|l')\s*([^*]+)", texte_entete)
    if unite is not None:
        unite_page = " ".join(unite.group(1).split())

    lignes = []
    for cellule in soupe.find_all("td", class_="tdcotl"):
        cases = cellule.find_parent("tr").find_all("td")
        if len(cases) < 5:
            continue
        lignes.append({
            "date_debut": date_debut,
            "code_marche": CODE_MARCHE,
            "marche": marche,
            "stade": "Détail GMS",
            "taxe": taxe,
            "unite_page": unite_page,
            "libelle_brut": cellule.get_text(" ", strip=True),
            "prix_moyen": en_nombre(cases[1].get_text()),
            "variation": cases[2].get_text(strip=True),
            "prix_min": en_nombre(cases[3].get_text()),
            "prix_max": en_nombre(cases[4].get_text()),
            "date_demandee": date_site,
            "date_recuperation": date.today().isoformat(),
        })
    return lignes


os.makedirs("data/raw", exist_ok=True)
os.makedirs("data/clean", exist_ok=True)

toutes_les_lignes = []
jour = DEBUT
while jour <= FIN:
    date_site = jour.strftime("%d-%m-%y")
    try:
        html = telecharger(date_site)
        lignes = lire_page(html, date_site)
        print(date_site, ":", len(lignes), "prix")
        toutes_les_lignes = toutes_les_lignes + lignes
    except requests.RequestException as erreur:
        print(date_site, ": erreur, à relancer", erreur)
    jour = jour + timedelta(days=7)

brut = pd.DataFrame(toutes_les_lignes, columns=COLONNES)
brut = brut.drop_duplicates(subset=["date_debut", "code_marche", "libelle_brut"])
brut.to_csv("data/raw/gms_poisson_brut.csv", index=False, encoding="utf-8")

propre = nettoyer(brut)
propre.to_csv("data/clean/gms_poisson.csv", index=False, encoding="utf-8")

print()
print("Semaines récupérées :", propre["date_debut"].nunique())
print("Du", propre["date_debut"].min().date(), "au", propre["date_debut"].max().date())
print("Lignes de prix :", len(propre))
