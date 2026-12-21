"""
Calculs sur le travail des coéquipiers, sans Streamlit ni FastAPI (personne 5).

Ce fichier branche dans le dashboard et l'API ce que l'équipe a ajouté sur GitHub :
    - personne 2 : évolution des légumes sur 10 ans et volatilité (analyses/calculs_legumes.py)
    - personne 3 : bio vs conventionnel, magasin bio vs supermarché (même méthode que
                   analyses/3_bio.ipynb)
    - personne 4 : pilote Rungis de la semaine 2 (fichiers de analyses/4_collecte_rungis.py)

Les calculs des coéquipiers ne sont PAS recopiés : on importe leurs fonctions quand elles
existent. Si un fichier de données manque, chaque fonction renvoie un tableau vide, et le
dashboard affiche les résultats déjà publiés par l'équipe (voir AVANCEES plus bas).

Utilisation dans un notebook :
    from api import equipe
    equipe.surcout_bio()          # personne 3
    equipe.rungis_pilote()        # personne 4
"""

import glob
import os
import sys

import pandas as pd

DOSSIER_PROJET = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, DOSSIER_PROJET)

from api.calculs import STADE_BIO, STADE_GROS, STADE_RAYON, base_existe, semaine  # noqa: E402
from common.base import lire_prix  # noqa: E402

DOSSIER_PROPRE = os.path.join(DOSSIER_PROJET, "data", "clean")
DOSSIER_FIGURES = os.path.join(DOSSIER_PROJET, "figures")

SOURCE_RNM = "Source : FranceAgriMer - RNM (rnm.franceagrimer.fr). Traitement : projet AgroWatch."

# Mêmes réglages que le notebook 3 (personne 3)
DEBUT_BIO = "2022-03-07"   # début des séries magasins bio
MIN_SEMAINES_BIO = 8       # un produit compte s'il a au moins 8 semaines comparables

# Produits du pilote Rungis (analyses/4_collecte_rungis.py, personne 4)
PRODUITS_RUNGIS = ["tomate", "pomme de terre", "oignon", "carotte", "courgette",
                   "poireau", "pomme", "poire", "clémentine", "fraise"]


# ---------------------------------------------------------------------------
# Ce que l'équipe a déjà publié (conclusions écrites dans leurs notebooks et docs).
# Affiché tant que les données ne sont pas sur l'ordinateur. Chiffres recopiés tels quels.
# ---------------------------------------------------------------------------

AVANCEES = [
    {
        "qui": "Personne 2",
        "sujet": "Légumes en grande surface : 10 ans de prix",
        "date": "06/12/2026",
        "ou": "analyses/2_evolution_volatilite.ipynb",
        "chiffres": [
            ("+34 %", "le légume « médian » coûte 34 % de plus en 2025 qu'en 2015"),
            ("+63 %", "pomme de terre, la plus forte hausse (0,89 → 1,45 €/kg)"),
            ("−10 %", "courgette, le seul légume en baisse"),
            ("26 %", "volatilité de la courgette, le prix le plus instable"),
        ],
        "a_retenir": [
            "La hausse est lente jusqu'en 2022 (+19 % en 7 ans), puis saute en 2023 (indice 119 → 139).",
            "Les plus stables : ail (2 %) et mâche (3 %). L'instabilité vient des saisons, pas de sauts brusques.",
            "Choisir la bonne période d'achat fait surtout économiser sur courgette, haricot vert et aubergine.",
        ],
        "figures": ["evolution_10ans.png", "volatilite.png"],
        "source": "FranceAgriMer - RNM, marché 2502 (Légumes DÉTAIL GMS), 587 semaines de 2015 à 2026.",
    },
    {
        "qui": "Personne 3",
        "sujet": "Le bio : surcoût et magasins spécialisés",
        "date": "01/12/2026",
        "ou": "analyses/3_bio.ipynb, dashboard/filtres.py",
        "chiffres": [],
        "a_retenir": [
            "Nouvelle collecte : magasins spécialisés bio (marchés RNM 3026 et 3027), depuis mars 2022.",
            "Méthode : même semaine, même produit, même type de variété, même origine, prix au kg uniquement, médiane par semaine.",
            "Filtres communs « Bio / Conventionnel » et « Origine » pour toutes les pages du dashboard.",
        ],
        "figures": ["bio_vs_conventionnel.png", "magasin_bio_vs_gms.png"],
        "source": "FranceAgriMer - RNM, marchés 2502, 2503, 3026 et 3027.",
    },
    {
        "qui": "Personne 4",
        "sujet": "Prix de gros à Rungis : pilote de 3 semaines",
        "date": "02/12/2026",
        "ou": "docs/methode_rungis_s2.md, analyses/4_collecte_rungis.py",
        "chiffres": [
            ("14 / 15", "jours ouvrés récupérés à la bonne date (9 au 27 novembre 2026)"),
            ("3 371", "cotations Rungis uniques, au format commun"),
            ("0,32 %", "écart médian entre le mercredi et les autres jours de la semaine"),
            ("5,28 %", "écart au 90e percentile (4 cas au-dessus de 10 %)"),
        ],
        "a_retenir": [
            "Le mercredi est un bon jour de relevé quand il existe, mais il faut un jour de repli.",
            "Prudence sur la courgette et la tomate, dont le prix bouge plus d'un jour à l'autre.",
            "L'historique complet depuis 2015 n'est pas encore lancé : à valider par le groupe.",
        ],
        "figures": [],
        "source": "FranceAgriMer - RNM, marché 123 (MIN de Rungis), prix HT convertis en TTC.",
    },
]


