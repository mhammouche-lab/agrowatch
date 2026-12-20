CATEGORIES = ["Fruits et légumes", "Viande", "Produits de la mer", "Lait, fromage et œufs", "Fleurs"]

ICONES_CATEGORIES = {
    "Fruits et légumes": "🥕",
    "Viande": "🥩",
    "Produits de la mer": "🐟",
    "Lait, fromage et œufs": "🧀",
    "Fleurs": "🌷",
}

COULEURS_CATEGORIES = {
    "Fruits et légumes": "#3E9B3A",
    "Viande": "#D2622A",
    "Produits de la mer": "#3C6E91",
    "Lait, fromage et œufs": "#F6B31B",
    "Fleurs": "#B5577E",
}

MARCHES = {
    2500: ("Produits de la mer", "France"),
    2501: ("Viande", "France"),
    2502: ("Fruits et légumes", "France"),
    2503: ("Fruits et légumes", "France"),
    2504: ("Lait, fromage et œufs", "France"),
    3026: ("Fruits et légumes", "France"),
    3027: ("Fruits et légumes", "France"),
    3028: ("Lait, fromage et œufs", "France"),
    3029: ("Viande", "France"),
    26: ("Fruits et légumes", "Strasbourg"),
    27: ("Fruits et légumes", "Strasbourg"),
    30: ("Fruits et légumes", "Avignon"),
    31: ("Fruits et légumes", "Nice"),
    52: ("Fruits et légumes", "Marseille"),
    66: ("Fruits et légumes", "Toulouse"),
    71: ("Fruits et légumes", "Bordeaux"),
    95: ("Fruits et légumes", "Lyon"),
    97: ("Fruits et légumes", "Lyon"),
    108: ("Fruits et légumes", "Lille"),
    110: ("Fruits et légumes", "Nantes"),
    513: ("Fruits et légumes", "Nantes"),
    123: ("Fruits et légumes", "Rungis"),
    201: ("Fruits et légumes", "Rungis"),
    3002: ("Fruits et légumes", "France"),
    121: ("Produits de la mer", "Rungis"),
    502: ("Produits de la mer", "Rungis"),
    503: ("Produits de la mer", "Rungis"),
    504: ("Produits de la mer", "Rungis"),
    505: ("Produits de la mer", "Rungis"),
    153: ("Viande", "Rungis"),
    156: ("Viande", "Rungis"),
    157: ("Viande", "Rungis"),
    158: ("Viande", "Rungis"),
    159: ("Viande", "Rungis"),
    162: ("Viande", "Rungis"),
    168: ("Viande", "Rungis"),
    122: ("Fleurs", "Rungis"),
    155: ("Lait, fromage et œufs", "Rungis"),
    1458: ("Lait, fromage et œufs", "Rungis"),
    3017: ("Lait, fromage et œufs", "France"),
}

VILLES = {
    "Rungis": (48.75, 2.35),
    "Lille": (50.63, 3.06),
    "Strasbourg": (48.58, 7.75),
    "Nantes": (47.22, -1.55),
    "Lyon": (45.70, 4.88),
    "Bordeaux": (44.84, -0.58),
    "Toulouse": (43.60, 1.44),
    "Avignon": (43.95, 4.81),
    "Marseille": (43.30, 5.37),
    "Nice": (43.70, 7.27),
}


def categorie(code):
    return MARCHES.get(int(code), ("Autres", "France"))[0]


def ville(code):
    return MARCHES.get(int(code), ("Autres", "France"))[1]
