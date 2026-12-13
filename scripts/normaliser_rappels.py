"""
Normalise les rappels (personne 5, livrable de la semaine 2).

Lit data/clean/rappels.csv (créé par  python scripts/api_rappels.py) et ajoute deux colonnes :
    - type_risque : 7 grandes familles de risque (Pesticides, Bactéries et virus, …)
    - famille     : le type de produit (Salades et herbes, Agrumes, …), par mots-clés
Les règles sont dans api/categories.py.

Le fichier est réécrit au même endroit. Les colonnes de common/schema.md ne changent
pas : common/base.py ignore simplement les deux nouvelles colonnes.

Lancer depuis le dossier du projet :
    python scripts/normaliser_rappels.py
"""

import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.categories import ajouter_categories  # noqa: E402
from api.calculs import FICHIER_RAPPELS  # noqa: E402


def main():
    if not os.path.exists(FICHIER_RAPPELS):
        print("Fichier absent : lancez d'abord  python scripts/api_rappels.py")
        return

    df = pd.read_csv(FICHIER_RAPPELS, encoding="utf-8-sig", dtype=str).fillna("")
    # On recalcule toujours, au cas où les règles de api/categories.py ont changé
    df = df.drop(columns=["type_risque", "famille"], errors="ignore")
    df = ajouter_categories(df)
    df.to_csv(FICHIER_RAPPELS, index=False, encoding="utf-8-sig")

    print(f"{len(df)} rappels normalisés dans {FICHIER_RAPPELS}\n")
    print("Types de risque :")
    print(df["type_risque"].value_counts().to_string(), "\n")
    print("Familles de produits :")
    print(df["famille"].value_counts().to_string())


if __name__ == "__main__":
    main()
