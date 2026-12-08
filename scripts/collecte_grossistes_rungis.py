"""
Personne 2 : collecte des grossistes de viande et de poisson au MIN de Rungis.

Lancer depuis le dossier du projet :
    python scripts/collecte_grossistes_rungis.py --test     # 3 semaines par marché, pour vérifier
    python scripts/collecte_grossistes_rungis.py            # tout l'historique depuis janvier 2015
    python scripts/collecte_grossistes_rungis.py --marches 121 502   # seulement certains marchés

12 marchés x environ 620 semaines, 3 secondes de pause entre deux pages : compter 6 h 30
environ (à lancer la nuit). Si le script s'arrête, il suffit de le relancer : les pages déjà
téléchargées sont relues depuis data/cache_html/ sans nouvelle requête.

Une page par semaine : on demande chaque lundi. Les marchés de Rungis ne publient pas tous
le même jour (le vendredi pour les découpes, le jeudi pour la marée congelée...) : le site
renvoie alors le dernier jour publié avant le lundi demandé. On vérifie que ce jour tombe
dans les 6 jours avant la date demandée, sinon la page n'est pas gardée.

Fichiers créés (jamais envoyés sur GitHub, voir .gitignore) :
    data/raw/rungis_viande_brut.csv     data/clean/rungis_viande.csv
    data/raw/rungis_poisson_brut.csv    data/clean/rungis_poisson.csv
Le nettoyage se fait sur les pages déjà téléchargées : si common/nettoyage.py change,
relancer le script relit le cache en quelques secondes.
"""

import argparse
import os
import sys
from datetime import date, timedelta

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.nettoyage import nettoyer  # noqa: E402
from common.scraper_rnm import DOSSIER_CACHE, recuperer_historique  # noqa: E402
from update_weekly import pages_pas_encore_publiees  # noqa: E402

DEBUT = date(2015, 1, 5)  # un lundi

# Marchés de Rungis, stade grossistes (codes vérifiés sur rnm.franceagrimer.fr le 08/12/2026).
# Pas retenus : le gibier (165, plus publié depuis 2018) et le porc découpes quotidien (154),
# dont le 168 est la version hebdomadaire.
FAMILLES = {
    "viande": {
        162: "découpes de viande",
        157: "gros bovins",
        159: "ovins",
        168: "porc découpes (hebdo)",
        153: "produits tripiers",
        158: "veau",
        156: "volaille",
    },
    "poisson": {
        121: "marée",
        502: "marée filets",
        503: "marée congelée",
        504: "huîtres",
        505: "marée transformée",
    },
}


def lundis(debut, fin):
    return [debut + timedelta(weeks=i) for i in range((fin - debut).days // 7 + 1)]


def retirer_mauvaises_pages(code, brut, semaines, fin):
    """Garde seulement les pages dont la date affichée correspond à la semaine demandée.

    Semaine récente pas encore publiée : on efface la page du cache pour la redemander plus tard.
    Semaine ancienne sans page à elle (Noël, ou marché publié tous les 15 jours comme les produits
    tripiers 153 : le site renvoie la page de la semaine d'avant) : la page reste en cache, rien n'est perdu.
    Renvoie le brut sans ces pages, et le nombre de pages ignorées."""
    mauvaises = pages_pas_encore_publiees(brut, semaines)
    for jour in mauvaises:
        if (fin - jour).days < 15:
            fichier = os.path.join(DOSSIER_CACHE, f"{code}_{jour.strftime('%d-%m-%y')}.html")
            if os.path.exists(fichier):
                os.remove(fichier)
                print(f"{code} : semaine du {jour} pas encore publiée, page retirée du cache")
    textes = {j.strftime("%d-%m-%y") for j in mauvaises}
    return brut[~brut["date_demandee"].isin(textes)], len(mauvaises)


def collecter_famille(famille, codes, debut, fin, suffixe):
    morceaux, bilan = [], []
    semaines = lundis(debut, fin)
    for code in codes:
        print(f"\n=== {code} · Rungis {FAMILLES[famille][code]} ===")
        brut = recuperer_historique(code, debut.isoformat(), fin.isoformat())
        brut, sans_prix = retirer_mauvaises_pages(code, brut, semaines, fin)
        morceaux.append(brut)
        bilan.append({"code": code, "marché": FAMILLES[famille][code], "semaines": brut["date_debut"].nunique(),
                      "pages ignorées": sans_prix, "lignes": len(brut)})
    brut = pd.concat(morceaux, ignore_index=True)
    if brut.empty:
        print(f"{famille} : aucun prix récupéré.")
        return pd.DataFrame(bilan)
    brut.to_csv(f"data/raw/rungis_{famille}_brut{suffixe}.csv", index=False, encoding="utf-8")
    nettoyer(brut).to_csv(f"data/clean/rungis_{famille}{suffixe}.csv", index=False, encoding="utf-8")
    return pd.DataFrame(bilan)


def main():
    parser = argparse.ArgumentParser(description="Collecte des grossistes viande et poisson de Rungis")
    parser.add_argument("--test", action="store_true", help="seulement les 3 dernières semaines de chaque marché")
    parser.add_argument("--marches", type=int, nargs="+", help="seulement ces codes de marché")
    args = parser.parse_args()

    aujourd_hui = date.today()
    fin = aujourd_hui - timedelta(days=aujourd_hui.weekday())  # le lundi de cette semaine
    debut = fin - timedelta(weeks=2) if args.test else DEBUT
    suffixe = "_test" if args.test else ""
    os.makedirs("data/raw", exist_ok=True)
    os.makedirs("data/clean", exist_ok=True)

    bilans = []
    for famille, marches in FAMILLES.items():
        codes = [c for c in marches if not args.marches or c in args.marches]
        if codes:
            bilans.append(collecter_famille(famille, codes, debut, fin, suffixe))

    print("\nBilan :")
    print(pd.concat(bilans, ignore_index=True).to_string(index=False))
    print(f"\nFichiers : data/clean/rungis_viande{suffixe}.csv et data/clean/rungis_poisson{suffixe}.csv")


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    main()
