"""
Personne 2 : collecte de l'historique des prix des légumes en grande surface (marché 2502).

Lancer depuis le dossier du projet :
    python scripts/collecte_gms_legumes.py --test   # 3 semaines seulement, pour vérifier
    python scripts/collecte_gms_legumes.py          # tout l'historique depuis janvier 2015

Environ 620 pages (une par semaine depuis janvier 2015), 3 secondes de pause entre
chaque page : compter 40 minutes environ. Si le script s'arrête, il suffit de le
relancer : les pages déjà téléchargées sont relues depuis data/cache_html/.

Fichiers créés (jamais envoyés sur GitHub, voir .gitignore) :
    data/raw/gms_legumes_brut.csv   tableau brut du scraper
    data/clean/gms_legumes.csv      tableau propre (format de common/schema.md)

Ensuite, pour mettre les légumes dans la base commune :
    python common/base.py
"""

import argparse
import os
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.nettoyage import nettoyer
from common.scraper_rnm import DOSSIER_CACHE, recuperer_historique
from update_weekly import pages_pas_encore_publiees

CODE_MARCHE = 2502
DEBUT = "2015-01-05"  # un lundi : le site affiche des semaines du lundi au dimanche


def dernier_lundi():
    aujourd_hui = date.today()
    return aujourd_hui - timedelta(days=aujourd_hui.weekday())


def main():
    parser = argparse.ArgumentParser(description="Collecte des prix des légumes en grande surface (RNM 2502)")
    parser.add_argument("--test", action="store_true",
                        help="récupérer seulement les 3 dernières semaines, pour vérifier")
    args = parser.parse_args()

    fin = dernier_lundi()
    debut = (fin - timedelta(weeks=2)).isoformat() if args.test else DEBUT
    suffixe = "_test" if args.test else ""

    os.makedirs("data/raw", exist_ok=True)
    os.makedirs("data/clean", exist_ok=True)

    brut = recuperer_historique(CODE_MARCHE, debut, fin.isoformat())

    # Quand une semaine n'a pas de prix, le site renvoie sans prévenir une semaine plus ancienne.
    # - Semaine récente (moins de 15 jours) : elle n'est pas encore publiée. Le scraper a gardé la
    #   vieille page dans le cache sous la nouvelle date : on l'efface pour la redemander plus tard.
    # - Semaine ancienne : c'est un trou de l'historique (Covid en 2020, semaine de Noël). Elle ne
    #   viendra jamais, on garde la page en cache pour ne pas la retélécharger. Les lignes en double
    #   qu'elle apporte sont retirées par nettoyer() (même clé date_debut + marché + libellé).
    semaines = [date.fromisoformat(debut) + timedelta(weeks=i)
                for i in range((fin - date.fromisoformat(debut)).days // 7 + 1)]
    trous = []
    for jour in pages_pas_encore_publiees(brut, semaines):
        if (fin - jour).days >= 15:
            trous.append(jour)
            continue
        fichier_cache = os.path.join(DOSSIER_CACHE, f"{CODE_MARCHE}_{jour.strftime('%d-%m-%y')}.html")
        if os.path.exists(fichier_cache):
            os.remove(fichier_cache)
            print(f"Semaine du {jour} pas encore publiée : page retirée du cache, à redemander plus tard")
    if trous:
        print(f"Semaines sans prix dans l'historique (Covid, Noël...) : {len(trous)}, "
              f"par exemple {', '.join(str(j) for j in trous[:3])}")

    if brut.empty:
        print("Aucun prix récupéré : vérifier la connexion ou le code du marché.")
        sys.exit(1)
    brut.to_csv(f"data/raw/gms_legumes_brut{suffixe}.csv", index=False, encoding="utf-8")

    propre = nettoyer(brut)
    propre.to_csv(f"data/clean/gms_legumes{suffixe}.csv", index=False, encoding="utf-8")

    # Petit bilan pour vérifier que tout s'est bien passé
    print()
    print(f"Semaines récupérées : {propre['date_debut'].nunique()}")
    print(f"Du {propre['date_debut'].min().date()} au {propre['date_debut'].max().date()}")
    print(f"Lignes de prix : {len(propre)} (dont {propre['prix_ttc_kg'].notna().sum()} au kg)")
    print(f"Légumes différents : {propre['produit'].nunique()}")
    print(f"Provenance inconnue : {(propre['origine'] == 'inconnue').sum()} lignes")
    if args.test:
        print("\nTest terminé (fichier data/clean/gms_legumes_test.csv). "
              "Si tout est bon, relancer sans --test pour l'historique complet.")


if __name__ == "__main__":
    main()
