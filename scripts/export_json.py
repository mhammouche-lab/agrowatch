"""
Exporte les prix collectés au format JSON (demande du prof).

Lancer depuis le dossier du projet, en donnant le CSV brut à exporter :
    python -m scripts.export_json data/raw/gms_fruits_brut.csv

Fichier créé (jamais envoyé sur GitHub) : data/clean/gms_fruits.json
Marche avec tous les CSV bruts du projet : fruits, légumes, bio, grossistes.
On part du CSV brut, car la colonne « variation » n'est pas dans la table propre.
"""

import json
import os
import sys

import pandas as pd

from common.nettoyage import nettoyer

CLE = ["date_debut", "code_marche", "libelle_brut"]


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
    propre = nettoyer(brut)  # garde l'ordre des lignes : on peut reprendre la variation du brut
    propre["variation"] = brut["variation"]

    prix = []
    for ligne in propre.to_dict("records"):
        prix.append({
            "nom": ligne["libelle_brut"],
            "produit": ou_rien(ligne["produit"]),
            "variete": ou_rien(ligne["variete"]),
            "date": ligne["date_debut"].strftime("%Y-%m-%d"),
            "prix": ou_rien(ligne["prix_moyen"]),
            "variation": lire_variation(ligne["variation"]),
            "min": ou_rien(ligne["prix_min"]),
            "max": ou_rien(ligne["prix_max"]),
            "unite": ligne["unite"],
            "taxe": ou_rien(ligne["taxe"]),
            "prix_ttc_kg": ou_rien(ligne["prix_ttc_kg"]),
            "bio": bool(ligne["bio"]),
            "origine": ligne["origine"],
            "provenance": ou_rien(ligne["provenance"]),
            "conditionnement": ou_rien(ligne["conditionnement"]),
            "stade": ou_rien(ligne["stade"]),
            "marche": ligne["marche"],
            "code_marche": int(ligne["code_marche"]),
            "source": ligne["source"],
        })
    return prix


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Utilisation : python -m scripts.export_json data/raw/gms_fruits_brut.csv")

    prix = preparer(pd.read_csv(sys.argv[1]))
    nom = os.path.splitext(os.path.basename(sys.argv[1]))[0].replace("_brut", "")
    sortie = os.path.join("data", "clean", f"{nom}.json")
    os.makedirs(os.path.dirname(sortie), exist_ok=True)
    with open(sortie, "w", encoding="utf-8") as f:
        # allow_nan=False : refuse d'écrire NaN, qui n'est pas du JSON valide
        json.dump(prix, f, ensure_ascii=False, indent=2, allow_nan=False)
    print(f"{len(prix)} prix enregistrés dans {sortie}")
