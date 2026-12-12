import os
import sys

from fastapi import FastAPI, HTTPException

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api import calculs
from common.base import lire_prix

app = FastAPI(title="API AgroWatch",
              description="Sources : FranceAgriMer - RNM (rnm.franceagrimer.fr) et RappelConso V2 (DGCCRF).")


def en_liste(df):
    df = df.copy()
    for colonne in ["date_debut", "semaine", "date_publication"]:
        if colonne in df.columns:
            df[colonne] = df[colonne].dt.strftime("%Y-%m-%d")
    df = df.astype(object).where(df.notna(), None)
    return df.to_dict(orient="records")


def verifier_base():
    if not calculs.base_existe():
        raise HTTPException(503, "La base n'existe pas : lancez python common/base.py")


@app.get("/")
def accueil():
    return {
        "projet": "AgroWatch : de la ferme au rayon",
        "pages": ["/prix", "/ecart", "/saisonnalite", "/quand-acheter/{produit}", "/rappels", "/docs"],
        "source": "FranceAgriMer - RNM",
    }


@app.get("/prix")
def prix(produit: str, code_marche: int = None, debut: str = None, fin: str = None):
    verifier_base()
    df = lire_prix(produits=[produit], code_marche=code_marche, debut=debut, fin=fin,
                   chemin=calculs.CHEMIN_BASE)
    return en_liste(df)


@app.get("/ecart")
def ecart(produit: str = None, ville: str = "Rungis"):
    verifier_base()
    if ville not in calculs.VILLES:
        raise HTTPException(404, f"Ville inconnue. Villes possibles : {list(calculs.VILLES)}")
    produits = None
    if produit:
        produits = [produit]
    resultat = calculs.ecart_gros_rayon(produits, ville)
    return en_liste(resultat)


@app.get("/saisonnalite")
def saisonnalite(produit: str = None):
    verifier_base()
    produits = None
    if produit:
        produits = [produit]
    return en_liste(calculs.saisonnalite(produits))


@app.get("/quand-acheter/{produit}")
def quand_acheter(produit: str):
    verifier_base()
    conseil = calculs.conseil_achat(produit)
    if conseil is None:
        raise HTTPException(404, f"Pas de prix en grande surface pour {produit}")
    return conseil


@app.get("/rappels")
def rappels(texte: str = None):
    if not calculs.rappels_existent():
        raise HTTPException(503, "data/clean/rappels.csv absent : lancez python scripts/api_rappels.py")
    return en_liste(calculs.rappels(texte))
