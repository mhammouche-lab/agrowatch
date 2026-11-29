"""Rejoue le pilote Rungis et le rapprochement GMS sur les extraits du dépôt."""

from pathlib import Path
import sys

import pandas as pd

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from common.nettoyage import nettoyer
from common.scraper_rnm import COLONNES, lire_page


def lire_extrait(nom_fichier, code_marche):
    chemin = RACINE / "tests" / nom_fichier
    html = chemin.read_text(encoding="utf-8")
    lignes = lire_page(html, code_marche)
    if not lignes or any(ligne["date_debut"] is None for ligne in lignes):
        raise ValueError(f"Extrait vide ou date illisible : {chemin.name}")
    brut = pd.DataFrame(lignes, columns=COLONNES)
    brut["date_recuperation"] = "2026-11-25"  # Date indiquée dans les deux extraits.
    return nettoyer(brut)


def rapprocher(rungis, gms):
    cles = ["semaine", "produit", "origine", "bio"]
    cotations = {}
    for stade, donnees in (("gros", rungis), ("rayon", gms)):
        par_kg = donnees.loc[
            donnees["unite"].eq("kg")
            & donnees["prix_ttc_kg"].notna()
            & donnees["origine"].isin(["France", "Import"])
            & donnees["produit"].isin(["ail", "carotte", "poireau"])
        ].copy()
        par_kg["semaine"] = par_kg["date_debut"].dt.to_period("W-SUN").dt.start_time
        cotations[stade] = par_kg.groupby(cles, as_index=False).agg(
            **{
                f"prix_{stade}_ttc_kg": ("prix_ttc_kg", "median"),
                f"nb_cotations_{stade}": ("prix_ttc_kg", "size"),
            }
        )

    bilan = cotations["gros"].merge(
        cotations["rayon"], on=cles, how="outer", validate="one_to_one", indicator=True
    )
    bilan["statut"] = bilan.pop("_merge").map({
        "left_only": "gros seul",
        "right_only": "rayon seul",
        "both": "à vérifier sur les libellés",
    })
    for colonne in ["nb_cotations_gros", "nb_cotations_rayon"]:
        bilan[colonne] = bilan[colonne].fillna(0).astype(int)
    return bilan.sort_values(cles)


def main():
    rungis = lire_extrait("exemple_rungis.html", 123)
    gms = lire_extrait("exemple_gms.html", 2502)
    bilan = rapprocher(rungis, gms)
    dossier = RACINE / "data" / "clean"
    dossier.mkdir(parents=True, exist_ok=True)
    rungis.to_csv(dossier / "rungis_echantillon_2026-11-25.csv", index=False)
    bilan.to_csv(dossier / "rungis_rapprochement_s1_2026-11-25.csv", index=False)
    print(bilan.to_string(index=False))


if __name__ == "__main__":
    main()
