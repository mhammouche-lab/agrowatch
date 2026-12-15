"""
API AgroWatch (personne 5) : toutes les données du projet, en JSON.

Lancer depuis le dossier du projet :
    uvicorn api.main:app --reload

Puis ouvrir dans le navigateur :
    http://127.0.0.1:8000/docs     <- page de test : on clique sur une adresse, « Try it out », « Execute »

Les adresses (« endpoints ») :
    /                       présentation et sources
    /etat                   quelles données sont chargées
    /produits               la liste des produits et leurs stades (rayon, gros, bio)
    /prix                   les prix bruts au kg, avec filtres
    /prix/hebdo             un prix par semaine (médiane) pour tracer des courbes
    /prix/derniers          le dernier prix de chaque produit
    /ecart                  question 1 : écart gros -> rayon, semaine par semaine
    /ecart/resume           question 1 : écart moyen par produit
    /saisonnalite           question 2 : indice de prix par mois
    /quand-acheter/{produit} question 2 : faut-il acheter maintenant ?
    /rappels                question 3 : la liste des rappels officiels, avec recherche
    /rappels/stats          question 3 : chiffres clés des rappels

Les calculs sont dans api/calculs.py (les mêmes que dans le dashboard).
"""

import os
import sqlite3
import sys
from datetime import date
from typing import Optional

import pandas as pd
from fastapi import FastAPI, HTTPException, Query

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api import calculs  # noqa: E402

app = FastAPI(
    title="API AgroWatch",
    description=(
        "De la ferme au rayon : prix des fruits et légumes (gros, rayon, bio), "
        "écart gros → rayon, meilleurs mois pour acheter, rappels officiels.\n\n"
        "Sources : FranceAgriMer - RNM (rnm.franceagrimer.fr) ; "
        "RappelConso V2, DGCCRF (Licence Ouverte 2.0). Projet M1 Data & IA, Eugenia School."
    ),
    version="1.0",
)


# ---------------------------------------------------------------------------
# Petits outils
# ---------------------------------------------------------------------------

def en_json(df):
    """Transforme un tableau pandas en liste de dictionnaires (dates en texte AAAA-MM-JJ)."""
    df = df.copy()
    for col in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            df[col] = df[col].dt.strftime("%Y-%m-%d")
    df = df.astype(object).where(df.notna(), None)
    return df.to_dict(orient="records")


def verifier_base():
    if not calculs.base_existe():
        raise HTTPException(503, "La base n'existe pas encore : lancez  python common/base.py")


def verifier_rappels():
    if not calculs.rappels_existent():
        raise HTTPException(503, "data/clean/rappels.csv absent : lancez  python scripts/api_rappels.py")


def liste(valeur):
    """ "pomme,poire" -> ["pomme", "poire"] ; None -> None"""
    if not valeur:
        return None
    return [v.strip().lower() for v in valeur.split(",") if v.strip()]


# ---------------------------------------------------------------------------
# Général
# ---------------------------------------------------------------------------

@app.get("/", tags=["Général"])
def accueil():
    return {
        "projet": "AgroWatch : de la ferme au rayon",
        "questions": [
            "De combien le prix augmente-t-il entre le marché de gros et le rayon ?  -> /ecart",
            "Quand faut-il acheter ?  -> /saisonnalite et /quand-acheter/{produit}",
            "Où trouver les rappels officiels ?  -> /rappels",
        ],
        "documentation": "/docs",
        "sources": calculs.SOURCES,
        "attention": "L'écart entre prix de gros et prix en rayon n'est pas la marge du magasin "
                     "(transport, pertes, salaires).",
    }


@app.get("/etat", tags=["Général"])
def etat():
    """Ce qui est chargé : lignes de prix par stade, nombre de rappels, derniers chargements."""
    resultat = {"base": calculs.base_existe(), "rappels_csv": calculs.rappels_existent()}
    if calculs.base_existe():
        con = sqlite3.connect(calculs.CHEMIN_BASE)
        resultat["prix"] = en_json(pd.read_sql_query(
            "SELECT stade, code_marche, COUNT(*) AS lignes, MIN(date_debut) AS du, "
            "MAX(date_debut) AS au FROM prix GROUP BY stade, code_marche", con))
        resultat["chargements"] = en_json(pd.read_sql_query(
            "SELECT * FROM chargements ORDER BY date_charge DESC LIMIT 10", con))
        con.close()
    if calculs.rappels_existent():
        resultat["nb_rappels"] = len(calculs.rappels())
    return resultat


