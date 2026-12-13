"""
Règles de nettoyage communes. Tout le monde découpe les libellés avec la même
fonction, pour que les données de chacun s'assemblent sans surprise.

Exemple :
    from common.nettoyage import nettoyer
    df_propre = nettoyer(df_brut)   # df_brut = sortie de recuperer_historique()

Si un libellé est mal découpé, on corrige ICI (et on prévient le groupe),
jamais dans son propre notebook.
"""

import re

import pandas as pd

TVA_FRUITS_LEGUMES = 0.055  # TVA à 5,5 % sur les produits alimentaires (fruits, légumes, viande, poisson, œufs...)
TVA_FLEURS = 0.10           # TVA à 10 % sur les fleurs et plantes ornementales
CODES_FLEURS = {122, 170, 600}  # marchés RNM de fleurs (Rungis 122 et 170, muguet nantais 600)

# Lignes qui ne sont pas des prix : par exemple "PORC I.M.R.2003 (indice)" (une base 100)
MOTIF_PAS_UN_PRIX = re.compile(r"\bindice\b", re.IGNORECASE)

# Provenances qu'on sait reconnaître. On cherche la plus longue d'abord.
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


def _nom_unite(texte_unite):
    """ "pièce" -> "pièce", "cdt 4" -> "lot de 4", "kg" -> "kg", "5 fruits" -> "5 fruits" """
    texte_unite = texte_unite.strip().lower()
    lot = re.fullmatch(r"cdt\s*(\d+)", texte_unite)
    if lot:
        return f"lot de {lot.group(1)}"
    return texte_unite


def decouper_libelle(libelle, unite_defaut="kg"):
    """Découpe un libellé RNM en morceaux.

    "CAROTTE France lavée biologique" ->
        produit="carotte", variete="", provenance="France", origine="France",
        bio=True, conditionnement="", unite="kg"

    unite_defaut : l'unité écrite en haut du tableau ("100 pièces" pour les œufs de Rungis,
    "10 tiges" pour les fleurs). Une unité écrite dans le libellé reste prioritaire.
    """
    texte = " ".join(libelle.split())

    # 1. Unité : celle de l'en-tête du tableau (le kg le plus souvent), sauf mention entre parenthèses
    unite = _nom_unite(unite_defaut) if unite_defaut else "kg"
    trouve = MOTIF_UNITE.search(texte)
    if trouve:
        unite = _nom_unite(trouve.group(1))
        texte = " ".join(MOTIF_UNITE.sub("", texte).split())

    # 2. Produit : les premiers mots écrits en MAJUSCULES ("POMME DE TERRE")
    mots = texte.split(" ")
    mots_produit = []
    for mot in mots:
        # On s'arrête aussi sur un mot avec un point, comme "U.E." (une provenance),
        # et sur les labels ou zones écrits en majuscules ("NOIX AOP Grenoble" -> produit "noix",
        # "KIWI UE (hors Fr.)" -> produit "kiwi")
        if (mot.isupper() and any(c.isalpha() for c in mot) and "." not in mot
                and mot not in ("AOP", "AOC", "IGP", "UE")):
            mots_produit.append(mot)
        else:
            break
    produit = " ".join(mots_produit).lower()
    reste = " ".join(mots[len(mots_produit):])

    # 3. Provenance : on cherche un pays connu dans le reste du libellé
    provenance, origine, position = "", "inconnue", None
    for nom in sorted(PROVENANCES_FRANCE + PROVENANCES_IMPORT, key=len, reverse=True):
        trouve = re.search(r"(?<!\w)" + re.escape(nom) + r"(?!\w)", reste)
        if trouve:
            provenance = nom
            origine = "France" if nom in PROVENANCES_FRANCE else "Import"
            position = trouve.start()
            break

    # 4. Variété : ce qui est écrit entre le produit et la provenance
    variete = reste[:position].strip() if position is not None else ""

    # 5. Bio : le mot "biologique" dans le libellé
    bio = "biologique" in texte.lower()

    # 6. Conditionnement : vrac, sachet, filet...
    conditionnement = ""
    for nom, motif in CONDITIONNEMENTS.items():
        if re.search(r"(?<!\w)(?:" + motif + r")(?!\w)", reste.lower()):
            conditionnement = nom
            break

    return {
        "produit": produit,
        "variete": variete,
        "provenance": provenance,
        "origine": origine,
        "bio": bio,
        "conditionnement": conditionnement,
        "unite": unite,
    }


def nettoyer(df_brut):
    """Transforme le CSV brut du scraper en table propre (format de common/schema.md)."""
    df = df_brut.copy()

    # Retirer les lignes qui ne sont pas des prix (indices)
    df = df[~df["libelle_brut"].str.contains(MOTIF_PAS_UN_PRIX, na=False)]

    # Découper chaque libellé et ajouter les nouvelles colonnes.
    # L'unité de l'en-tête (unite_page) sert d'unité par défaut ; vide -> kg, comme avant.
    unites_page = df["unite_page"] if "unite_page" in df else pd.Series("kg", index=df.index)
    morceaux = pd.DataFrame(
        [decouper_libelle(libelle, unite if isinstance(unite, str) and unite else "kg")
         for libelle, unite in zip(df["libelle_brut"], unites_page)],
        index=df.index, columns=["produit", "variete", "provenance", "origine", "bio", "conditionnement", "unite"])
    df = pd.concat([df, morceaux], axis=1)

    # Prix TTC au kg : seulement si le prix est bien au kg. TVA à 10 % pour les fleurs, 5,5 % sinon.
    est_au_kg = df["unite"] == "kg"
    tva = df["code_marche"].astype(int).isin(CODES_FLEURS).map({True: TVA_FLEURS, False: TVA_FRUITS_LEGUMES})
    coef = (1 + tva).where(df["taxe"] == "HT", 1.0).where(df["taxe"].isin(["HT", "TTC"]))
    df["prix_ttc_kg"] = (df["prix_moyen"] * coef).where(est_au_kg).round(2)

    df["date_debut"] = pd.to_datetime(df["date_debut"])
    df["source"] = "FranceAgriMer - RNM"

    # Une absence reste une absence : on ne remplace jamais un prix vide par 0
    df = df.drop_duplicates(subset=["date_debut", "code_marche", "libelle_brut"])

    colonnes = [
        "date_debut", "code_marche", "marche", "stade", "produit", "variete",
        "provenance", "origine", "bio", "conditionnement", "unite", "taxe",
        "prix_moyen", "prix_min", "prix_max", "prix_ttc_kg", "libelle_brut",
        "source", "date_recuperation",
    ]
    return df[colonnes]
