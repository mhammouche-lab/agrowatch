"""
Calculs de la personne 2 : évolution des prix des légumes sur 10 ans et volatilité.

Fonctions sans Streamlit ni graphique, utilisées à la fois par :
    - analyses/2_evolution_volatilite.ipynb (le notebook)
    - dashboard/page_prix_legumes.py (la page du dashboard)
    - tests/test_legumes.py (les tests, avec de fausses données)

Entrée : un DataFrame au format propre (common/schema.md, partie 2), par exemple
    lire_prix(code_marche=2502, au_kg=True)

Méthode, en bref :
    1. un prix par légume et par semaine : la médiane des lignes (variétés, provenances),
       au kg et hors bio, pour ne pas mélanger des prix qui ne se comparent pas ;
    2. on ne garde que les années « complètes » (au moins 45 semaines de relevés) :
       2020 a un trou de mars à septembre (Covid), et l'année en cours n'est pas finie ;
    3. évolution : prix moyen de chaque année, en base 100 la première année complète ;
    4. volatilité : coefficient de variation (écart-type / moyenne) des prix hebdomadaires
       de chaque année, puis moyenne sur les années. Sans unité, il compare un légume à
       2 €/kg et un légume à 6 €/kg. On ajoute la variation moyenne d'une semaine à l'autre.
"""

import pandas as pd

LEGUMES_SUIVIS = ["tomate", "pomme de terre", "oignon", "carotte", "courgette", "poireau"]
MIN_SEMAINES = 45  # une année compte si elle a au moins 45 semaines de relevés
MIN_ANNEES = 3     # un légume n'est classé que s'il a au moins 3 années complètes
MIN_RELEVES_ANNEE = 20  # et au moins 20 relevés dans chacune de ces années


def prix_hebdo(df, garder_bio=False):
    """Un prix par légume et par semaine : la médiane des lignes au kg (hors bio par défaut)."""
    lignes = df[df["prix_ttc_kg"].notna()]
    if not garder_bio:
        lignes = lignes[~lignes["bio"].astype(bool)]
    hebdo = lignes.groupby(["produit", "date_debut"], as_index=False)["prix_ttc_kg"].median()
    hebdo["date_debut"] = pd.to_datetime(hebdo["date_debut"])
    hebdo["annee"] = hebdo["date_debut"].dt.year
    return hebdo.sort_values(["produit", "date_debut"]).reset_index(drop=True)


def annees_completes(df):
    """Les années qui ont au moins MIN_SEMAINES semaines de relevés (tous légumes confondus).
    L'année en cours n'est gardée que si les relevés vont jusqu'à la dernière semaine de décembre :
    sinon il lui manque l'hiver, et sa moyenne et sa volatilité ne se comparent pas aux autres."""
    dates = pd.to_datetime(df["date_debut"])
    semaines = dates.groupby(dates.dt.year).nunique()
    annees = sorted(int(a) for a in semaines[semaines >= MIN_SEMAINES].index)
    derniere = dates.max()
    if annees and annees[-1] == derniere.year and (derniere.month, derniere.day) < (12, 22):
        annees = annees[:-1]
    return annees


def evolution_annuelle(hebdo, annees):
    """Prix moyen de chaque légume chaque année, et indice base 100 la première année complète.

    Renvoie un DataFrame : produit, annee, prix_moyen, nb_releves, indice."""
    h = hebdo[hebdo["annee"].isin(annees)]
    par_an = (h.groupby(["produit", "annee"])
               .agg(prix_moyen=("prix_ttc_kg", "mean"), nb_releves=("prix_ttc_kg", "size"))
               .reset_index())
    par_an = par_an[par_an["nb_releves"] >= MIN_RELEVES_ANNEE]
    premiere = par_an.sort_values("annee").groupby("produit")["prix_moyen"].transform("first")
    par_an["indice"] = 100 * par_an["prix_moyen"] / premiere
    return par_an.reset_index(drop=True)


