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
code_marche = 2500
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
jour = date(2015, 1, 7)

while jour <= date.today():
    date_site = jour.strftime("%d-%m-%y")
    soup = BeautifulSoup(telecharger(date_site), "html.parser")

    semaine = soup.select_one("h2")
    entete = soup.select_one("th.thcot")
    if semaine and entete and "semaine" in semaine.text:
        date_debut = datetime.strptime(semaine.text.split()[3], "%d-%m-%Y").date().isoformat()

        titre = soup.select_one("h1")
        if titre.small:
            titre.small.extract()
        marche = titre.text.strip()

        texte_entete = entete.text.replace("*", "")
        if "TTC" in texte_entete:
            taxe = "TTC"
        else:
            taxe = "HT"
        unite_page = " ".join(texte_entete.split(taxe)[1].split()[1:])

        for ligne in soup.select("tr"):
            cases = ligne.select("td")
            if ligne.select_one("td.tdcotl") and len(cases) >= 5:
                prix.append({
                    "date_debut": date_debut,
                    "code_marche": code_marche,
                    "marche": marche,
                    "stade": "Détail GMS",
                    "taxe": taxe,
                    "unite_page": unite_page,
                    "libelle_brut": cases[0].text.strip(),
                    "prix_moyen": en_nombre(cases[1].text),
                    "variation": cases[2].text.strip(),
                    "prix_min": en_nombre(cases[3].text),
                    "prix_max": en_nombre(cases[4].text),
                    "date_demandee": date_site,
                    "date_recuperation": date.today().isoformat(),
                })
        print(date_site, ":", date_debut)
    else:
        print(date_site, ": pas de prix")

    jour = jour + timedelta(days=7)

brut = pd.DataFrame(prix, columns=colonnes)
brut = brut.drop_duplicates(subset=["date_debut", "code_marche", "libelle_brut"])
brut.to_csv("data/raw/gms_poisson_brut.csv", index=False, encoding="utf-8")

propre = nettoyer(brut)
propre.to_csv("data/clean/gms_poisson.csv", index=False, encoding="utf-8")

print("Semaines :", propre["date_debut"].nunique())
print("Du", propre["date_debut"].min().date(), "au", propre["date_debut"].max().date())
print("Prix :", len(propre))
