import os
import sys
import time
from datetime import date

import pandas as pd
import requests
from bs4 import BeautifulSoup

from common.nettoyage import nettoyer
from scripts.export_json import MARCHES_BIO

url = "https://rnm.franceagrimer.fr/prix"

headers = {
    "User-Agent": "AgroWatch - projet etudiant Eugenia School",
    "Content-Type": "application/x-www-form-urlencoded",
}

FICHIERS = {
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

MARCHES_MENSUELS = [155, 3017]

MARCHES_GMS = [2500, 2501, 2502, 2503, 2504]

MARCHES_MAGASINS_BIO = [3026, 3027, 3028, 3029]

CLE = ["date_debut", "code_marche", "libelle_brut"]

numero_mois = {
    "janvier": "01", "février": "02", "fevrier": "02", "mars": "03", "avril": "04", "mai": "05",
    "juin": "06", "juillet": "07", "août": "08", "aout": "08", "septembre": "09", "octobre": "10",
    "novembre": "11", "décembre": "12", "decembre": "12",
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
            sys.exit(1)
        if response.status_code == 200:
            response.encoding = "utf-8"
            return BeautifulSoup(response.text, "html.parser")
        print("erreur du site :", response.status_code)
    return None


def lister_dates(marche):
    soup = telecharger({"MARCHE_DATE": marche})
    if soup is None:
        return []

    jours = []
    for balise in soup.select("nobr"):
        morceaux = balise.text.strip().split("-")
        if len(morceaux) != 3:
            continue
        j, m, a = morceaux
        if not (j.isdigit() and m.isdigit() and a.isdigit()):
            continue
        if int(a) < 15 or int(a) >= 90:
            continue
        try:
            jours.append(date(2000 + int(a), int(m), int(j)))
        except ValueError:
            continue
    jours.sort()

    choisies = {}
    for jour in jours:
        if marche in MARCHES_MENSUELS:
            choisies[f"{jour.year}-{jour.month}"] = jour
        else:
            annee, semaine, jour_semaine = jour.isocalendar()
            cle = f"{annee}-{semaine}"
            if cle not in choisies:
                choisies[cle] = jour
            elif abs(jour.weekday() - 2) < abs(choisies[cle].weekday() - 2):
                choisies[cle] = jour
    return list(choisies.values())


def bonne_date(date_page, jour, marche):
    page = date.fromisoformat(date_page)
    if marche in MARCHES_MENSUELS:
        return page.year == jour.year and page.month == jour.month
    return page.isocalendar()[:2] == jour.isocalendar()[:2]


def lire_date(titre):
    mois = ""
    annee = ""
    for mot in titre.split():
        if len(mot) >= 10 and mot[2] == "-" and mot[5] == "-":
            return mot[6:10] + "-" + mot[3:5] + "-" + mot[0:2]
        if mot.lower() in numero_mois:
            mois = numero_mois[mot.lower()]
        if mot.isdigit() and len(mot) == 4:
            annee = mot
    if mois != "" and annee != "":
        return annee + "-" + mois + "-01"
    return ""


def nombre(texte):
    texte = texte.strip().replace(",", ".")
    if texte == "" or texte == "=":
        return None
    try:
        return float(texte)
    except ValueError:
        return None


def lire_unite(texte, taxe):
    texte = texte.replace("*", "").split(taxe)[1]
    mots = texte.split()
    if len(mots) > 0 and mots[0] in ["le", "la", "les"]:
        mots = mots[1:]
    unite = " ".join(mots)
    if unite.startswith("l'"):
        unite = unite[2:].strip()
    return unite


def lire_page(soup, marche, date_site):
    h1 = soup.select_one("h1")
    h2 = soup.select_one("h2")
    th = soup.select_one("th.thcot")
    if h1 is None or h2 is None or th is None:
        return []

    date_page = lire_date(h2.text)
    if date_page == "":
        return []

    if "TTC" in th.text:
        taxe = "TTC"
    elif "HT" in th.text:
        taxe = "HT"
    else:
        return []

    if marche in MARCHES_GMS:
        stade = "Détail GMS"
    elif marche in MARCHES_MAGASINS_BIO:
        stade = "Détail magasins bio"
    else:
        stade = "Grossistes"

    unite = lire_unite(th.text, taxe)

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
                "libelle_brut": cases[0].get_text(" ", strip=True),
                "prix_moyen": nombre(cases[1].text),
                "variation": cases[2].text.strip(),
                "prix_min": nombre(cases[3].text),
                "prix_max": nombre(cases[4].text),
                "date_demandee": date_site,
                "date_recuperation": aujourd_hui,
            })
    return lignes


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in FICHIERS:
        print("Utilisation : python -m scripts.collecter <nom> [--test]")
        print("Noms possibles :", ", ".join(FICHIERS))
        sys.exit(1)

    nom = sys.argv[1]
    test = "--test" in sys.argv

    os.makedirs("data/raw", exist_ok=True)
    os.makedirs("data/clean", exist_ok=True)

    fin = ""
    if test:
        fin = "_test"
    fichier_brut = f"data/raw/{nom}_brut{fin}.csv"
    fichier_propre = f"data/clean/{nom}{fin}.csv"

    prix = []
    deja_faites = set()
    problemes = []
    nb_pages = 0

    if os.path.exists(fichier_brut):
        ancien = pd.read_csv(fichier_brut, dtype={"date_demandee": str}, low_memory=False)
        prix = ancien.to_dict("records")
        for p in prix:
            deja_faites.add(str(p["code_marche"]) + " " + str(p["date_demandee"]))

    for marche in FICHIERS[nom]:
        jours = lister_dates(marche)
        if test:
            jours = jours[-3:]
        if jours == []:
            problemes.append(f"{marche} : pas de liste de dates")

        for jour in jours:
            date_site = jour.strftime("%d-%m-%y")
            if f"{marche} {date_site}" in deja_faites:
                continue

            soup = telecharger({"MARCHE": marche, "DATE": date_site})
            lignes = []
            if soup is not None:
                lignes = lire_page(soup, marche, date_site)
            if lignes != [] and not bonne_date(lignes[0]["date_debut"], jour, marche):
                problemes.append(f"{marche} {date_site} : le site a renvoyé le {lignes[0]['date_debut']}")
                lignes = []
            elif lignes == []:
                problemes.append(f"{marche} {date_site} : page vide")

            prix = prix + lignes
            nb_pages = nb_pages + 1
            print(nom, marche, date_site, len(lignes), "prix")

            if nb_pages % 50 == 0:
                pd.DataFrame(prix).to_csv(fichier_brut, index=False)

    if prix == []:
        print(nom, ": aucun prix")
        sys.exit(1)

    brut = pd.DataFrame(prix)
    brut = brut.drop_duplicates(subset=CLE)
    brut.to_csv(fichier_brut, index=False)

    propre = nettoyer(brut)
    propre.loc[propre["code_marche"].isin(MARCHES_BIO), "bio"] = True
    propre.to_csv(fichier_propre, index=False)

    print(nom, ":", len(propre), "prix")
    print("pages à refaire :", problemes)


if __name__ == "__main__":
    main()