# ---------------------------------------------------------------------------
# Prix
# ---------------------------------------------------------------------------

@app.get("/produits", tags=["Prix"])
def produits():
    """Tous les produits qui ont des prix au kg, avec leurs stades et leurs dates."""
    verifier_base()
    return en_json(calculs.liste_produits())


@app.get("/prix", tags=["Prix"])
def prix(
    produits: Optional[str] = Query(None, description="Un ou plusieurs produits séparés par des virgules, ex. pomme,carotte"),
    stade: Optional[str] = Query(None, description="Détail GMS, Détail magasins bio ou Grossistes"),
    debut: Optional[date] = Query(None, description="AAAA-MM-JJ"),
    fin: Optional[date] = Query(None, description="AAAA-MM-JJ"),
    bio: Optional[bool] = Query(None, description="true = bio, false = conventionnel, vide = les deux"),
    origine: Optional[str] = Query(None, description="France ou Import"),
    limite: int = Query(1000, ge=1, le=50000, description="Nombre maximum de lignes"),
):
    """Les prix au kg, ligne par ligne (format de common/schema.md)."""
    verifier_base()
    df = calculs.prix_au_kg(liste(produits), stade, debut and debut.isoformat(),
                            fin and fin.isoformat(), bio, origine)
    df = df.sort_values("date_debut", ascending=False).head(limite)
    return {"nb_lignes": len(df), "source": calculs.SOURCES["prix"], "lignes": en_json(df)}


@app.get("/prix/hebdo", tags=["Prix"])
def prix_hebdo(
    produits: Optional[str] = Query(None, description="ex. pomme,carotte"),
    stade: Optional[str] = Query(None, description="Détail GMS, Détail magasins bio ou Grossistes"),
    debut: Optional[date] = None,
    fin: Optional[date] = None,
    bio: bool = Query(False, description="false = conventionnel (par défaut), true = bio"),
):
    """Un prix par produit, stade et semaine (médiane des variétés et provenances)."""
    verifier_base()
    df = calculs.prix_au_kg(liste(produits), stade, debut and debut.isoformat(),
                            fin and fin.isoformat(), bio)
    return en_json(calculs.prix_hebdo(df))


@app.get("/prix/derniers", tags=["Prix"])
def prix_derniers(produits: Optional[str] = Query(None, description="ex. pomme,carotte"),
                  bio: bool = False):
    """Le prix de la dernière semaine connue, pour chaque produit et chaque stade."""
    verifier_base()
    return en_json(calculs.derniers_prix(liste(produits), bio))


# ---------------------------------------------------------------------------
# Question 1 : écart gros -> rayon
# ---------------------------------------------------------------------------

@app.get("/ecart", tags=["Question 1 : gros → rayon"])
def ecart(
    produits: Optional[str] = Query(None, description="ex. tomate,carotte (vide = tous)"),
    debut: Optional[date] = None,
    fin: Optional[date] = None,
    origine: Optional[str] = Query(None, description="France ou Import"),
):
    """Semaine par semaine : prix à Rungis (TTC) et prix en grande surface, écart en € et en %."""
    verifier_base()
    df = calculs.ecart_gros_rayon(liste(produits), debut and debut.isoformat(),
                                  fin and fin.isoformat(), origine)
    return {"source": calculs.SOURCES["prix"], "lignes": en_json(df)}


