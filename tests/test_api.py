"""
Tests de l'API et des calculs de la personne 5, sans internet et sans toucher à vos données :
on fabrique de fausses données dans un dossier temporaire.

Lancer depuis le dossier du projet :
    python tests/test_api.py
"""

import os
import sys
import tempfile

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient  # noqa: E402

from api import calculs  # noqa: E402
from api.main import app  # noqa: E402
from common.base import construire_base  # noqa: E402


def fausses_donnees(dossier):
    """Écrit gms_legumes.csv, rungis.csv et rappels.csv au format de common/schema.md.

    Tomate : 2,00 €/kg HT à Rungis, toujours 2 fois plus cher en rayon, moins chère en août.
    Carotte : présente seulement en rayon (pas de prix de gros)."""
    lignes = []
    lundis = pd.date_range("2020-01-06", "2026-11-23", freq="W-MON")
    for lundi in lundis:
        saison = 1 + 0.2 * np.cos(2 * np.pi * (lundi.month - 2) / 12)  # minimum en août
        gros_ht = round(2.0 * saison, 2)
        rayon = round(gros_ht * 1.055 * 2, 2)
        commun = dict(variete="", provenance="France", origine="France", conditionnement="vrac",
                      unite="kg", prix_min=None, prix_max=None, source="FranceAgriMer - RNM",
                      date_recuperation="2026-11-25")
        lignes.append(dict(date_debut=lundi.date().isoformat(), code_marche=2502,
                           marche="Légumes France DETAIL GMS", stade="Détail GMS", produit="tomate",
                           bio=False, taxe="TTC", prix_moyen=rayon, prix_ttc_kg=rayon,
                           libelle_brut="TOMATE ronde France vrac", **commun))
        lignes.append(dict(date_debut=lundi.date().isoformat(), code_marche=2502,
                           marche="Légumes France DETAIL GMS", stade="Détail GMS", produit="carotte",
                           bio=False, taxe="TTC", prix_moyen=1.8, prix_ttc_kg=1.8,
                           libelle_brut="CAROTTE France lavée vrac", **commun))
        mercredi = lundi + pd.Timedelta(days=2)  # Rungis : un jour de marché dans la semaine
        lignes.append(dict(date_debut=mercredi.date().isoformat(), code_marche=123,
                           marche="MIN de Rungis", stade="Grossistes", produit="tomate",
                           bio=False, taxe="HT", prix_moyen=gros_ht,
                           prix_ttc_kg=round(gros_ht * 1.055, 2),
                           libelle_brut="TOMATE ronde France cat.I", **commun))
    df = pd.DataFrame(lignes)
    gms = df[df["code_marche"] == 2502]
    rungis = df[df["code_marche"] == 123]
    gms.to_csv(os.path.join(dossier, "gms_legumes.csv"), index=False)
    rungis.to_csv(os.path.join(dossier, "rungis.csv"), index=False)

    rappels = pd.DataFrame([
        dict(date_publication="2026-10-03", categorie="alimentation", sous_categorie="fruits et légumes",
             produit="Salade en sachet", marque="Marque A", motif="Présence de Listeria",
             risque="Listeria monocytogenes", gtin="3000000000001",
             lien_fiche="https://rappel.conso.gouv.fr/fiche-rappel/1/Interne",
             source="RappelConso V2 - DGCCRF", date_recuperation="2026-11-25", id_fiche="1"),
        dict(date_publication="2026-11-12", categorie="alimentation", sous_categorie="fruits et légumes",
             produit="Champignons de Paris", marque="Marque B", motif="Présence de Listeria",
             risque="Listeria monocytogenes", gtin="3000000000002",
             lien_fiche="https://rappel.conso.gouv.fr/fiche-rappel/2/Interne",
             source="RappelConso V2 - DGCCRF", date_recuperation="2026-11-25", id_fiche="2"),
        dict(date_publication="2025-05-20", categorie="alimentation", sous_categorie="fruits et légumes",
             produit="Fraises surgelées", marque="Marque C", motif="Norovirus",
             risque="Gastro-entérite", gtin="3000000000003",
             lien_fiche="https://rappel.conso.gouv.fr/fiche-rappel/3/Interne",
             source="RappelConso V2 - DGCCRF", date_recuperation="2026-11-25", id_fiche="3"),
    ])
    # même encodage que scripts/api_rappels.py (utf-8-sig, pour Excel)
    rappels.to_csv(os.path.join(dossier, "rappels.csv"), index=False, encoding="utf-8-sig")


