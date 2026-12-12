import os
import sys
import tempfile

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient

from api import calculs
from api.main import app
from common.base import construire_base


def ligne(date, code, marche, stade, produit, taxe, prix, prix_kg, libelle):
    return {
        "date_debut": date, "code_marche": code, "marche": marche, "stade": stade,
        "produit": produit, "variete": "", "provenance": "France", "origine": "France", "bio": False,
        "conditionnement": "vrac", "unite": "kg", "taxe": taxe, "prix_moyen": prix,
        "prix_min": None, "prix_max": None, "prix_ttc_kg": prix_kg, "libelle_brut": libelle,
        "source": "FranceAgriMer - RNM", "date_recuperation": "2026-12-01",
    }


def fausses_donnees(dossier):
    gms = []
    rungis = []
    lyon = []
    for lundi in pd.date_range("2020-01-06", "2026-11-23", freq="W-MON"):
        prix_gros = 2.0
        if lundi.month == 8:
            prix_gros = 1.0
        prix_gros_ttc = round(prix_gros * 1.055, 2)
        jour = lundi.strftime("%Y-%m-%d")
        mercredi = (lundi + pd.Timedelta(days=2)).strftime("%Y-%m-%d")
        gms.append(ligne(jour, 2502, "Légumes France DETAIL GMS", "Détail GMS", "tomate", "TTC",
                         prix_gros_ttc * 2, prix_gros_ttc * 2, "TOMATE ronde France vrac"))
        gms.append(ligne(jour, 2502, "Légumes France DETAIL GMS", "Détail GMS", "carotte", "TTC",
                         1.8, 1.8, "CAROTTE France vrac"))
        rungis.append(ligne(mercredi, 123, "MIN de Rungis", "Grossistes", "tomate", "HT",
                            prix_gros, prix_gros_ttc, "TOMATE ronde France cat.I"))
        lyon.append(ligne(mercredi, 95, "Marché de Lyon-Corbas", "Grossistes", "tomate", "HT",
                          prix_gros / 2, prix_gros_ttc / 2, "TOMATE ronde France cat.I"))
    pd.DataFrame(gms).to_csv(os.path.join(dossier, "gms_legumes.csv"), index=False)
    pd.DataFrame(rungis).to_csv(os.path.join(dossier, "rungis.csv"), index=False)
    pd.DataFrame(lyon).to_csv(os.path.join(dossier, "grossistes_fruits_legumes.csv"), index=False)

    rappels = pd.DataFrame([
        {"date_publication": "2026-10-03", "categorie": "alimentation", "sous_categorie": "fruits et légumes",
         "produit": "Salade en sachet", "marque": "Marque A", "motif": "Présence de Listeria",
         "risque": "Listeria monocytogenes", "gtin": "3000000000001",
         "lien_fiche": "https://rappel.conso.gouv.fr/fiche-rappel/1/Interne",
         "source": "RappelConso V2 - DGCCRF", "date_recuperation": "2026-12-01"},
        {"date_publication": "2026-11-12", "categorie": "alimentation", "sous_categorie": "fruits et légumes",
         "produit": "Champignons de Paris", "marque": "Marque B", "motif": "Présence de Listeria",
         "risque": "Listeria monocytogenes", "gtin": "3000000000002",
         "lien_fiche": "https://rappel.conso.gouv.fr/fiche-rappel/2/Interne",
         "source": "RappelConso V2 - DGCCRF", "date_recuperation": "2026-12-01"},
    ])
    rappels.to_csv(os.path.join(dossier, "rappels.csv"), index=False, encoding="utf-8-sig")


with tempfile.TemporaryDirectory() as dossier:
    fausses_donnees(dossier)
    chemin_base = os.path.join(dossier, "agrowatch.db")
    construire_base(chemin_base, dossier)
    calculs.CHEMIN_BASE = chemin_base
    calculs.FICHIER_RAPPELS = os.path.join(dossier, "rappels.csv")

    ecart = calculs.ecart_gros_rayon(["tomate"], "Rungis")
    assert len(ecart) > 300
    assert abs(ecart["coefficient"].median() - 2) < 0.02

    ecart_lyon = calculs.ecart_gros_rayon(["tomate"], "Lyon")
    assert abs(ecart_lyon["coefficient"].median() - 4) < 0.05

    assert len(calculs.ecart_gros_rayon(["carotte"], "Rungis")) == 0

    saison = calculs.saisonnalite(["tomate"])
    meilleur = saison.sort_values("indice").iloc[0]
    assert meilleur["nom_mois"] == "août"

    conseil = calculs.conseil_achat("tomate")
    assert conseil["semaine"] == "2026-11-23"
    assert conseil["prix_habituel"] is not None

    assert len(calculs.rappels()) == 2
    assert len(calculs.rappels("salade")) == 1

    client = TestClient(app)
    assert client.get("/").status_code == 200
    assert len(client.get("/prix", params={"produit": "carotte"}).json()) > 300
    assert len(client.get("/ecart", params={"produit": "tomate", "ville": "Lyon"}).json()) > 300
    assert client.get("/ecart", params={"ville": "Paris"}).status_code == 404
    assert client.get("/quand-acheter/tomate").json()["produit"] == "tomate"
    assert client.get("/quand-acheter/banane").status_code == 404
    assert client.get("/rappels").json()[0]["date_publication"] == "2026-11-12"

print("Tous les tests de l'API passent.")
