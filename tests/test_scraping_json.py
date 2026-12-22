"""
Test simple : on scrape une page du site et on la convertit directement en JSON.

Lancer depuis le dossier du projet :
    python -m tests.test_scraping_json
Le résultat est dans data/raw/test_scraping.json.
"""

import json
import os

import requests
from bs4 import BeautifulSoup

URL = "https://rnm.franceagrimer.fr/prix"
MARCHE = 2503       # les fruits en grande surface
DATE = "23-11-26"   # la semaine du 23 novembre 2026
FICHIER = "data/raw/test_scraping.json"


def nombre(texte):
    """ "2.47" devient 2.47 ; une case vide ou "=" devient None (null en JSON)."""
    texte = texte.strip()
    if texte == "" or texte == "=":
        return None
    return float(texte)


def main():
    # 1. On demande la page au site, comme le fait son formulaire
    headers = {"User-Agent": "AgroWatch - projet etudiant Eugenia School"}
    response = requests.post(URL, headers=headers, data={"MARCHE": MARCHE, "DATE": DATE}, timeout=30)
    assert response.status_code == 200, "le site ne répond pas"

    # 2. On lit la page avec BeautifulSoup
    response.encoding = "utf-8"
    soup = BeautifulSoup(response.text, "html.parser")
    semaine = soup.select_one("h2").text.strip()

    # 3. Une ligne du tableau = un prix
    prix = []
    for ligne in soup.select("tr"):
        cases = ligne.select("td")
        if len(cases) >= 5 and ligne.select_one("td.tdcotl"):
            prix.append({
                "product_label": cases[0].text.strip(),
                "week": semaine,
                "price": nombre(cases[1].text),
                "price_change": nombre(cases[2].text),
                "price_min": nombre(cases[3].text),
                "price_max": nombre(cases[4].text),
                "market_id": MARCHE,
            })

    # 4. On écrit le JSON
    os.makedirs("data/raw", exist_ok=True)
    with open(FICHIER, "w", encoding="utf-8") as f:
        json.dump(prix, f, ensure_ascii=False, indent=2)

    # 5. On relit le fichier et on vérifie
    with open(FICHIER, encoding="utf-8") as f:
        relu = json.load(f)
    assert "23-11-2026" in semaine, "le site a renvoyé une autre semaine"
    assert len(relu) > 0, "aucun prix trouvé"
    for p in relu:
        assert p["product_label"] != ""
        assert p["price"] is None or p["price"] > 0

    print(json.dumps(relu[0], ensure_ascii=False, indent=2))
    print(len(relu), "prix convertis en JSON :", FICHIER)
    print("Le test passe.")


if __name__ == "__main__":
    main()