def figures_disponibles(noms):
    """Chemins des figures (dossier figures/) qui existent vraiment sur l'ordinateur."""
    chemins = [os.path.join(DOSSIER_FIGURES, nom) for nom in noms]
    return [c for c in chemins if os.path.exists(c)]


# ---------------------------------------------------------------------------
# Personne 2 : légumes sur 10 ans
# ---------------------------------------------------------------------------

def _calculs_legumes():
    """Le module de la personne 2, ou None s'il n'est pas encore dans le dossier."""
    try:
        from analyses import calculs_legumes
        return calculs_legumes
    except ImportError:
        return None


def legumes(garder_bio=False):
    """Évolution (base 100) et volatilité des légumes en GMS (marché 2502).

    Renvoie (evolution, volatilite, annees) ; deux tableaux vides si pas de données."""
    module = _calculs_legumes()
    if module is None or not base_existe():
        return pd.DataFrame(), pd.DataFrame(), []
    df = lire_prix(code_marche=2502, au_kg=True)
    if df.empty:
        return pd.DataFrame(), pd.DataFrame(), []
    annees = module.annees_completes(df)
    hebdo = module.prix_hebdo(df, garder_bio=garder_bio)
    if len(annees) < 2:
        return pd.DataFrame(), pd.DataFrame(), annees
    return module.evolution_annuelle(hebdo, annees), module.volatilite(hebdo, annees), annees


# ---------------------------------------------------------------------------
# Personne 3 : le bio
# ---------------------------------------------------------------------------

def _prix_bio_hebdo(df=None):
    """Une valeur par semaine, produit, origine, stade et bio/conventionnel (méthode du notebook 3)."""
    if df is None:
        if not base_existe():
            return pd.DataFrame()
        df = lire_prix(au_kg=True, debut=DEBUT_BIO)
    if df.empty:
        return pd.DataFrame()
    df = df[df["prix_ttc_kg"].notna()].copy()
    if "unite" in df:
        df = df[df["unite"] == "kg"]
    # Dans un magasin bio, tout est bio (même si le libellé ne dit pas « biologique »)
    df["bio"] = df["bio"].astype(str).str.lower().isin(["true", "1", "vrai"])
    df.loc[df["stade"] == STADE_BIO, "bio"] = True
    df["semaine"] = semaine(df["date_debut"])
    df["type_variete"] = _type_variete(df)
    cle = ["semaine", "produit", "type_variete", "origine", "stade", "bio"]
    return df.groupby(cle, as_index=False)["prix_ttc_kg"].median()


def _type_variete(df):
    """Type de variété = 1er mot de la variété ("cerise allongée rouge" -> "cerise").

    Sans ça, on comparait des tomates cerises bio à des tomates rondes conventionnelles
    (tomate à +125 % au lieu de +76 %). Si un des côtés (GMS conventionnel, GMS bio,
    magasin bio) n'indique jamais la variété d'un produit, on compare ce produit sans variété."""
    if "variete" not in df:
        return pd.Series("", index=df.index)
    types = df["variete"].fillna("").astype(str).str.split().str[0].fillna("").str.lower()
    sans = (types == "").groupby([df["produit"], df["stade"], df["bio"]]).all()
    produits_sans = set(sans[sans].index.get_level_values(0))
    return types.where(~df["produit"].isin(produits_sans), "")


