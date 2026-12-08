"""
Exporte les prix collectés au format JSON (demande du prof), avec les noms en anglais.

Lancer depuis le dossier du projet, en donnant un ou plusieurs CSV bruts :
    python -m scripts.export_json data/raw/gms_fruits_brut.csv
    python -m scripts.export_json data/raw/*.csv

Fichier créé (jamais envoyé sur GitHub) :
    un seul CSV     -> data/clean/<nom du CSV>.json
    plusieurs CSV   -> data/clean/agrowatch.json (toutes les données réunies)

On part du CSV brut, car la colonne « variation » n'est pas dans la table propre.
La liste des champs est expliquée dans docs/tableau_donnees.md.
"""

import glob
import json
import os
import sys

import pandas as pd

from common.nettoyage import nettoyer

CLE = ["date_debut", "code_marche", "libelle_brut"]

# Catégorie de chaque marché. Les marchés qui ne sont pas ici sont des fruits et légumes.
CATEGORIES = {
    "meat": {2501, 3029, 153, 156, 157, 158, 159, 162, 168},
    "fish": {2500, 121, 502, 503, 504, 505},
    "dairy_eggs": {2504, 3028, 155, 1458, 3017},
    "flowers": {122},
}

# Marchés où tout est bio, même si le libellé ne dit pas « biologique »
MARCHES_BIO = {3026, 3027, 3028, 3029, 3002, 201, 513, 26}


def categorie(code_marche):
    for nom, codes in CATEGORIES.items():
        if code_marche in codes:
            return nom
    return "fruits_vegetables"


def lire_variation(texte):
    """ "+0.17" -> 0.17, "=" -> 0.0 (prix inchangé), vide -> None """
    if pd.isna(texte) or str(texte).strip() == "":
        return None
    texte = str(texte).strip()
    if texte == "=":
        return 0.0
    try:
        return float(texte.replace(",", "."))
    except ValueError:
        return None


def ou_rien(valeur):
    """Une case vide devient None (null dans le JSON), jamais 0."""
    return None if pd.isna(valeur) or valeur == "" else valeur


def preparer(brut):
    """Transforme le tableau brut en liste de dictionnaires, un par prix."""
    brut = brut.drop_duplicates(subset=CLE).reset_index(drop=True)
    propre = nettoyer(brut)
    # nettoyer() garde les numéros de ligne : pandas remet chaque variation sur la bonne ligne
    propre["variation"] = brut["variation"]

    prix = []
    for ligne in propre.to_dict("records"):
        code = int(ligne["code_marche"])
        prix.append({
            "product_label": ligne["libelle_brut"],
            "product_name": ou_rien(ligne["produit"]),
            "variety": ou_rien(ligne["variete"]),
            "category": categorie(code),
            "date": ligne["date_debut"].strftime("%Y-%m-%d"),
            "price": ou_rien(ligne["prix_moyen"]),
            "price_change": lire_variation(ligne["variation"]),
            "price_min": ou_rien(ligne["prix_min"]),
            "price_max": ou_rien(ligne["prix_max"]),
            "unit": ligne["unite"],
            "tax": ou_rien(ligne["taxe"]),
            "price_per_kg": ou_rien(ligne["prix_ttc_kg"]),
            "is_organic": bool(ligne["bio"]) or code in MARCHES_BIO,
            "origin": ligne["origine"],
            "origin_detail": ou_rien(ligne["provenance"]),
            "packaging": ou_rien(ligne["conditionnement"]),
            "market_stage": ou_rien(ligne["stade"]),
            "market_name": ligne["marche"],
            "market_id": code,
            "source": ligne["source"],
        })
    return prix


if __name__ == "__main__":
    # PowerShell ne remplace pas data/raw/*.csv par la liste des fichiers : glob le fait
    fichiers = sorted({f for motif in sys.argv[1:] for f in glob.glob(motif)})
    if not fichiers:
        sys.exit("Utilisation : python -m scripts.export_json data/raw/gms_fruits_brut.csv")

    prix = preparer(pd.concat([pd.read_csv(f) for f in fichiers], ignore_index=True))
    nom = "agrowatch" if len(fichiers) > 1 else os.path.splitext(os.path.basename(fichiers[0]))[0].replace("_brut", "")
    sortie = os.path.join("data", "clean", f"{nom}.json")
    os.makedirs(os.path.dirname(sortie), exist_ok=True)
    with open(sortie, "w", encoding="utf-8") as f:
        # allow_nan=False : refuse d'écrire NaN, qui n'est pas du JSON valide
        json.dump(prix, f, ensure_ascii=False, indent=2, allow_nan=False)
    print(f"{len(prix)} prix enregistrés dans {sortie}")
