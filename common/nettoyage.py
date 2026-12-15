"""
Nettoyage commun : tout le monde découpe les libellés avec les mêmes règles, pour que les
données de chacun s'assemblent sans surprise.

Exemple :
    from common.nettoyage import nettoyer
    df_propre = nettoyer(df_brut)   # df_brut = les lignes du scraper (common/scraper_rnm.py)

Le principe : le site écrit tout dans un seul texte, le libellé. On le découpe en morceaux.
    "POMME DE TERRE de conservation France vrac (le kg)"
        unite           = "kg"               entre parenthèses, sinon l'unité de l'en-tête du tableau
        produit         = "pomme de terre"   les premiers mots en MAJUSCULES
        provenance      = "France"           un pays connu -> origine "France" ou "Import"
        variete         = "de conservation"  ce qui est entre le produit et le pays
        bio             = False              le mot « biologique »
        conditionnement = "vrac"             vrac, sachet, filet, barquette...
Puis on calcule le prix TTC au kg, pour pouvoir comparer tous les prix entre eux.

Si un libellé est mal découpé, on corrige ICI (et on prévient le groupe),
jamais dans son propre notebook.
"""

import re

import pandas as pd

# ---------------------------------------------------------------------------
# Les règles
# ---------------------------------------------------------------------------

TVA_FRUITS_LEGUMES = 0.055  # TVA à 5,5 % sur les produits alimentaires (fruits, légumes, viande, poisson, œufs...)
TVA_FLEURS = 0.10           # TVA à 10 % sur les fleurs et plantes ornementales
CODES_FLEURS = {122, 170, 600}  # marchés RNM de fleurs (Rungis 122 et 170, muguet nantais 600)

# Lignes qui ne sont pas des prix : par exemple "PORC I.M.R.2003 (indice)" (une base 100)
MOTIF_PAS_UN_PRIX = re.compile(r"\bindice\b", re.IGNORECASE)

# Provenances qu'on sait reconnaître
PROVENANCES_FRANCE = [
    "France", "Corse", "Antilles", "Guadeloupe", "Martinique", "Réunion",
    "Grenoble",  # "NOIX AOP Grenoble" : l'AOP est française
]
PROVENANCES_IMPORT = [
    "Import", "hors Fr.", "hors UE", "U.E.", "Afrique", "Amérique", "Espagne", "Italie", "Portugal", "Maroc", "Belgique",
    "Pays-Bas", "Allemagne", "Pologne", "Grèce", "Turquie", "Israël",
    "Afrique du Sud", "Chili", "Argentine", "Brésil", "Pérou", "Colombie",
    "Equateur", "Costa Rica", "Côte d'Ivoire", "Nouvelle-Zélande", "Sénégal",
    "Egypte", "Tunisie", "Mexique", "Inde", "Chine",
]
# On cherche le nom le plus long d'abord : "Afrique du Sud" avant "Afrique"
PROVENANCES = sorted(PROVENANCES_FRANCE + PROVENANCES_IMPORT, key=len, reverse=True)

# Mots en majuscules qui ne font pas partie du nom du produit ("NOIX AOP Grenoble", "KIWI UE")
PAS_DANS_LE_PRODUIT = ("AOP", "AOC", "IGP", "UE")

# Unité écrite entre parenthèses : "(la pièce)", "(le cdt 4)", "(les 5 fruits)"...
# Toute parenthèse qui commence par le / la / les / l' donne l'unité du prix.
# Les autres parenthèses, comme "(hors Victoria)" ou "(hors Fr.)", ne sont pas des unités.
# Il faut un espace après le / la / les (ou une apostrophe après l') : "(langue)" n'est pas une unité.
MOTIF_UNITE = re.compile(r"\((?:(?:les|le|la)\s+|l')\s*([^)]*)\)", re.IGNORECASE)

# Conditionnements : nom affiché -> motif cherché ("barq." = barquette)
CONDITIONNEMENTS = {
    "vrac": r"vrac", "sachet": r"sachet", "filet": r"filet", "colis": r"colis",
    "sac": r"sac", "barquette": r"barquette|barq", "botte": r"botte", "cdt": r"cdt",
}

# Colonnes ajoutées par le découpage, puis colonnes de la table propre (common/schema.md)
COLONNES_DECOUPAGE = ["produit", "variete", "provenance", "origine", "bio", "conditionnement", "unite"]
COLONNES_PROPRES = [
    "date_debut", "code_marche", "marche", "stade", "produit", "variete",
    "provenance", "origine", "bio", "conditionnement", "unite", "taxe",
    "prix_moyen", "prix_min", "prix_max", "prix_ttc_kg", "libelle_brut",
    "source", "date_recuperation",
]


# ---------------------------------------------------------------------------
# Découper un libellé, morceau par morceau
# ---------------------------------------------------------------------------

def nom_unite(texte_unite):
    """ "pièce" -> "pièce", "cdt 4" -> "lot de 4", "kg" -> "kg", "5 fruits" -> "5 fruits" """
    texte_unite = texte_unite.strip().lower()
    lot = re.fullmatch(r"cdt\s*(\d+)", texte_unite)
    return f"lot de {lot.group(1)}" if lot else texte_unite