def surcout_bio(df=None, min_semaines=MIN_SEMAINES_BIO):
    """En grande surface : de combien le bio est-il plus cher que le conventionnel ?

    Comparaison à même semaine, même produit, même type de variété, même origine. Une ligne par produit :
    produit, prix_conv_median, prix_bio_median, surcout_median_pct, nb_semaines."""
    colonnes = ["produit", "prix_conv_median", "prix_bio_median", "surcout_median_pct", "nb_semaines"]
    prix = _prix_bio_hebdo(df)
    if prix.empty:
        return pd.DataFrame(columns=colonnes)
    gms = prix[prix["stade"] == STADE_RAYON]
    paires = gms.pivot_table(index=["semaine", "produit", "type_variete", "origine"], columns="bio", values="prix_ttc_kg")
    if True not in paires or False not in paires:
        return pd.DataFrame(columns=colonnes)
    paires = paires.rename(columns={True: "bio", False: "conv"}).dropna(subset=["bio", "conv"]).reset_index()
    paires["surcout_pct"] = (paires["bio"] / paires["conv"] - 1) * 100
    r = paires.groupby("produit").agg(prix_conv_median=("conv", "median"),
                                      prix_bio_median=("bio", "median"),
                                      surcout_median_pct=("surcout_pct", "median"),
                                      nb_semaines=("semaine", "nunique")).round(2).reset_index()
    r = r[r["nb_semaines"] >= min_semaines]
    return r[colonnes].sort_values("surcout_median_pct").reset_index(drop=True)


def magasin_bio_vs_gms(df=None, min_semaines=MIN_SEMAINES_BIO):
    """Pour un produit bio : moins cher en magasin spécialisé ou en grande surface ?

    Une ligne par produit : prix_gms_bio, prix_magasin_bio, ecart_median_pct (positif = magasin
    bio plus cher), part_semaines_magasin_moins_cher (en %), nb_semaines."""
    colonnes = ["produit", "prix_gms_bio", "prix_magasin_bio", "ecart_median_pct",
                "part_semaines_magasin_moins_cher", "nb_semaines"]
    prix = _prix_bio_hebdo(df)
    if prix.empty:
        return pd.DataFrame(columns=colonnes)
    bio = prix[prix["bio"]]
    paires = bio.pivot_table(index=["semaine", "produit", "type_variete", "origine"], columns="stade", values="prix_ttc_kg")
    if STADE_RAYON not in paires or STADE_BIO not in paires:
        return pd.DataFrame(columns=colonnes)
    paires = (paires.rename(columns={STADE_RAYON: "gms", STADE_BIO: "magasin"})
                    .dropna(subset=["gms", "magasin"]).reset_index())
    paires["ecart_pct"] = (paires["magasin"] / paires["gms"] - 1) * 100
    r = paires.groupby("produit").agg(
        prix_gms_bio=("gms", "median"), prix_magasin_bio=("magasin", "median"),
        ecart_median_pct=("ecart_pct", "median"),
        part_semaines_magasin_moins_cher=("ecart_pct", lambda s: (s < 0).mean() * 100),
        nb_semaines=("semaine", "nunique")).round(1).reset_index()
    r = r[r["nb_semaines"] >= min_semaines]
    return r[colonnes].sort_values("ecart_median_pct").reset_index(drop=True)


# ---------------------------------------------------------------------------
# Personne 4 : le pilote Rungis
# ---------------------------------------------------------------------------

def _dernier_fichier(motif):
    """Le fichier le plus récent de data/clean/ qui correspond au motif, ou None."""
    fichiers = sorted(glob.glob(os.path.join(DOSSIER_PROPRE, motif)), key=os.path.getmtime)
    return fichiers[-1] if fichiers else None


def rungis_pilote():
    """Les trois fichiers du pilote Rungis (personne 4), s'ils sont sur l'ordinateur.

    Renvoie un dict : cotations, couverture, representativite (DataFrames, vides si absents)
    et fichiers (les noms lus, pour citer la source)."""
    noms = {
        "cotations": "rungis_etude_*.csv",
        "couverture": "rungis_couverture_etude_*.csv",
        "representativite": "rungis_representativite_etude_*.csv",
    }
    resultat, fichiers = {}, []
    for cle, motif in noms.items():
        chemin = _dernier_fichier(motif)
        if chemin is None:
            resultat[cle] = pd.DataFrame()
            continue
        fichiers.append(os.path.basename(chemin))
        df = pd.read_csv(chemin)
        for col in ("date_debut", "semaine"):
            if col in df:
                df[col] = pd.to_datetime(df[col])
        resultat[cle] = df
    resultat["fichiers"] = fichiers
    return resultat


