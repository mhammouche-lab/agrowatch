"""
Catégories propres pour les rappels (personne 5, semaine 2).

Le fichier brut a une colonne « risque » très détaillée (plus de 40 libellés différents,
parfois plusieurs séparés par « ; »). Pour les graphiques, on les regroupe en
7 grandes familles faciles à lire : c'est la colonne « type_risque ».

On ajoute aussi « famille » : le type de produit (pomme de terre, salade, champignon…),
trouvé avec des mots-clés dans le nom du produit. C'est une approximation : un produit
qui ne contient aucun mot-clé va dans « Autres ».

Utilisation :
    from api.categories import ajouter_categories
    df = ajouter_categories(df)     # ajoute les colonnes type_risque et famille

Tester vite (depuis le dossier du projet) :
    python api/categories.py
"""

import re
import unicodedata

import pandas as pd


def sans_accents(texte):
    """« Légumes » -> « legumes » : on compare les mots sans accents ni majuscules."""
    texte = unicodedata.normalize("NFKD", str(texte).lower())
    return "".join(lettre for lettre in texte if not unicodedata.combining(lettre))


def contient(texte, mots):
    """Vrai si un des mots-clés est au DÉBUT d'un mot du texte.

    \\b veut dire « début de mot » : « ail » trouve « ail confit » mais pas « taille »,
    et « salmonell » trouve « salmonella » comme « salmonellose »."""
    return any(re.search(r"\b" + re.escape(mot), texte) for mot in mots)


# ---------------------------------------------------------------------------
# 1. Type de risque
# ---------------------------------------------------------------------------
# L'ordre compte : on garde la PREMIÈRE famille dont un mot-clé apparaît.
# On met d'abord les risques pour la santé les plus directs (microbes, allergènes).
TYPES_RISQUE = [
    # (nom de la famille, mots-clés cherchés dans « risque » puis dans « motif »)
    ("Bactéries et virus",
     ["listeria", "salmonell", "clostridium", "botul", "e. coli", "escherichia", "norovirus",
      "hepatite", "contaminants biologiques", "microbio", "intoxication"]),
    ("Allergènes non déclarés",
     ["allerg", "gluten", "trace possible de lait", "arachide", "sesame", "fruits a coque"]),
    ("Pesticides",
     ["pesticide", "phytosanitaire", "lmr", "chlorpyrifos", "substances interdites", "oxyde d'ethylene"]),
    ("Toxines et contaminants chimiques",
     ["contaminants chimiques", "metaux lourds", "elements traces", "aflatoxine", "patuline", "datura",
      "alcaloide", "glycoalcaloide", "hydrocarbures", "additifs", "mycotoxine", "seuils de securite",
      "medicaments veterinaires"]),
    ("Corps étrangers",
     ["inertes", "verre", "metal", "plastique", "corps etranger", "insecte", "larve", "vers",
      "blessure", "etouffement"]),
    ("Emballage et conservation",
     ["defaut de fabrication", "etancheite", "conditionnement", "chaine du froid", "organoleptique",
      "moisissure", "dommages internes", "gout"]),
    ("Étiquetage et autres",
     ["etiquetage", "ogm", "environnemental", "autre risque"]),
]
AUTRE_TYPE = "Étiquetage et autres"

# Pour colorer les graphiques : une couleur fixe par famille (mêmes tons que le thème)
COULEURS_TYPES = {
    "Bactéries et virus": "#D2622A",
    "Allergènes non déclarés": "#F6B31B",
    "Pesticides": "#3E9B3A",
    "Toxines et contaminants chimiques": "#7A5195",
    "Corps étrangers": "#3C6E91",
    "Emballage et conservation": "#9ACD4E",
    "Étiquetage et autres": "#A8A89A",
}


def type_risque(risque, motif=""):
    """Renvoie la famille de risque d'un rappel, ex. « Pesticides ».

    On regarde d'abord la colonne officielle « risque ». Si elle ne dit rien d'utile
    (« autre risque » ou vide), on regarde aussi le texte libre du « motif »."""
    risque = sans_accents(risque)
    motif = sans_accents(motif)
    for texte in (risque, motif):
        if not texte.strip() or texte.strip() == "autre risque":
            continue
        for nom, mots in TYPES_RISQUE:
            if contient(texte, mots):
                return nom
    return AUTRE_TYPE


