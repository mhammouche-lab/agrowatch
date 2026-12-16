import time
from datetime import date
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

from common.nettoyage import nettoyer

test = False

a_faire = ["test_3_marches"]

url = "https://rnm.franceagrimer.fr/prix"

headers = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AgroWatch projet etudiant Eugenia School",
    "Content-Type": "application/x-www-form-urlencoded",
}

marches = {
    "test_3_marches": [2500, 123, 3027],
    "gms_fruits": [2503],
    "gms_viande": [2501],
    "gms_legumes": [2502],
    "gms_lait_oeufs": [2504],
    "gms_poisson": [2500],
    "bio_magasins": [3026, 3027, 3028, 3029],
    "rungis": [123],
    "rungis_viande": [153, 156, 157, 158, 159, 162, 168],
    "rungis_poisson": [121, 502, 503, 504, 505],
    "grossistes_oeufs_laitiers_fleurs": [1458, 122, 155, 3017],
    "grossistes_fruits_legumes": [95, 97, 108, 30, 71, 52, 110, 31, 27, 66, 3002, 201, 513, 26],
}

marches_mensuels = [155, 3017]

numero_mois = {
    "janvier": "01", "février": "02", "mars": "03", "avril": "04", "mai": "05", "juin": "06",
    "juillet": "07", "août": "08", "septembre": "09", "octobre": "10", "novembre": "11", "décembre": "12",
}

aujourd_hui = str(date.today())


def telecharger(data):
    for essai in range(3):
        try:
            response = requests.post(url, headers=headers, data=data, timeout=30)
        except requests.RequestException:
            print("connexion coupée, nouvel essai dans 30 secondes")
            time.sleep(30)
            continue
        time.sleep(1)
        if response.status_code == 403 or response.status_code == 429:
            print("le site refuse, on arrête tout :", response.status_code)
            exit()
        if response.status_code == 200:
            response.encoding = "utf-8"
            return BeautifulSoup(response.text, "html.parser")
        print("erreur du site :", response.status_code)
    return None


def lister_dates(marche):
    soup = telecharger({"MARCHE_DATE": marche})
    if soup is None:
        return []

    dates = []
    for balise in soup.select("nobr"):
        j, m, a = balise.text.strip().split("-")
        if a >= "15" and a < "90":
            dates.append(f"20{a}-{m}-{j}")
    dates.sort()

    choisies = {}
    for d in dates:
        annee, semaine, jour = date.fromisoformat(d).isocalendar()
        if marche in marches_mensuels:
            choisies[d[:7]] = d
        elif f"{annee}-{semaine}" not in choisies or jour <= 3:
            choisies[f"{annee}-{semaine}"] = d
    return list(choisies.values())


def lire_date(titre):
    mois = ""
    annee = ""
    for mot in titre.split():
        if len(mot) >= 10 and mot[2] == "-" and mot[5] == "-":
            return mot[6:10] + "-" + mot[3:5] + "-" + mot[0:2]
        if mot in numero_mois:
            mois = numero_mois[mot]
        if mot.isdigit() and len(mot) == 4:
            annee = mot
    if mois != "" and annee != "":
        return annee + "-" + mois + "-01"
    return ""


def nombre(texte):
    texte = texte.strip().replace(",", ".")
    if texte == "" or texte == "=":
        return None
    return float(texte)


def lire_page(soup, marche, date_site):
    h1 = soup.select_one("h1")
    h2 = soup.select_one("h2")
    th = soup.select_one("th.thcot")
    if h1 is None or h2 is None or th is None:
        return []

    date_page = lire_date(h2.text)

    if "TTC" in th.text:
        taxe = "TTC"
    elif "HT" in th.text:
        taxe = "HT"
    else:
        return []
    if date_page == "":
        return []

    if "SPECIALISES BIO" in h1.text:
        stade = "Détail magasins bio"
    elif "cours Détail" in h1.text:
        stade = "Détail GMS"
    elif "cours Grossistes" in h1.text:
        stade = "Grossistes"
    else:
        return []

    mots = th.text.replace("*", "").split(taxe)[1].split()
    unite = " ".join(mots[1:])

    lignes = []
    for ligne in soup.select("tr"):
        cases = ligne.select("td")
        if len(cases) >= 5 and ligne.select_one("td.tdcotl"):
            lignes.append({
                "date_debut": date_page,
                "code_marche": marche,
                "marche": h1.text.split("(cours")[0].strip(),
                "stade": stade,
                "taxe": taxe,
                "unite_page": unite,
                "libelle_brut": cases[0].text.strip(),
                "prix_moyen": nombre(cases[1].text),
                "variation": cases[2].text.strip(),
                "prix_min": nombre(cases[3].text),
                "prix_max": nombre(cases[4].text),
                "date_demandee": date_site,
                "date_recuperation": aujourd_hui,
            })
    return lignes


for fichier in a_faire:
    fichier_brut = f"data/raw/perso_{fichier}_brut.csv"
    prix = []
    deja_faites = []
    problemes = []
    nb_pages = 0

    if Path(fichier_brut).exists():
        ancien = pd.read_csv(fichier_brut, low_memory=False)
        prix = ancien.to_dict("records")
        for p in prix:
            deja_faites.append(str(p["code_marche"]) + " " + p["date_demandee"])
        deja_faites = set(deja_faites)

    for marche in marches[fichier]:
        dates = lister_dates(marche)
        if test:
            dates = dates[-3:]
        if dates == []:
            problemes.append(f"{marche} : pas de liste de dates")

        for d in dates:
            date_site = d[8:10] + "-" + d[5:7] + "-" + d[2:4]
            if f"{marche} {date_site}" in deja_faites:
                continue

            soup = telecharger({"MARCHE": marche, "DATE": date_site})
            lignes = []
            if soup is not None:
                lignes = lire_page(soup, marche, date_site)
            if lignes == []:
                problemes.append(f"{marche} {date_site}")

            prix = prix + lignes
            nb_pages = nb_pages + 1
            print(fichier, marche, date_site, len(lignes), "prix")

            if nb_pages % 50 == 0:
                pd.DataFrame(prix).to_csv(fichier_brut, index=False)

    if prix == []:
        print(fichier, "aucun prix")
        continue

    brut = pd.DataFrame(prix)
    brut.to_csv(fichier_brut, index=False)

    brut = pd.read_csv(fichier_brut, low_memory=False)
    brut = brut.drop_duplicates(subset=["date_debut", "code_marche", "libelle_brut"])
    propre = nettoyer(brut)
    propre.loc[propre["marche"].str.contains("bio", case=False), "bio"] = True
    propre.to_csv(f"data/clean/perso_{fichier}.csv", index=False)

    print(fichier, len(propre), "prix")
    print("pages à refaire :", problemes)
