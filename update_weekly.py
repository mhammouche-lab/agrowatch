"""
Mise à jour automatique chaque semaine (personne 2).

Pour chaque fichier propre de data/clean/ déjà créé par sa collecte complète, le script :
    1. regarde la dernière semaine déjà collectée, marché par marché ;
    2. récupère seulement les semaines publiées depuis (même scraper que tout le monde,
       mêmes pauses de 3 secondes, même cache) ;
    3. nettoie ces nouvelles lignes avec nettoyer() et les ajoute au fichier, sans doublons ;
    4. reconstruit la base commune data/agrowatch.db (common/base.py).

Lancer depuis n'importe quel dossier :
    python update_weekly.py              # met tout à jour
    python update_weekly.py --simulation # montre ce qui serait téléchargé, sans rien télécharger
    python update_weekly.py --fichiers gms_legumes.csv rungis.csv   # seulement certains fichiers
    python update_weekly.py --sans-base  # ne reconstruit pas la base à la fin

Le lancer tout seul chaque semaine : voir docs/mise_a_jour.md.
Journal de chaque lancement : data/update_weekly.log (jamais envoyé sur GitHub).

Ce script ne fait jamais la collecte complète : un fichier absent est ignoré. Chacun lance
d'abord sa propre collecte (scripts/collecte_gms_fruits.py, scripts/collecte_gms_legumes.py...).
"""

import argparse
import logging
import os
import sys
from datetime import date, datetime, timedelta

import pandas as pd

DOSSIER_PROJET = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, DOSSIER_PROJET)

from common.base import construire_base  # noqa: E402
from common.nettoyage import nettoyer  # noqa: E402
from common.scraper_rnm import DOSSIER_CACHE, recuperer_historique  # noqa: E402

# Fichier propre -> marchés RNM qu'il contient (voir README, « Qui fait quoi »)
# Un fichier absent est ignoré : chacun lance d'abord sa collecte complète. Si votre fichier a un
# autre nom, changez-le ici (et prévenez la personne 2).
SOURCES = {
    # Détail
    "gms_fruits.csv": [2503],                       # personne 1
    "gms_viande.csv": [2501],                       # personne 1
    "gms_legumes.csv": [2502],                      # personne 2
    "bio_magasins.csv": [3026, 3027, 3028, 3029],   # personne 3 (fruits, légumes, lait-œufs, viande bio)
    "gms_lait_oeufs.csv": [2504],                   # personne 3
    "gms_poisson.csv": [2500],                      # personne 5
    # Grossistes
    "rungis.csv": [123],                            # personne 4
    "grossistes_fruits_legumes.csv": [95, 97, 108, 30, 71, 72, 52, 110, 31, 27, 66,
                                      3002, 201, 513, 26],  # personne 4 (autres villes et bio)
    "rungis_viande.csv": [162, 157, 159, 168, 153, 158, 156],  # personne 2
    "rungis_poisson.csv": [121, 502, 503, 504, 505],           # personne 2
    "grossistes_oeufs_laitiers_fleurs.csv": [1458, 155, 3017, 122],  # personne 1
}

# Marchés publiés une fois par mois : une page est bonne si elle est du même mois que la date demandée
MARCHES_MENSUELS = {155, 3017}

CLE = ["date_debut", "code_marche", "libelle_brut"]  # une ligne de prix unique (common/schema.md)
PAS_EN_JOURS = 7  # une page par semaine, comme les collectes complètes

DOSSIER_PROPRE = os.path.join("data", "clean")
DOSSIER_BRUT = os.path.join("data", "raw")
JOURNAL = os.path.join("data", "update_weekly.log")

log = logging.getLogger("update_weekly")


# ---------------------------------------------------------------------------
# Petites fonctions (sans réseau, testées dans tests/test_update_weekly.py)
# ---------------------------------------------------------------------------

