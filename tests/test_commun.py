"""
Tests du kit commun, sans connexion internet : on utilise deux vraies pages
du RNM enregistrées dans le dossier tests/.

Lancer depuis le dossier du projet :
    python tests/test_commun.py
"""

import os
import sqlite3
import sys
import tempfile

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.base import charger_prix, connecter, construire_base, lire_prix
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

# 3 bis. Libellés réels du marché 2503 (semaine du 16-11-2026)
# Prix par lot ou par fruits : ce n'est pas un prix au kg
d = decouper_libelle("POMME Golden France biologique cdt 4 (le cdt 4)")
assert d["unite"] == "lot de 4" and d["conditionnement"] == "cdt", d
d = decouper_libelle("BANANE hors Fr. biologique 5 fruits (les 5 fruits)")
assert d["unite"] == "5 fruits" and d["origine"] == "Import", d
# Une parenthèse qui n'est pas une unité ne change rien
d = decouper_libelle("ANANAS standard (hors Victoria) (la pièce)")
assert d["unite"] == "pièce" and d["produit"] == "ananas", d
d = decouper_libelle("KIWI vert UE (hors Fr.) cdt 1kg")
assert d["unite"] == "kg" and d["origine"] == "Import", d
d = decouper_libelle("KIWI UE (hors Fr.) cdt 1kg")
assert d["produit"] == "kiwi" and d["origine"] == "Import", d
d = decouper_libelle("RAISIN blanc Chasselas AOC Moissac France barq.")
assert d["produit"] == "raisin" and d["origine"] == "France", d
# Provenances qui étaient "inconnue"
for libelle in ("BANANE Afrique vrac", "BANANE Amérique vrac", "KIWI vert hors UE. vrac (la pièce)"):
    assert decouper_libelle(libelle)["origine"] == "Import", libelle
assert decouper_libelle("BANANE Afrique du Sud vrac")["provenance"] == "Afrique du Sud"
# Libellés des magasins bio (3026/3027) : "Import" écrit en toutes lettres
d = decouper_libelle("BANANE Import biologique (le kg)")
assert d["origine"] == "Import" and d["unite"] == "kg" and d["produit"] == "banane", d
d = decouper_libelle("ANANAS Import biologique vendu à la pièce (la pièce)")
assert d["origine"] == "Import" and d["unite"] == "pièce", d
d = decouper_libelle("NOIX AOP Grenoble sachet 500g")
assert d["produit"] == "noix" and d["origine"] == "France" and d["conditionnement"] == "sachet", d
d = decouper_libelle("RAISIN blanc Chasselas AOP Moissac France barq.")
assert d["produit"] == "raisin" and d["conditionnement"] == "barquette", d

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

# 6. Base SQLite : création, chargement sans doublons, lecture
with tempfile.TemporaryDirectory() as dossier_tmp:
    chemin_fake = os.path.join(os.path.dirname(DOSSIER), "data", "fake.csv")
    chemin_db = os.path.join(dossier_tmp, "test.db")
    con = connecter(chemin_db)
    n = charger_prix(con, chemin_fake)
    assert n == len(faux), (n, len(faux))
    charger_prix(con, chemin_fake)   # deuxième chargement : aucune ligne en double
    assert con.execute("SELECT COUNT(*) FROM prix").fetchone()[0] == len(faux)
    # Une case vide du CSV reste vide (NULL) dans la base, jamais 0
    vides_csv = int(faux["prix_ttc_kg"].isna().sum())
    vides_db = con.execute("SELECT COUNT(*) FROM prix WHERE prix_ttc_kg IS NULL").fetchone()[0]
    assert vides_db == vides_csv, (vides_db, vides_csv)
    con.close()

    relu = lire_prix(chemin=chemin_db)
    assert len(relu) == len(faux) and list(relu.columns) == list(faux.columns)
    assert relu["bio"].dtype == bool and str(relu["date_debut"].dtype).startswith("datetime64")
    un_produit = faux["produit"].iloc[0]
    assert set(lire_prix(produits=[un_produit], chemin=chemin_db)["produit"]) == {un_produit}
    assert lire_prix(au_kg=True, chemin=chemin_db)["prix_ttc_kg"].notna().all()

    # construire_base() : charge ce qui existe, ignore les fichiers absents
    dossier_propre = os.path.join(dossier_tmp, "clean")
    os.makedirs(dossier_propre)
    faux.to_csv(os.path.join(dossier_propre, "gms_fruits.csv"), index=False)
    bilan = construire_base(os.path.join(dossier_tmp, "b.db"), dossier_propre)
    assert bilan.set_index("fichier").loc["gms_fruits.csv", "lignes chargées"] == len(faux)
    assert bilan.set_index("fichier").loc["rungis.csv", "lignes chargées"] == "absent"


