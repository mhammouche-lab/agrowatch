import csv
import time
from datetime import date
from pathlib import Path

import requests

URL_API = "https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/rappelconso-v2-gtin-espaces/records"
FILTRE = 'categorie_produit="alimentation" AND sous_categorie_produit="fruits et légumes"'
PAR_PAGE = 100
FICHIER_SORTIE = Path(__file__).resolve().parent.parent / "data" / "clean" / "rappels.csv"
AUJOURD_HUI = date.today().isoformat()


def appeler_api(offset):
    parametres = {
        "where": FILTRE,
        "order_by": "date_publication DESC",
        "limit": PAR_PAGE,
        "offset": offset,
    }
    reponse = requests.get(URL_API, params=parametres, timeout=30)
    reponse.raise_for_status()
    return reponse.json()


def propre(valeur):
    if valeur is None:
        return ""
    return str(valeur).replace("¤", " ").replace("|", " ; ").strip()


def nettoyer(rappel):
    images = propre(rappel.get("liens_vers_les_images")).split()
    image = ""
    if len(images) > 0:
        image = images[0]
    return {
        "date_publication": propre(rappel.get("date_publication"))[:10],
        "categorie": propre(rappel.get("categorie_produit")),
        "sous_categorie": propre(rappel.get("sous_categorie_produit")),
        "produit": propre(rappel.get("libelle")),
        "marque": propre(rappel.get("marque_produit")),
        "motif": propre(rappel.get("motif_rappel")),
        "risque": propre(rappel.get("risques_encourus")),
        "gtin": propre(rappel.get("gtin")),
        "lien_fiche": propre(rappel.get("lien_vers_la_fiche_rappel")),
        "source": "RappelConso V2 - DGCCRF",
        "date_recuperation": AUJOURD_HUI,
        "id_fiche": rappel.get("numero_fiche", ""),
        "zone_vente": propre(rappel.get("zone_geographique_de_vente")),
        "distributeurs": propre(rappel.get("distributeurs")),
        "conduite_a_tenir": propre(rappel.get("conduites_a_tenir_par_le_consommateur")),
        "image": image,
    }


def main():
    premiere = appeler_api(0)
    total = premiere["total_count"]
    print(total, "rappels trouvés")

    rappels = premiere["results"]
    for offset in range(PAR_PAGE, total, PAR_PAGE):
        time.sleep(0.5)
        print("Lignes", offset, "à", offset + PAR_PAGE)
        rappels = rappels + appeler_api(offset)["results"]

    lignes = []
    for rappel in rappels:
        lignes.append(nettoyer(rappel))

    FICHIER_SORTIE.parent.mkdir(parents=True, exist_ok=True)
    with open(FICHIER_SORTIE, "w", newline="", encoding="utf-8-sig") as fichier:
        ecrivain = csv.DictWriter(fichier, fieldnames=lignes[0].keys())
        ecrivain.writeheader()
        ecrivain.writerows(lignes)
    print(len(lignes), "rappels enregistrés dans", FICHIER_SORTIE)


if __name__ == "__main__":
    main()