@app.get("/ecart/resume", tags=["Question 1 : gros → rayon"])
def ecart_resume(
    produits: Optional[str] = Query(None, description="ex. tomate,carotte (vide = tous)"),
    debut: Optional[date] = None,
    fin: Optional[date] = None,
    origine: Optional[str] = Query(None, description="France ou Import"),
):
    """Une ligne par produit : écart moyen entre gros et rayon sur la période."""
    verifier_base()
    df = calculs.ecart_gros_rayon(liste(produits), debut and debut.isoformat(),
                                  fin and fin.isoformat(), origine)
    return {
        "source": calculs.SOURCES["prix"],
        "attention": "Écart ≠ marge du magasin (transport, pertes, salaires).",
        "produits": en_json(calculs.resume_ecart(df)),
    }


# ---------------------------------------------------------------------------
# Question 2 : quand acheter
# ---------------------------------------------------------------------------

@app.get("/saisonnalite", tags=["Question 2 : quand acheter"])
def saisonnalite(
    produits: Optional[str] = Query(None, description="ex. fraise,tomate (vide = tous)"),
    stade: str = Query(calculs.STADE_RAYON, description="Détail GMS (par défaut), Détail magasins bio ou Grossistes"),
):
    """Indice de prix par mois (100 = prix moyen de l'année) et les meilleurs mois par produit."""
    verifier_base()
    saison = calculs.saisonnalite(liste(produits), stade)
    return {
        "methode": "prix / moyenne de l'année x 100, moyenne par mois sur les années complètes "
                   f"(au moins {calculs.MIN_SEMAINES} semaines), mois gardé s'il a au moins "
                   f"{calculs.MIN_ANNEES} années",
        "meilleurs_mois": en_json(calculs.meilleurs_mois(saison)),
        "par_mois": en_json(saison),
        "source": calculs.SOURCES["prix"],
    }


@app.get("/quand-acheter/{produit}", tags=["Question 2 : quand acheter"])
def quand_acheter(produit: str, stade: str = calculs.STADE_RAYON):
    """Le dernier prix comparé à l'habitude à la même période, et les mois les moins chers."""
    verifier_base()
    conseil = calculs.conseil_achat(produit.strip().lower(), stade)
    if conseil is None:
        raise HTTPException(404, f"Pas de prix au kg pour « {produit} » ({stade}). Voir /produits.")
    return conseil


# ---------------------------------------------------------------------------
# Question 3 : rappels officiels
# ---------------------------------------------------------------------------

@app.get("/rappels", tags=["Question 3 : rappels"])
def rappels(
    texte: Optional[str] = Query(None, description="Cherche dans le produit et la marque, ex. salade"),
    motif: Optional[str] = Query(None, description="Cherche dans le motif, ex. listeria"),
    type_risque: Optional[str] = Query(None, description="Une famille de risque, ex. Pesticides"),
    depuis: Optional[date] = None,
    jusqu_a: Optional[date] = None,
    limite: int = Query(50, ge=1, le=5000),
):
    """Les rappels officiels (fruits et légumes), du plus récent au plus ancien,
    avec le lien vers la fiche officielle rappel.conso.gouv.fr."""
    verifier_rappels()
    df = calculs.rappels(depuis, jusqu_a, texte, motif, type_risque)
    return {"nb_rappels": len(df), "source": calculs.SOURCES["rappels"],
            "rappels": en_json(df.head(limite))}


@app.get("/rappels/stats", tags=["Question 3 : rappels"])
def rappels_stats(depuis: Optional[date] = None, jusqu_a: Optional[date] = None,
                  top: int = Query(10, ge=1, le=50)):
    """Total, rappels par mois, motifs, risques, marques, types de risque et familles de produits."""
    verifier_rappels()
    stats = calculs.stats_rappels(calculs.rappels(depuis, jusqu_a), top)
    stats["source"] = calculs.SOURCES["rappels"]
    return stats


@app.get("/rappels/faits", tags=["Question 3 : rappels"])
def rappels_faits():
    """Des faits « Le saviez-vous ? » calculés à partir des rappels (ceux de l'accueil du dashboard)."""
    verifier_rappels()
    return {"faits": calculs.faits_rappels(calculs.rappels()), "source": calculs.SOURCES["rappels"]}


# --- Avancées de l'équipe (personnes 2, 3 et 4) : voir api/routes_equipe.py ---
from api import routes_equipe  # noqa: E402

app.include_router(routes_equipe.routeur)
