"""
Routes de l'API pour le travail des coéquipiers (personne 5).

Branchées dans api/main.py par une seule ligne :
    app.include_router(routes_equipe.routeur)

Elles apparaissent dans http://127.0.0.1:8000/docs sous « Avancées de l'équipe ».
"""

from fastapi import APIRouter, HTTPException

from api import equipe

routeur = APIRouter(tags=["Avancées de l'équipe"])


def _json(df):
    """DataFrame -> liste de dicts (dates en texte AAAA-MM-JJ, cases vides en null)."""
    df = df.copy()
    for col in df.columns:
        if str(df[col].dtype).startswith("datetime"):
            df[col] = df[col].dt.strftime("%Y-%m-%d")
    return df.astype(object).where(df.notna(), None).to_dict(orient="records")


@routeur.get("/equipe/avancees")
def avancees():
    """Les résultats publiés par chaque membre de l'équipe (conclusions de leurs notebooks)."""
    return {"source": equipe.SOURCE_RNM,
            "avancees": [{k: v for k, v in a.items() if k != "figures"} for a in equipe.AVANCEES]}


@routeur.get("/legumes/evolution")
def legumes_evolution():
    """Personne 2 : prix moyen de chaque légume par année, en base 100 la première année complète."""
    evo, _, annees = equipe.legumes()
    if evo.empty:
        raise HTTPException(404, "Pas assez de prix de légumes : ajoutez data/clean/gms_legumes.csv "
                                 "puis lancez  python common/base.py")
    return {"source": equipe.SOURCE_RNM, "annees_completes": annees, "lignes": _json(evo)}


@routeur.get("/legumes/volatilite")
def legumes_volatilite():
    """Personne 2 : les légumes du plus instable au plus stable (coefficient de variation, en %)."""
    _, vol, annees = equipe.legumes()
    if vol.empty:
        raise HTTPException(404, "Pas assez de prix de légumes : ajoutez data/clean/gms_legumes.csv "
                                 "puis lancez  python common/base.py")
    return {"source": equipe.SOURCE_RNM, "annees_completes": annees, "lignes": _json(vol)}


@routeur.get("/bio/surcout")
def bio_surcout():
    """Personne 3 : en grande surface, de combien le bio est plus cher (même semaine, produit, origine)."""
    return {"source": equipe.SOURCE_RNM, "lignes": _json(equipe.surcout_bio())}


@routeur.get("/bio/magasins")
def bio_magasins():
    """Personne 3 : produit bio en magasin spécialisé contre grande surface (positif = magasin plus cher)."""
    return {"source": equipe.SOURCE_RNM, "lignes": _json(equipe.magasin_bio_vs_gms())}


@routeur.get("/rungis/pilote")
def rungis_pilote():
    """Personne 4 : couverture du pilote Rungis et écart du mercredi aux autres jours."""
    pilote = equipe.rungis_pilote()
    resume = equipe.resume_pilote(pilote)
    if resume is None:
        publie = next(a for a in equipe.AVANCEES if a["qui"] == "Personne 4")
        return {"source": equipe.SOURCE_RNM, "calcule": False,
                "message": "Fichiers du pilote absents de data/clean/ : résultats publiés par la personne 4.",
                "chiffres": publie["chiffres"]}
    return {"source": equipe.SOURCE_RNM, "calcule": True, "fichiers": pilote["fichiers"],
            "resume": resume,
            "par_produit": _json(equipe.ecart_mercredi_par_produit(pilote["representativite"]))}


@routeur.get("/rungis/ecart")
def rungis_ecart():
    """Question 1 sur les semaines du pilote : prix Rungis (TTC) contre prix en grande surface.
    L'écart n'est pas la marge du magasin (transport, pertes, salaires)."""
    pilote = equipe.rungis_pilote()
    return {"source": equipe.SOURCE_RNM,
            "lignes": _json(equipe.ecart_gros_rayon_pilote(pilote["cotations"]))}