def dates_a_demander(derniere_date, aujourd_hui, pas=PAS_EN_JOURS):
    """Les dates à demander au site : une par semaine après la dernière date déjà collectée."""
    dates = []
    jour = derniere_date + timedelta(days=pas)
    while jour <= aujourd_hui:
        dates.append(jour)
        jour += timedelta(days=pas)
    return dates


def pages_pas_encore_publiees(brut, dates_demandees, mensuel=False):
    """Les dates demandées pour lesquelles le site n'a pas renvoyé la bonne semaine.

    Quand la semaine n'est pas encore publiée, le site renvoie sans prévenir une semaine
    plus ancienne. Le scraper a quand même gardé cette page dans le cache sous la nouvelle
    date : il faut l'effacer, sinon la semaine suivante on relirait la vieille page au lieu
    de la redemander. Une page est bonne si sa date affichée tombe dans les 6 jours avant
    la date demandée (début de semaine pour le détail, jour de marché pour Rungis)."""
    a_effacer = []
    for jour in dates_demandees:
        texte = jour.strftime("%d-%m-%y")
        lignes = brut[brut["date_demandee"] == texte] if len(brut) else brut
        affichees = pd.to_datetime(lignes["date_debut"]).dt.date if len(lignes) else []
        if mensuel:  # page du 1er du mois : bonne si c'est le mois demandé
            bonne = any((d.year, d.month) == (jour.year, jour.month) for d in affichees)
        else:
            bonne = any(jour - timedelta(days=6) <= d <= jour for d in affichees)
        if not bonne:
            a_effacer.append(jour)
    return a_effacer


def fusionner(ancien, nouveau):
    """Ajoute les nouvelles lignes propres à l'ancien fichier, sans doublons.
    Si une ligne existe déjà (même clé), la version la plus récente gagne."""
    ancien = ancien.copy()
    nouveau = nouveau.copy()
    for df in (ancien, nouveau):
        df["date_debut"] = pd.to_datetime(df["date_debut"])
    colonnes = list(ancien.columns) if set(nouveau.columns) <= set(ancien.columns) else list(nouveau.columns)
    tout = pd.concat([ancien, nouveau], ignore_index=True)
    tout = tout.drop_duplicates(subset=CLE, keep="last")
    tout = tout.sort_values(CLE).reset_index(drop=True)
    return tout[colonnes]


def lire_propre(chemin):
    df = pd.read_csv(chemin)
    df["date_debut"] = pd.to_datetime(df["date_debut"])
    return df


def ecrire_sans_risque(df, chemin):
    """Écrit d'abord un fichier temporaire, puis le renomme : si le script est coupé
    au milieu, l'ancien fichier reste intact."""
    temporaire = chemin + ".tmp"
    df.to_csv(temporaire, index=False, encoding="utf-8", date_format="%Y-%m-%d")
    os.replace(temporaire, chemin)


# ---------------------------------------------------------------------------
# La mise à jour
# ---------------------------------------------------------------------------

