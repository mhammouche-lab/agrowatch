"""
Personne 3 : collecte de ses 5 marchés, en une seule commande.

    bio_magasins    : 3026 fruits bio, 3027 légumes bio, 3028 lait et œufs bio, 3029 viande bio
                      (magasins spécialisés bio, € TTC, depuis mars 2022)
    gms_lait_oeufs  : 2504 lait et œufs en grande surface (€ TTC, depuis 2015)

Ce script appelle simplement le script commun (scripts/collecter.py), pour que tout le
groupe utilise la même méthode : la liste des dates vient du site, une date par semaine,
et une page qui affiche une autre semaine que celle demandée est écartée.

Avant de lancer, donner son adresse de contact (voir README) :
    export AGROWATCH_CONTACT="prenom.nom@ecole.fr"        # Mac / Linux
    $env:AGROWATCH_CONTACT = "prenom.nom@ecole.fr"        # Windows (PowerShell)

Lancer depuis le dossier du projet :
    python -m scraping.bio_magasins --test    # 3 dates par marché, pour vérifier
    python -m scraping.bio_magasins           # tout l'historique, puis la vérification

Équivalent, fichier par fichier :
    python -m scripts.collecter bio_magasins
    python -m scripts.collecter gms_lait_oeufs
    python -m scripts.verifier bio_magasins
    python -m scripts.verifier gms_lait_oeufs
"""

import subprocess
import sys

from common.scraper_rnm import CONTACT

MES_FICHIERS = ["bio_magasins", "gms_lait_oeufs"]


def main():
    if not CONTACT:
        sys.exit("Adresse de contact manquante. Lancez d'abord, par exemple :\n"
                 '    export AGROWATCH_CONTACT="prenom.nom@ecole.fr"   (Mac)\n'
                 '    $env:AGROWATCH_CONTACT = "prenom.nom@ecole.fr"   (Windows)')
    options = ["--test"] if "--test" in sys.argv[1:] else []
    for nom in MES_FICHIERS:
        print(f"\n===== {nom} =====")
        subprocess.run([sys.executable, "-m", "scripts.collecter", nom, *options], check=True)
    if not options:
        for nom in MES_FICHIERS:
            print(f"\n===== Vérification de {nom} =====")
            subprocess.run([sys.executable, "-m", "scripts.verifier", nom])


if __name__ == "__main__":
    main()