with tempfile.TemporaryDirectory() as tmp:
    fausses_donnees(tmp)
    chemin_db = os.path.join(tmp, "agrowatch.db")

    # 1. La base commune accepte le rappels.csv de la personne 5 (colonnes de common/schema.md)
    bilan = construire_base(chemin_db, tmp).set_index("fichier")["lignes chargées"]
    assert bilan["rappels.csv"] == 3, bilan
    assert bilan["rungis.csv"] > 300 and bilan["gms_legumes.csv"] > 600, bilan

    calculs.CHEMIN_BASE = chemin_db
    calculs.FICHIER_RAPPELS = os.path.join(tmp, "rappels.csv")
    client = TestClient(app)

    # 2. Général
    assert client.get("/").status_code == 200
    etat = client.get("/etat").json()
    assert etat["base"] and etat["nb_rappels"] == 3
    produits = {p["produit"]: p for p in client.get("/produits").json()}
    assert set(produits) == {"carotte", "tomate"}
    assert produits["tomate"]["stades"] == ["Détail GMS", "Grossistes"]

    # 3. Prix
    r = client.get("/prix", params={"produits": "carotte", "limite": 5}).json()
    assert r["nb_lignes"] == 5 and all(l["produit"] == "carotte" for l in r["lignes"])
    hebdo = client.get("/prix/hebdo", params={"produits": "tomate"}).json()
    assert {h["stade"] for h in hebdo} == {"Détail GMS", "Grossistes"}
    derniers = client.get("/prix/derniers").json()
    assert len(derniers) == 3  # tomate x 2 stades + carotte

    # 4. Question 1 : la tomate est toujours 2 fois plus chère en rayon qu'à Rungis (TTC)
    ecart = client.get("/ecart", params={"produits": "tomate"}).json()["lignes"]
    assert len(ecart) > 300
    assert all(abs(l["coefficient"] - 2) < 0.02 for l in ecart), ecart[:3]
    resume = client.get("/ecart/resume").json()["produits"]
    assert [p["produit"] for p in resume] == ["tomate"]  # pas de carotte : pas de prix de gros
    assert abs(resume[0]["ecart_pct_median"] - 100) < 1

    # 5. Question 2 : la tomate est moins chère en août
    saison = client.get("/saisonnalite", params={"produits": "tomate"}).json()
    meilleur = saison["meilleurs_mois"][0]
    assert meilleur["mois_moins_chers"][0] == "août", meilleur
    assert meilleur["mois_le_plus_cher"] == "février", meilleur
    conseil = client.get("/quand-acheter/tomate").json()
    assert conseil["semaine"] == "2026-11-23" and conseil["prix_habituel"] is not None
    assert client.get("/quand-acheter/banane").status_code == 404

    # 6. Question 3 : rappels
    r = client.get("/rappels").json()
    assert r["nb_rappels"] == 3 and r["rappels"][0]["date_publication"] == "2026-11-12"
    assert client.get("/rappels", params={"texte": "salade"}).json()["nb_rappels"] == 1
    assert client.get("/rappels", params={"motif": "listeria"}).json()["nb_rappels"] == 2
    assert client.get("/rappels", params={"depuis": "2026-01-01"}).json()["nb_rappels"] == 2
    stats = client.get("/rappels/stats").json()
    assert stats["total"] == 3 and stats["motifs"]["Présence de Listeria"] == 2

    # 7. Sans données : un message clair au lieu d'un plantage
    calculs.CHEMIN_BASE = os.path.join(tmp, "absente.db")
    calculs.FICHIER_RAPPELS = os.path.join(tmp, "absent.csv")
    assert client.get("/ecart").status_code == 503
    assert client.get("/rappels").status_code == 503

print("Tous les tests de l'API passent.")
