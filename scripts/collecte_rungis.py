import os
import sys
import time
from datetime import date, datetime, timedelta

import pandas as pd
import requests
from bs4 import BeautifulSoup

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.nettoyage import nettoyer

url = "https://rnm.franceagrimer.fr/prix"
headers = {"User-Agent": "AgroWatch - projet etudiant Eugenia School " + os.environ.get("AGROWATCH_CONTACT", "")}
code_marche = 123
colonnes = ["date_debut", "code_marche", "marche", "stade", "taxe", "unite_page", "libelle_brut",
            "prix_moyen", "variation", "prix_min", "prix_max", "date_demandee", "date_recuperation"]


def en_nombre(texte):
    texte = texte.strip().replace(",", ".")
    if texte == "" or texte == "=":
        return None
    try:
        return float(texte)
    except ValueError:
        return None


def telecharger(date_site):
    fichier = "data/cache_html/" + str(code_marche) + "_" + date_site + ".html"
    if os.path.exists(fichier):
        with open(fichier, encoding="utf-8") as f:
            return f.read()

    response = requests.post(url, data={"MARCHE": code_marche, "DATE": date_site}, headers=headers, timeout=30)
    response.raise_for_status()
    response.encoding = "utf-8"
    with open(fichier, "w", encoding="utf-8") as f:
        f.write(response.text)
    time.sleep(3)
    return response.text


os.makedirs("data/cache_html", exist_ok=True)
os.makedirs("data/raw", exist_ok=True)
os.makedirs("data/clean", exist_ok=True)

prix = []
dates_ok = 0
dates_ecartees = 0
jour = date(2015, 1, 7)

while jour <= date.today():
    date_site = jour.strftime("%d-%m-%y")
    soup = BeautifulSoup(telecharger(date_site), "html.parser")

    titre = soup.select_one("h2")
    entete = soup.select_one("th.thcot")
    garder = False
    if titre and entete and "marché du" in titre.text:
        texte_date = titre.text.split("du")[1].split()[0][:10]
        date_debut = datetime.strptime(texte_date, "%d-%m-%Y").date()
        texte_entete = entete.text.replace("*", "")
        if date_debut == jour and "HT" in texte_entete and texte_entete.strip().endswith("le kg"):
            garder = True

    if garder:
        nom = soup.select_one("h1")
        if nom.small:
            nom.small.extract()
        marche = nom.text.strip()

        for ligne in soup.select("tr"):
            cases = ligne.select("td")
            if ligne.select_one("td.tdcotl") and len(cases) >= 5:
                prix.append({
                    "date_debut": date_debut.isoformat(),
                    "code_marche": code_marche,
                    "marche": marche,
                    "stade": "Grossistes",
                    "taxe": "HT",
                    "unite_page": "kg",
                    "libelle_brut": cases[0].text.strip(),
                    "prix_moyen": en_nombre(cases[1].text),
                    "variation": cases[2].text.strip(),
                    "prix_min": en_nombre(cases[3].text),
                    "prix_max": en_nombre(cases[4].text),
                    "date_demandee": date_site,
                    "date_recuperation": date.today().isoformat(),
                })
        dates_ok = dates_ok + 1
        print(date_site, ": ok")
    else:
        dates_ecartees = dates_ecartees + 1
        print(date_site, ": pas de prix pour ce mercredi")

    jour = jour + timedelta(days=7)

brut = pd.DataFrame(prix, columns=colonnes)
brut = brut.drop_duplicates(subset=["date_debut", "code_marche", "libelle_brut"])
brut.to_csv("data/raw/rungis_simple_brut.csv", index=False, encoding="utf-8")

propre = nettoyer(brut)
propre.to_csv("data/clean/rungis_simple.csv", index=False, encoding="utf-8")

print()
print("Mercredis gardés :", dates_ok, "| écartés :", dates_ecartees)
print("Lignes de prix :", len(propre))