def volatilite(hebdo, annees):
    """Classement des légumes du plus instable au plus stable.

    Colonnes :
        cv_moyen_pct      coefficient de variation moyen dans l'année, en %
        variation_hebdo_pct  variation moyenne (en valeur absolue) d'une semaine à la suivante, en %
        prix_min_annee / prix_max_annee  prix hebdomadaire le plus bas et le plus haut, en moyenne par an
        evolution_pct     évolution du prix moyen entre la première et la dernière année complète
        premiere_annee / derniere_annee / nb_annees
    """
    h = hebdo[hebdo["annee"].isin(annees)].copy()
    # Variation d'une semaine à la suivante, seulement entre deux relevés à moins de 15 jours
    h["ecart_jours"] = h.groupby("produit")["date_debut"].diff().dt.days
    h["variation"] = h.groupby("produit")["prix_ttc_kg"].pct_change().abs()
    h.loc[h["ecart_jours"] > 14, "variation"] = None

    par_an = (h.groupby(["produit", "annee"])
               .agg(moyenne=("prix_ttc_kg", "mean"), ecart_type=("prix_ttc_kg", "std"),
                    bas=("prix_ttc_kg", "min"), haut=("prix_ttc_kg", "max"),
                    nb_releves=("prix_ttc_kg", "size"), variation=("variation", "mean"))
               .reset_index())
    par_an = par_an[par_an["nb_releves"] >= MIN_RELEVES_ANNEE]
    par_an["cv"] = par_an["ecart_type"] / par_an["moyenne"]

    par_an = par_an.sort_values("annee")
    resultat = par_an.groupby("produit").agg(
        cv_moyen_pct=("cv", "mean"),
        variation_hebdo_pct=("variation", "mean"),
        prix_min_annee=("bas", "mean"),
        prix_max_annee=("haut", "mean"),
        prix_premiere=("moyenne", "first"),
        prix_derniere=("moyenne", "last"),
        premiere_annee=("annee", "first"),
        derniere_annee=("annee", "last"),
        nb_annees=("annee", "nunique"),
    ).reset_index()
    resultat = resultat[resultat["nb_annees"] >= MIN_ANNEES].copy()
    resultat["cv_moyen_pct"] *= 100
    resultat["variation_hebdo_pct"] *= 100
    resultat["evolution_pct"] = 100 * (resultat["prix_derniere"] / resultat["prix_premiere"] - 1)
    colonnes = ["produit", "cv_moyen_pct", "variation_hebdo_pct", "prix_min_annee", "prix_max_annee",
                "evolution_pct", "premiere_annee", "derniere_annee", "nb_annees"]
    return resultat.sort_values("cv_moyen_pct", ascending=False)[colonnes].reset_index(drop=True)


def volatilite_par_annee(hebdo, annees):
    """Coefficient de variation moyen de tous les légumes, année par année (en %).
    Sert à voir si les prix sont devenus plus instables (par exemple en 2022-2023)."""
    h = hebdo[hebdo["annee"].isin(annees)]
    par_an = (h.groupby(["produit", "annee"])["prix_ttc_kg"]
               .agg(["mean", "std", "size"]).reset_index())
    par_an = par_an[par_an["size"] >= MIN_RELEVES_ANNEE]
    par_an["cv"] = 100 * par_an["std"] / par_an["mean"]
    return par_an.groupby("annee")["cv"].median().rename("cv_median_pct").reset_index()


def comparaison_semaine(hebdo, produit):
    """Dernier prix connu du légume, comparé à la même période des 3 années précédentes
    (relevés à ± 2 semaines de la même date). Renvoie un dict, ou None.
    On s'arrête à 3 ans : avec l'inflation, comparer à 2015 donnerait toujours « plus cher »."""
    serie = hebdo[hebdo["produit"] == produit].sort_values("date_debut")
    if serie.empty:
        return None
    dernier = serie.iloc[-1]
    jour_annee = dernier["date_debut"].day_of_year
    avant = serie[serie["annee"].between(dernier["annee"] - 3, dernier["annee"] - 1)]
    proches = avant[(avant["date_debut"].dt.day_of_year - jour_annee).abs() <= 14]
    habituel = proches["prix_ttc_kg"].median() if len(proches) else None
    return {
        "date": dernier["date_debut"],
        "prix": dernier["prix_ttc_kg"],
        "habituel": habituel,
        "ecart_pct": (dernier["prix_ttc_kg"] / habituel - 1) * 100 if habituel else None,
    }


def couper_les_trous(hebdo, jours=21):
    """Ajoute une ligne vide là où un légume n'a pas de prix pendant plus de 3 semaines :
    sur un graphique, la courbe s'interrompt au lieu de tracer un trait droit."""
    morceaux = []
    for _, serie in hebdo.sort_values("date_debut").groupby("produit"):
        trous = serie[serie["date_debut"].diff().dt.days > jours]
        vides = trous[["produit", "date_debut"]].copy()
        vides["date_debut"] = vides["date_debut"] - pd.Timedelta(days=1)
        morceaux += [serie, vides]
    if not morceaux:
        return hebdo
    return pd.concat(morceaux).sort_values(["produit", "date_debut"])