def trouver_unite(texte, unite_defaut):
    """L'unité entre parenthèses, sinon celle de l'en-tête du tableau.
    Renvoie (unité, texte sans la parenthèse de l'unité)."""
    trouve = MOTIF_UNITE.search(texte)
    if trouve is None:
        return (nom_unite(unite_defaut) if unite_defaut else "kg"), texte
    return nom_unite(trouve.group(1)), " ".join(MOTIF_UNITE.sub("", texte).split())


def est_un_mot_du_produit(mot):
    """Un mot en MAJUSCULES, sans point ("U.E." est une provenance), et pas un label ("AOP")."""
    return (mot.isupper() and any(c.isalpha() for c in mot) and "." not in mot
            and mot not in PAS_DANS_LE_PRODUIT)


def trouver_produit(texte):
    """Les premiers mots en MAJUSCULES : "POMME DE TERRE de conservation" -> "pomme de terre".
    Renvoie (produit, reste du libellé)."""
    mots = texte.split(" ")
    nb_mots = 0
    while nb_mots < len(mots) and est_un_mot_du_produit(mots[nb_mots]):
        nb_mots += 1
    return " ".join(mots[:nb_mots]).lower(), " ".join(mots[nb_mots:])


def trouver_provenance(reste):
    """Le premier pays connu trouvé dans le reste du libellé.
    Renvoie (provenance, origine "France"/"Import"/"inconnue", position du pays ou None)."""
    for nom in PROVENANCES:
        trouve = re.search(r"(?<!\w)" + re.escape(nom) + r"(?!\w)", reste)
        if trouve:
            origine = "France" if nom in PROVENANCES_FRANCE else "Import"
            return nom, origine, trouve.start()
    return "", "inconnue", None


def trouver_conditionnement(reste):
    """vrac, sachet, filet... ou "" s'il n'y en a pas."""
    for nom, motif in CONDITIONNEMENTS.items():
        if re.search(r"(?<!\w)(?:" + motif + r")(?!\w)", reste.lower()):
            return nom
    return ""


def decouper_libelle(libelle, unite_defaut="kg"):
    """Découpe un libellé RNM en morceaux.

    "CAROTTE France lavée biologique" ->
        produit="carotte", variete="", provenance="France", origine="France",
        bio=True, conditionnement="", unite="kg"

    unite_defaut : l'unité écrite en haut du tableau ("100 pièces" pour les œufs de Rungis,
    "10 tiges" pour les fleurs). Une unité écrite dans le libellé reste prioritaire.
    """
    texte = " ".join(libelle.split())
    unite, texte = trouver_unite(texte, unite_defaut)
    produit, reste = trouver_produit(texte)
    provenance, origine, position = trouver_provenance(reste)
    return {
        "produit": produit,
        "variete": reste[:position].strip() if position is not None else "",  # entre produit et pays
        "provenance": provenance,
        "origine": origine,
        "bio": "biologique" in texte.lower(),
        "conditionnement": trouver_conditionnement(reste),
        "unite": unite,
    }


# ---------------------------------------------------------------------------
# Nettoyer tout le tableau
# ---------------------------------------------------------------------------

def prix_ttc_au_kg(df):
    """Prix TTC au kg, seulement pour les prix au kg (sinon vide).
    Prix HT : on ajoute la TVA (10 % pour les fleurs, 5,5 % sinon). Taxe inconnue : vide."""
    tva = df["code_marche"].astype(int).isin(CODES_FLEURS).map({True: TVA_FLEURS, False: TVA_FRUITS_LEGUMES})
    coef = (1 + tva).where(df["taxe"] == "HT", 1.0)   # déjà TTC : on ne change rien
    coef = coef.where(df["taxe"].isin(["HT", "TTC"]))  # ni HT ni TTC : pas de prix
    return (df["prix_moyen"] * coef).where(df["unite"] == "kg").round(2)


def nettoyer(df_brut):
    """Transforme le CSV brut du scraper en table propre (format de common/schema.md)."""
    df = df_brut.copy()

    # 1. Retirer les lignes qui ne sont pas des prix (les « indices »)
    df = df[~df["libelle_brut"].str.contains(MOTIF_PAS_UN_PRIX, na=False)]

    # 2. Découper chaque libellé. L'unité de l'en-tête du tableau (unite_page) sert d'unité
    #    par défaut ; si elle est vide : kg.
    unites_page = df["unite_page"] if "unite_page" in df else pd.Series("kg", index=df.index)
    morceaux = [decouper_libelle(libelle, unite if isinstance(unite, str) and unite else "kg")
                for libelle, unite in zip(df["libelle_brut"], unites_page)]
    df = pd.concat([df, pd.DataFrame(morceaux, index=df.index, columns=COLONNES_DECOUPAGE)], axis=1)

    # 3. Prix TTC au kg, pour comparer les prix entre eux
    df["prix_ttc_kg"] = prix_ttc_au_kg(df)

    # 4. Dates, source, doublons. Une absence reste une absence : un prix vide n'est jamais remplacé par 0
    df["date_debut"] = pd.to_datetime(df["date_debut"])
    df["source"] = "FranceAgriMer - RNM"
    df = df.drop_duplicates(subset=["date_debut", "code_marche", "libelle_brut"])

    return df[COLONNES_PROPRES]