def mettre_a_jour_fichier(nom_fichier, codes, aujourd_hui, simulation=False):
    """Met à jour un fichier propre. Renvoie le nombre de nouvelles lignes (ou None si ignoré)."""
    chemin = os.path.join(DOSSIER_PROPRE, nom_fichier)
    if not os.path.exists(chemin):
        log.info("%s : absent, ignoré (lancer d'abord la collecte complète)", nom_fichier)
        return None

    ancien = lire_propre(chemin)
    morceaux_bruts = []
    for code in codes:
        du_marche = ancien[ancien["code_marche"] == code]
        if du_marche.empty:
            log.info("%s, marché %s : aucune ligne, ignoré", nom_fichier, code)
            continue
        derniere = du_marche["date_debut"].max().date()
        dates = dates_a_demander(derniere, aujourd_hui)
        if not dates:
            log.info("%s, marché %s : déjà à jour (dernière semaine : %s)", nom_fichier, code, derniere)
            continue
        log.info("%s, marché %s : dernière semaine %s, %d page(s) à demander",
                 nom_fichier, code, derniere, len(dates))
        if simulation:
            continue

        brut = recuperer_historique(code, dates[0].isoformat(), dates[-1].isoformat(), PAS_EN_JOURS)
        for jour in pages_pas_encore_publiees(brut, dates, mensuel=code in MARCHES_MENSUELS):
            fichier_cache = os.path.join(DOSSIER_CACHE, f"{code}_{jour.strftime('%d-%m-%y')}.html")
            if os.path.exists(fichier_cache):
                os.remove(fichier_cache)
            log.info("%s, marché %s : semaine du %s pas encore publiée, redemandée la prochaine fois",
                     nom_fichier, code, jour)
        morceaux_bruts.append(brut)

    if simulation or not morceaux_bruts:
        return 0
    brut = pd.concat(morceaux_bruts, ignore_index=True)
    if brut.empty:
        return 0

    # On garde aussi le brut de chaque mise à jour, pour pouvoir vérifier plus tard
    os.makedirs(DOSSIER_BRUT, exist_ok=True)
    nom_brut = f"maj_{aujourd_hui.isoformat()}_{nom_fichier}"
    brut.to_csv(os.path.join(DOSSIER_BRUT, nom_brut), index=False, encoding="utf-8")

    nouveau = nettoyer(brut)
    tout = fusionner(ancien, nouveau)
    ajoutees = len(tout) - len(ancien)
    ecrire_sans_risque(tout, chemin)
    log.info("%s : %d nouvelle(s) ligne(s), %d au total, jusqu'au %s",
             nom_fichier, ajoutees, len(tout), tout["date_debut"].max().date())
    return ajoutees


def configurer_journal():
    os.makedirs("data", exist_ok=True)
    format_ = logging.Formatter("%(asctime)s  %(levelname)-7s  %(message)s", "%Y-%m-%d %H:%M:%S")
    for gestionnaire in (logging.FileHandler(JOURNAL, encoding="utf-8"), logging.StreamHandler(sys.stdout)):
        gestionnaire.setFormatter(format_)
        log.addHandler(gestionnaire)
    log.setLevel(logging.INFO)


def main():
    parser = argparse.ArgumentParser(description="Mise à jour hebdomadaire des prix RNM AgroWatch")
    parser.add_argument("--simulation", action="store_true",
                        help="montrer ce qui serait téléchargé, sans rien télécharger ni modifier")
    parser.add_argument("--fichiers", nargs="+", choices=list(SOURCES), default=list(SOURCES),
                        help="fichiers à mettre à jour (par défaut : tous)")
    parser.add_argument("--sans-base", action="store_true",
                        help="ne pas reconstruire data/agrowatch.db à la fin")
    args = parser.parse_args()

    # Tous les chemins du projet sont relatifs au dossier du projet (data/, cache...)
    os.chdir(DOSSIER_PROJET)
    configurer_journal()
    aujourd_hui = date.today()
    log.info("=== Mise à jour du %s%s ===", aujourd_hui, " (simulation)" if args.simulation else "")

    total, erreurs = 0, 0
    for nom_fichier in args.fichiers:
        try:
            ajoutees = mettre_a_jour_fichier(nom_fichier, SOURCES[nom_fichier], aujourd_hui, args.simulation)
            total += ajoutees or 0
        except RuntimeError as erreur:
            # Le site a refusé (403 ou 429) : on arrête tout, on ne force jamais
            log.error("%s : %s", nom_fichier, erreur)
            erreurs += 1
            break
        except Exception as erreur:  # un fichier en erreur ne bloque pas les autres
            log.exception("%s : erreur inattendue (%s)", nom_fichier, erreur)
            erreurs += 1

    if not args.simulation and not args.sans_base and total > 0:
        bilan = construire_base()
        log.info("Base reconstruite :\n%s", bilan.to_string(index=False))

    log.info("=== Fin : %d nouvelle(s) ligne(s), %d erreur(s) (%s) ===",
             total, erreurs, datetime.now().strftime("%H:%M:%S"))
    sys.exit(1 if erreurs else 0)


if __name__ == "__main__":
    main()