# ---------------------------------------------------------------------------
# 2. Famille de produit
# ---------------------------------------------------------------------------
# Ici aussi l'ordre compte : « chips de pommes de terre » doit aller dans « Produits
# transformés » avant « Pommes de terre ».
FAMILLES = [
    ("Légumes secs et graines",
     ["lentille", "haricots rouge", "haricots blanc", "haricots cornille", "pois chiche", "dal",
      "graine", "legumineuse", "cornille", "beans", "sesame", "quinoa", "soja", "feve"]),
    ("Fruits secs et à coque",
     ["datte", "raisins sec", "raisin sec", "sultanine", "figue sechee", "abricot sec", "noix",
      "noisette", "amande", "pistache", "cajou", "arachide", "cacahuete", "pruneau",
      "melange torrefie", "melange aperitif", "superfruits"]),
    ("Produits transformés",
     ["soupe", "sauce", "chips", "puree", "compote", "confiture", "marmelade", "jus", "plat",
      "bouchee", "pate de", "dessert", "surgele", "conserve", "confit", "marine", "seche", "dried",
      "deshydrat", "olive", "tapenade", "pesto", "tzatziki", "ratatouille", "taboule",
      "kimchi", "tartiner", "preparation", "lyophilis", "vegetal", "poelee", "pop-corn"]),
    ("Pommes de terre", ["pomme de terre", "pommes de terre", "patate", "potatoes"]),
    ("Champignons", ["champignon", "cepe", "girolle", "morille", "shiitake", "pleurote", "fungus", "enoki"]),
    ("Salades et herbes",
     ["salade", "mesclun", "laitue", "mache", "roquette", "feuille de chene", "batavia", "epinard", "jeunes pousses",
      "frisee", "amarante", "thym", "bouquet garni", "persil", "basilic", "coriandre", "menthe", "ciboulette", "herbe", "pousse"]),
    ("Fruits rouges", ["fraise", "framboise", "myrtille", "mure", "groseille", "cassis", "fruits rouges"]),
    ("Agrumes", ["citron", "lime", "orange", "clementine", "mandarine", "pamplemousse", "pomelo", "agrume"]),
    ("Fruits frais",
     ["pomme", "poire", "raisin", "melon", "pasteque", "peche", "abricot", "prune", "kiwi", "banane",
      "mangue", "ananas", "avocat", "figue", "grenade", "kaki", "pitaya", "pitahaya", "grenadille",
      "maracuja", "passion", "papaye", "pepino", "litchi", "baie", "tropical", "carambole", "mangoustan", "trauben", "fruit"]),
    ("Légumes frais",
     ["carotte", "tomate", "courgette", "concombre", "poireau", "oignon", "ail", "echalote", "chou",
      "brocoli", "haricot", "poivron", "aubergine", "potiron", "potimarron", "courge", "radis", "navet",
      "betterave", "celeri", "fenouil", "artichaut", "asperge", "mais", "taro", "piment", "gingembre",
      "salsifis", "pois", "feuilles de vigne", "weinblatter", "legume", "crudite"]),
]
AUTRE_FAMILLE = "Autres"


def famille_produit(produit):
    """Renvoie la famille d'un produit d'après son nom (mots-clés, approximatif)."""
    texte = sans_accents(produit)
    for nom, mots in FAMILLES:
        if contient(texte, mots):
            return nom
    return AUTRE_FAMILLE


# ---------------------------------------------------------------------------
# 3. Tout d'un coup sur un tableau pandas
# ---------------------------------------------------------------------------

def ajouter_categories(df):
    """Ajoute les colonnes type_risque et famille (si elles n'existent pas déjà)."""
    if {"type_risque", "famille"}.issubset(df.columns) and (df["type_risque"] != "").all():
        return df  # fichier déjà normalisé par scripts/normaliser_rappels.py
    df = df.copy()
    risques = df["risque"] if "risque" in df.columns else pd.Series("", index=df.index)
    motifs = df["motif"] if "motif" in df.columns else pd.Series("", index=df.index)
    df["type_risque"] = [type_risque(r, m) for r, m in zip(risques.fillna(""), motifs.fillna(""))]
    df["famille"] = [famille_produit(p) for p in df["produit"].fillna("")]
    return df


if __name__ == "__main__":
    # Petit essai à la main
    print(type_risque("listeria monocytogenes (agent responsable de la listériose)"))
    print(type_risque("autre risque", "présence de vers dans la framboise"))
    print(famille_produit("Chips de pommes de terre artisanales"))
    print(famille_produit("mache 125g"))
