"""
Personne 3 : scraping des prix en magasins spécialisés bio.

Marchés RNM :
    3026 = Fruits magasins spécialisés bio   (€ TTC le kg, depuis mars 2022)
    3027 = Légumes magasins spécialisés bio  (€ TTC le kg, depuis mars 2022)

Avant de lancer, donner son adresse de contact (voir README) :
    export AGROWATCH_CONTACT="prenom.nom@ecole.fr"        # Mac / Linux
    $env:AGROWATCH_CONTACT = "prenom.nom@ecole.fr"        # Windows (PowerShell)

Lancer depuis le dossier du projet :
    python scraping/bio_magasins.py --test        # 3 semaines seulement, pour vérifier
    python scraping/bio_magasins.py               # tout l'historique (long : ~2 x 250 pages x 3 s)

Sorties :
    data/raw/bio_magasins.csv
    data/clean/bio_magasins.csv

Grâce au cache (data/cache_html/), si le script s'arrête, on le relance
et il reprend sans retélécharger les pages déjà récupérées.
"""

import argparse
import os
import sys
from datetime import date, timedelta

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.nettoyage import nettoyer
from common.scraper_rnm import CONTACT, recuperer_historique

MARCHES_BIO = {3026: "fruits", 3027: "légumes"}

# Premier lundi de mars 2022 (on évite les dimanches : le site renverrait une autre date)
DEBUT = "2022-03-07"


def dernier_lundi():
    aujourd_hui = date.today()
    return (aujourd_hui - timedelta(days=aujourd_hui.weekday())).isoformat()


def nettoyer_bio(brut):
    """nettoyer() commun, plus une règle propre aux magasins bio.

    Dans un magasin spécialisé bio, tous les produits sont bio, même si le
    libellé ne contient pas le mot « biologique ». On force donc bio=True
    pour le stade « Détail magasins bio ».
    """
    propre = nettoyer(brut)
    est_magasin_bio = propre["stade"] == "Détail magasins bio"
    nb_corriges = int((est_magasin_bio & ~propre["bio"]).sum())
    propre.loc[est_magasin_bio, "bio"] = True
    if nb_corriges:
        print(f"{nb_corriges} lignes de magasins bio sans le mot « biologique » : bio forcé à True")
    return propre


def verifier(propre):
    """Quelques contrôles rapides à lire avant de partager le fichier."""
    print("\n--- Contrôles ---")
    print(f"Lignes : {len(propre)}")
    print(f"Semaines : {propre['date_debut'].nunique()} "
          f"({propre['date_debut'].min():%d/%m/%Y} -> {propre['date_debut'].max():%d/%m/%Y})")
    print("Taxe :", propre["taxe"].value_counts(dropna=False).to_dict())
    print("Unités :", propre["unite"].value_counts(dropna=False).to_dict())
    print("Origine :", propre["origine"].value_counts(dropna=False).to_dict())
    sans_produit = propre[propre["produit"] == ""]
    if len(sans_produit):
        print(f"ATTENTION : {len(sans_produit)} libellés sans produit reconnu, par exemple :")
        print(sans_produit["libelle_brut"].drop_duplicates().head(10).to_string(index=False))
    inconnue = propre[propre["origine"] == "inconnue"]["libelle_brut"].drop_duplicates()
    if len(inconnue):
        print(f"ATTENTION : {len(inconnue)} libellés à l'origine inconnue (à ajouter dans common/nettoyage.py ?) :")
        print(inconnue.head(10).to_string(index=False))


def main():
    parser = argparse.ArgumentParser(description="Scraping des magasins bio (RNM 3026 et 3027)")
    parser.add_argument("--test", action="store_true", help="seulement les 3 dernières semaines")
    parser.add_argument("--debut", default=DEBUT, help="AAAA-MM-JJ, un lundi de préférence")
    parser.add_argument("--fin", default=dernier_lundi(), help="AAAA-MM-JJ")
    args = parser.parse_args()

    if not CONTACT:
        print("Adresse de contact manquante. Lancez d'abord, par exemple :\n"
              '    export AGROWATCH_CONTACT="prenom.nom@ecole.fr"   (Mac)\n'
              '    $env:AGROWATCH_CONTACT = "prenom.nom@ecole.fr"   (Windows)')
        sys.exit(1)

    debut, fin = args.debut, args.fin
    if args.test:
        debut = (date.fromisoformat(fin) - timedelta(weeks=2)).isoformat()
    print(f"Période : {debut} -> {fin}")

    morceaux = []
    for code, nom in MARCHES_BIO.items():
        print(f"\n=== Marché {code} ({nom} magasins bio) ===")
        morceaux.append(recuperer_historique(code, debut, fin))
    brut = pd.concat(morceaux, ignore_index=True)

    os.makedirs("data/raw", exist_ok=True)
    os.makedirs("data/clean", exist_ok=True)
    suffixe = "_test" if args.test else ""
    brut.to_csv(f"data/raw/bio_magasins{suffixe}.csv", index=False)

    propre = nettoyer_bio(brut)
    propre.to_csv(f"data/clean/bio_magasins{suffixe}.csv", index=False)
    verifier(propre)
    print(f"\nFichiers écrits : data/raw/bio_magasins{suffixe}.csv et data/clean/bio_magasins{suffixe}.csv")


if __name__ == "__main__":
    main()
