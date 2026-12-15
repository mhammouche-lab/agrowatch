"""
Tests des catégories de rappels et des nouveautés du dashboard (personne 5).
Sans internet et sans toucher à vos données.

Lancer depuis le dossier du projet :
    python tests/test_categories.py
"""

import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api import calculs  # noqa: E402
from api.categories import ajouter_categories, famille_produit, type_risque  # noqa: E402
from dashboard.page_rappels import chercher_dans_panier  # noqa: E402


def test_type_risque():
    assert type_risque("listeria monocytogenes (agent responsable de la listériose)") == "Bactéries et virus"
    assert type_risque("dépassement des limites autorisées de pesticides") == "Pesticides"
    assert type_risque("substances allergisantes non déclarées") == "Allergènes non déclarés"
    assert type_risque("inertes (verre, métal, plastique, papier, textile…)") == "Corps étrangers"
    assert type_risque("aflatoxines") == "Toxines et contaminants chimiques"
    # « autre risque » : on lit le motif à la place
    assert type_risque("autre risque", "présence de vers dans la framboise") == "Corps étrangers"
    assert type_risque("", "") == "Étiquetage et autres"


def test_famille_produit():
    assert famille_produit("mache 125g") == "Salades et herbes"
    assert famille_produit("chips de pommes de terre romarin") == "Produits transformés"
    assert famille_produit("pomme de terre rouge 2.5 kg") == "Pommes de terre"
    assert famille_produit("lime bateau tahiti") == "Agrumes"
    assert famille_produit("ail confit") == "Produits transformés"
    assert famille_produit("ail blanc") == "Légumes frais"
    assert famille_produit("taille unique") == "Autres"   # « ail » seulement en début de mot
    assert famille_produit("tomate cerise 1kg") == "Légumes frais"


def faux_rappels():
    lignes = [
        ("2024-03-02", "salade batavia", "listeria monocytogenes", "présence de listeria"),
        ("2024-05-10", "citron vert", "dépassement des limites autorisées de pesticides", "lmr"),
        ("2025-06-01", "pomme de terre", "autres contaminants chimiques", "glycoalcaloïdes"),
        ("2025-07-01", "pomme gala", "dépassement des limites autorisées de pesticides", "lmr"),
    ] * 5
    df = pd.DataFrame(lignes, columns=["date_publication", "produit", "risque", "motif"])
    df["date_publication"] = pd.to_datetime(df["date_publication"])
    df["marque"] = "marque test"
    df["conduite_a_tenir"] = "ne plus consommer"
    return ajouter_categories(df)


def test_ajouter_categories_et_faits():
    df = faux_rappels()
    assert {"type_risque", "famille"}.issubset(df.columns)
    faits = calculs.faits_rappels(df)
    assert faits and all("texte" in f and "chiffre" in f for f in faits)
    assert faits[0]["chiffre"] == "50 %" and "pesticides" in faits[0]["texte"]  # 10 rappels sur 20


def test_panier():
    df = faux_rappels()
    trouves = dict((p, len(r)) for p, r in chercher_dans_panier(df, ["pomme", "salade", "fraise"]))
    assert trouves == {"pomme": 5, "salade": 5, "fraise": 0}  # « pomme » ignore « pomme de terre »


def test_comparaison_et_evolution():
    from dashboard.page_rappels import comparaison, evolution
    df = faux_rappels()
    fig, n_a, n_b = comparaison(df, (2024, 2024), (2025, 2025))
    assert (n_a, n_b) == (10, 10)
    assert len(evolution(df, 3, en_part=True).data) == 7  # une aire par type de risque


if __name__ == "__main__":
    test_type_risque()
    test_famille_produit()
    test_ajouter_categories_et_faits()
    test_panier()
    test_comparaison_et_evolution()
    print("Tous les tests des catégories passent.")
