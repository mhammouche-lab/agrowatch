import os
import time
from datetime import date, timedelta

import pandas as pd
import requests
from bs4 import BeautifulSoup

from common.nettoyage import nettoyer

headers = {"User-Agent": "AgroWatch - projet etudiant Eugenia School " + os.environ.get("AGROWATCH_CONTACT", "")}
url = "https://rnm.franceagrimer.fr/prix"

os.makedirs("data/cache_html", exist_ok=True)
os.makedirs("data/raw", exist_ok=True)
os.makedirs("data/clean", exist_ok=True)


def nombre(texte):
    texte = texte.strip()
    if texte == "" or texte == "=":
        return None
    return float(texte)


prix = []
jour = date(2015, 1, 7)

while jour <= date.today():
    date_site = jour.strftime("%d-%m-%y")
    fichier = "data/cache_html/2500_" + date_site + ".html"

    if os.path.exists(fichier):
        html = open(fichier, encoding="utf-8").read()
    else:
        response = requests.post(url, data={"MARCHE": 2500, "DATE": date_site}, headers=headers)
        response.encoding = "utf-8"
        html = response.text
        if response.status_code == 200:
            open(fichier, "w", encoding="utf-8").write(html)
        time.sleep(3)

    soup = BeautifulSoup(html, "html.parser")
    semaine = soup.select_one("h2")
    entete = soup.select_one("th.thcot")

    if semaine and entete and "semaine" in semaine.text:
        jj, mm, aaaa = semaine.text.split()[3].split("-")
        date_debut = aaaa + "-" + mm + "-" + jj

        marche = soup.select_one("h1").text.replace("(cours Détail)", "").strip()

        texte_entete = entete.text.replace("*", "")
        if "TTC" in texte_entete:
            taxe = "TTC"
        else:
            taxe = "HT"
        unite = " ".join(texte_entete.split(taxe)[1].split()[1:])

        for ligne in soup.select("tr"):
            cases = ligne.select("td")
            if ligne.select_one("td.tdcotl") and len(cases) >= 5:
                prix.append({
                    "date_debut": date_debut,
                    "code_marche": 2500,
                    "marche": marche,
                    "stade": "Détail GMS",
                    "taxe": taxe,
                    "unite_page": unite,
                    "libelle_brut": cases[0].text.strip(),
                    "prix_moyen": nombre(cases[1].text),
                    "variation": cases[2].text.strip(),
                    "prix_min": nombre(cases[3].text),
                    "prix_max": nombre(cases[4].text),
                    "date_demandee": date_site,
                    "date_recuperation": str(date.today()),
                })
        print(date_site, "ok")
    else:
        print(date_site, "pas de prix")

    jour = jour + timedelta(days=7)

brut = pd.DataFrame(prix)
brut = brut.drop_duplicates(subset=["date_debut", "code_marche", "libelle_brut"])
brut.to_csv("data/raw/gms_poisson_brut.csv", index=False)

propre = nettoyer(brut)
propre.to_csv("data/clean/gms_poisson.csv", index=False)

print(len(propre), "prix récupérés")