# 6. Nouveaux marchés (viande, poisson, œufs, fleurs, pages mensuelles)
def page(titre_h2, entete, libelle, prix):
    return (f"<html><body><h1>Marché test</h1><h2>{titre_h2}</h2><table><tr><th class='thcot'>{entete}</th></tr>"
            f"<tr><td class='tdcotl'>{libelle}</td><td>{prix}</td><td>=</td><td></td><td></td></tr></table></body></html>")

# Unité écrite en haut du tableau : "les 100 pièces", "les 10 tiges"
oeufs = lire_page(page("marché du 30-11-2026", "cours du 30/11/26 en € HT les 100 pièces*",
                       "OEUF G(63-73g) cat.A France colis de 360", "16.65"), 1458)
assert oeufs[0]["unite_page"] == "100 pièces" and oeufs[0]["date_debut"] == "2026-11-30", oeufs
# Page mensuelle : "mois : novembre 2026" -> 1er novembre
mensuel = lire_page(page("mois : novembre 2026", "cours novembre-2026 en € HT le kg*", "BEAUFORT AOC", "21.4"), 155)
assert mensuel[0]["date_debut"] == "2026-11-01" and mensuel[0]["unite_page"] == "kg", mensuel
assert mensuel[0]["stade"] == "Grossistes"

# "(langue)" n'est pas une unité (avant : "ngue")
assert decouper_libelle("BOEUF (langue) France")["unite"] == "kg"
assert decouper_libelle("OEUF G(63-73g) cat.A France colis de 360", "100 pièces")["unite"] == "100 pièces"
assert decouper_libelle("AGAPANTHE Pays-Bas cat.I (la tige)", "10 tiges")["unite"] == "tige"

# Nettoyage : indice retiré, unité de l'en-tête, TVA à 10 % pour les fleurs
brut = pd.DataFrame([
    {"date_debut": "2026-11-30", "code_marche": 168, "marche": "m", "stade": "Grossistes", "taxe": "HT",
     "unite_page": "kg", "libelle_brut": "PORC I.M.R.2003 (indice)", "prix_moyen": 169.56},
    {"date_debut": "2026-11-30", "code_marche": 168, "marche": "m", "stade": "Grossistes", "taxe": "HT",
     "unite_page": "kg", "libelle_brut": "PORC (longe) France", "prix_moyen": 4.0},
    {"date_debut": "2026-11-30", "code_marche": 1458, "marche": "m", "stade": "Grossistes", "taxe": "HT",
     "unite_page": "100 pièces", "libelle_brut": "OEUF M(53-63g) cat.A France colis de 360", "prix_moyen": 15.05},
    {"date_debut": "2026-11-26", "code_marche": 122, "marche": "m", "stade": "Grossistes", "taxe": "HT",
     "unite_page": "kg", "libelle_brut": "FLEUR TEST France", "prix_moyen": 10.0},
])
for col in COLONNES:
    if col not in brut:
        brut[col] = None
propre_nouveaux = nettoyer(brut).set_index("libelle_brut")
assert "PORC I.M.R.2003 (indice)" not in propre_nouveaux.index
assert propre_nouveaux.loc["PORC (longe) France", "prix_ttc_kg"] == 4.22  # 4 x 1,055
oeuf = propre_nouveaux.loc["OEUF M(53-63g) cat.A France colis de 360"]
assert oeuf["unite"] == "100 pièces" and pd.isna(oeuf["prix_ttc_kg"])
assert propre_nouveaux.loc["FLEUR TEST France", "prix_ttc_kg"] == 11.0  # 10 x 1,10

print("Tous les tests passent.")
print(propre[["date_debut", "stade", "produit", "origine", "bio", "unite", "taxe", "prix_moyen", "prix_ttc_kg"]])
