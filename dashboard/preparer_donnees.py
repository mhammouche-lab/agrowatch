"""Prépare les données au premier démarrage (déploiement en ligne).

En local, la base data/agrowatch.db existe déjà : cette fonction ne fait rien.
Sur un hébergeur (Streamlit Community Cloud), le dépôt ne contient pas les
données : on télécharge les CSV propres depuis la Release GitHub du projet,
puis on reconstruit la base SQLite avec common/base.py, comme en local.
"""

import os
import sqlite3
from concurrent.futures import ThreadPoolExecutor

import requests

from common.base import CHEMIN_BASE, DOSSIER_PROPRE, FICHIER_RAPPELS, FICHIERS_PRIX, construire_base

URL_RELEASE = "https://github.com/mhammouche-lab/agrowatch/releases/download/donnees-2026-11-29"


def base_prete():
    if not os.path.exists(CHEMIN_BASE):
        return False
    try:
        con = sqlite3.connect(CHEMIN_BASE)
        lignes = con.execute("SELECT COUNT(*) FROM semaines").fetchone()[0]
        con.close()
        return lignes > 0
    except sqlite3.Error:
        return False


def telecharger(fichier):
    chemin = os.path.join(DOSSIER_PROPRE, fichier)
    if os.path.exists(chemin) and os.path.getsize(chemin) > 0:
        return
    reponse = requests.get(f"{URL_RELEASE}/{fichier}", stream=True, timeout=120)
    reponse.raise_for_status()
    with open(chemin + ".part", "wb") as sortie:
        for morceau in reponse.iter_content(chunk_size=1024 * 1024):
            sortie.write(morceau)
    os.replace(chemin + ".part", chemin)


def preparer():
    """Télécharge les CSV et construit la base si elle est absente."""
    if base_prete():
        return False
    os.makedirs(DOSSIER_PROPRE, exist_ok=True)
    fichiers = list(FICHIERS_PRIX) + [FICHIER_RAPPELS]
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(telecharger, fichiers))
    construire_base()
    return True
