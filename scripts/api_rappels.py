"""
Personne 5 - Rappels "Fruits et légumes" via l'API officielle RappelConso.

Source : RappelConso V2, DGCCRF / Ministères économiques et financiers,
jeu "rappelconso-v2-gtin-espaces" sur data.economie.gouv.fr (Licence Ouverte 2.0).
API : https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/rappelconso-v2-gtin-espaces/records

Installation :  pip install requests
Lancer depuis la racine du projet :  python scripts/api_rappels.py
Résultat : data/clean/rappels.csv
"""

import csv
import time
from datetime import date
from pathlib import Path

import requests

# 1. Réglages
URL_API = ("https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/"
           "rappelconso-v2-gtin-espaces/records")

# Le filtre, écrit dans le langage de l'API (ODSQL).
# Les valeurs sont en minuscules dans l'API.
FILTRE = 'categorie_produit="alimentation" AND sous_categorie_produit="fruits et légumes"'

PAR_PAGE = 100   # l'API renvoie 100 lignes maximum par appel
PAUSE = 0.5      # petite pause entre deux appels, par politesse

FICHIER_SORTIE = Path(__file__).resolve().parent.parent / "data" / "clean" / "rappels.csv"
AUJOURD_HUI = date.today().isoformat()


# 2. Demander une "page" de résultats à l'API
def appeler_api(offset):
    """offset = combien de lignes on saute (0, puis 100, puis 200...)."""
    parametres = {
        "where": FILTRE,
        "order_by": "date_publication DESC",   # les plus récents d'abord
        "limit": PAR_PAGE,
        "offset": offset,
    }
    reponse = requests.get(URL_API, params=parametres, timeout=30)
    reponse.raise_for_status()      # stoppe le script si l'API renvoie une erreur
    return reponse.json()           # la réponse est du JSON -> dictionnaire Python


# 3. Garder seulement les informations utiles d'un rappel
def nettoyer(rappel):
    def propre(valeur):
        # certaines cases sont vides (None) ; "¤" et "|" séparent plusieurs valeurs
        if valeur is None:
            return ""
        return str(valeur).replace("¤", " ").replace("|", " ; ").strip()

    images = propre(rappel.get("liens_vers_les_images")).split()
    # Les 11 premières colonnes sont celles de common/schema.md (partie 3),
    # pour que  python common/base.py  puisse charger le fichier dans la base.
    # Les colonnes suivantes sont des informations en plus pour le dashboard et l'API.
    return {
        "date_publication": propre(rappel.get("date_publication"))[:10],   # AAAA-MM-JJ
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
        # --- en plus ---
        "id_fiche": rappel.get("numero_fiche", ""),
        "zone_vente": propre(rappel.get("zone_geographique_de_vente")),
        "distributeurs": propre(rappel.get("distributeurs")),
        "conduite_a_tenir": propre(rappel.get("conduites_a_tenir_par_le_consommateur")),
        "image": images[0] if images else "",
    }


# 4. Programme principal : on demande les pages une par une
def main():
    premiere = appeler_api(offset=0)
    total = premiere["total_count"]          # nombre total de rappels trouvés
    print(f"{total} rappels trouvés")

    rappels = premiere["results"]
    for offset in range(PAR_PAGE, total, PAR_PAGE):   # 100, 200, 300...
        time.sleep(PAUSE)
        print(f"Lignes {offset} à {offset + PAR_PAGE}")
        rappels.extend(appeler_api(offset)["results"])

    lignes = [nettoyer(r) for r in rappels]

    # utf-8-sig pour qu'Excel affiche bien les accents
    FICHIER_SORTIE.parent.mkdir(parents=True, exist_ok=True)
    with open(FICHIER_SORTIE, "w", newline="", encoding="utf-8-sig") as f:
        ecrivain = csv.DictWriter(f, fieldnames=lignes[0].keys())
        ecrivain.writeheader()
        ecrivain.writerows(lignes)
    print(f"{len(lignes)} rappels enregistrés dans {FICHIER_SORTIE}")
    print("Étape suivante (catégories propres) :  python scripts/normaliser_rappels.py")


if __name__ == "__main__":
    main()
