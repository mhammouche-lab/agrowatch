"""
Tests du kit commun, sans connexion internet : on utilise deux vraies pages
du RNM enregistrées dans le dossier tests/.

Lancer depuis le dossier du projet :
    python tests/test_commun.py
"""

import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.nettoyage import decouper_libelle, nettoyer
from common.scraper_rnm import COLONNES, lire_page

DOSSIER = os.path.dirname(os.path.abspath(__file__))


def lire(nom):
    with open(os.path.join(DOSSIER, nom), encoding="utf-8") as f:
        return f.read()


# 1. Page grande surface (marché 2502)
gms = lire_page(lire("exemple_gms.html"), 2502)
assert len(gms) == 4, len(gms)
assert gms[0]["date_debut"] == "2026-11-16"
assert gms[0]["taxe"] == "TTC" and gms[0]["unite_page"] == "kg"
assert gms[0]["marche"] == "Légumes France DETAIL GMS"
carotte = [l for l in gms if l["libelle_brut"] == "CAROTTE France lavée vrac"][0]
assert carotte["prix_moyen"] == 1.80 and carotte["prix_min"] == 1.49 and carotte["prix_max"] == 2.29

# 2. Page Rungis (marché 123) : date "marché du", prix HT, cellules min/max vides
rungis = lire_page(lire("exemple_rungis.html"), 123)
assert len(rungis) == 4, len(rungis)
assert rungis[0]["date_debut"] == "2026-11-18"
assert rungis[0]["taxe"] == "HT"
assert rungis[0]["prix_min"] is None and rungis[0]["prix_max"] is None

# 3. Découpage des libellés
d = decouper_libelle("CAROTTE France lavée biologique")
assert d["produit"] == "carotte" and d["origine"] == "France" and d["bio"] is True and d["unite"] == "kg"
d = decouper_libelle("AVOCAT hors Fr. biologique (la pièce)")
assert d["origine"] == "Import" and d["unite"] == "pièce"
d = decouper_libelle("POMME DE TERRE de conservation France vrac")
assert d["produit"] == "pomme de terre" and d["variete"] == "de conservation" and d["conditionnement"] == "vrac"
d = decouper_libelle("CAROTTE U.E. cat.I sac 10kg")
assert d["origine"] == "Import" and d["conditionnement"] == "sac"
d = decouper_libelle("CLÉMENTINE Corse cal 1-2 vrac")
assert d["produit"] == "clémentine" and d["origine"] == "France"

# 4. Nettoyage complet : HT -> TTC, pas de prix au kg pour "la pièce" / "la botte"
lignes = gms + rungis
for l in lignes:
    l["date_demandee"] = ""
    l["date_recuperation"] = "2026-11-25"
propre = nettoyer(pd.DataFrame(lignes, columns=COLONNES))
poireau = propre[propre["libelle_brut"] == "POIREAU France cat.I"].iloc[0]
assert poireau["prix_ttc_kg"] == 2.11, poireau["prix_ttc_kg"]   # 2.00 HT x 1,055
botte = propre[propre["libelle_brut"].str.contains("botte")].iloc[0]
assert pd.isna(botte["prix_ttc_kg"])

# 5. Le faux CSV respecte le format commun
faux = pd.read_csv(os.path.join(os.path.dirname(DOSSIER), "data", "fake.csv"))
attendu = list(propre.columns)
assert list(faux.columns) == attendu, (list(faux.columns), attendu)

print("Tous les tests passent.")
print(propre[["date_debut", "stade", "produit", "origine", "bio", "unite", "taxe", "prix_moyen", "prix_ttc_kg"]])