def resume_pilote(pilote):
    """Les 4 chiffres clés du pilote, recalculés à partir des fichiers (None si absents)."""
    couverture, bilan, cotations = pilote["couverture"], pilote["representativite"], pilote["cotations"]
    if couverture.empty:
        return None
    exacts = int((couverture["statut"] == "exact").sum())
    r = {"jours_exacts": exacts, "jours_demandes": len(couverture),
         "cotations": len(cotations), "ecart_median_pct": None, "ecart_p90_pct": None,
         "comparaisons": 0, "au_dessus_10_pct": 0}
    if not bilan.empty and "ecart_absolu_pct" in bilan:
        e = bilan["ecart_absolu_pct"].dropna()
        if len(e):
            r.update(ecart_median_pct=round(float(e.median()), 2),
                     ecart_p90_pct=round(float(e.quantile(0.9)), 2),
                     comparaisons=len(e), au_dessus_10_pct=int((e > 10).sum()))
    return r


def ecart_mercredi_par_produit(bilan):
    """Écart absolu médian du mercredi par produit (en %) : quels produits demandent de la prudence."""
    if bilan.empty or "ecart_absolu_pct" not in bilan:
        return pd.DataFrame(columns=["produit", "ecart_median_pct", "ecart_max_pct", "comparaisons"])
    e = bilan.dropna(subset=["ecart_absolu_pct"])
    return (e.groupby("produit").agg(ecart_median_pct=("ecart_absolu_pct", "median"),
                                     ecart_max_pct=("ecart_absolu_pct", "max"),
                                     comparaisons=("ecart_absolu_pct", "size"))
             .round(2).reset_index().sort_values("ecart_median_pct", ascending=False))


def ecart_gros_rayon_pilote(cotations, rayon=None):
    """Question 1 sur les semaines du pilote : Rungis (en TTC) contre grande surface.

    cotations : les cotations Rungis du pilote (format commun, prix_ttc_kg déjà en TTC)
    rayon     : les prix GMS (format commun) ; lus dans la base si None.
    Comparaison à même semaine, même produit, même origine, conventionnel, médiane par semaine.
    Rappel : l'écart n'est PAS la marge du magasin (transport, pertes, salaires)."""
    colonnes = ["produit", "origine", "semaine", "prix_gros", "prix_rayon", "ecart_pct", "coefficient"]
    if cotations.empty:
        return pd.DataFrame(columns=colonnes)
    gros = cotations[cotations["prix_ttc_kg"].gt(0)].copy()
    if "unite" in gros:
        gros = gros[gros["unite"] == "kg"]
    gros = gros[~gros["bio"].astype(str).str.lower().isin(["true", "1", "vrai"])]
    if rayon is None:
        if not base_existe():
            return pd.DataFrame(columns=colonnes)
        debut = pd.to_datetime(gros["date_debut"]).min() - pd.Timedelta(days=7)
        rayon = lire_prix(stade=STADE_RAYON, au_kg=True, debut=f"{debut:%Y-%m-%d}")
    if rayon.empty:
        return pd.DataFrame(columns=colonnes)
    rayon = rayon[rayon["prix_ttc_kg"].notna()].copy()
    rayon = rayon[~rayon["bio"].astype(str).str.lower().isin(["true", "1", "vrai"])]
    cle = ["produit", "origine", "semaine"]
    g = gros.assign(semaine=semaine(gros["date_debut"])).groupby(cle)["prix_ttc_kg"].median().rename("prix_gros")
    r = rayon.assign(semaine=semaine(rayon["date_debut"])).groupby(cle)["prix_ttc_kg"].median().rename("prix_rayon")
    paires = pd.concat([g, r], axis=1).dropna().reset_index()
    if paires.empty:
        return pd.DataFrame(columns=colonnes)
    paires["ecart_pct"] = ((paires["prix_rayon"] / paires["prix_gros"] - 1) * 100).round(1)
    paires["coefficient"] = (paires["prix_rayon"] / paires["prix_gros"]).round(2)
    paires[["prix_gros", "prix_rayon"]] = paires[["prix_gros", "prix_rayon"]].round(2)
    return paires[colonnes].sort_values(["produit", "origine", "semaine"]).reset_index(drop=True)
