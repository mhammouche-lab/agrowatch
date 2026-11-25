"""
Style commun des graphiques. Tout le monde l'utilise pour que la présentation
soit cohérente.

Exemple :
    from common.style import appliquer_style, finir_graphique, COULEURS
    appliquer_style()
    fig, ax = plt.subplots()
    ax.plot(df["date_debut"], df["prix_ttc_kg"], color=COULEURS["gms"])
    finir_graphique(ax, "Prix de la carotte en grande surface", "€ TTC / kg",
                    date_donnees="25/11/2026", nom_fichier="figures/carotte.png")
"""

import matplotlib.pyplot as plt
import seaborn as sns

# Une couleur par stade ou catégorie, toujours la même dans tout le projet
COULEURS = {
    "gms": "#2E7D5B",          # Détail grande surface : vert
    "bio": "#8BC34A",          # Bio / magasins bio : vert clair
    "gros": "#3F6FB5",         # Grossistes (Rungis) : bleu
    "import": "#E08E3C",       # Import : orange
    "france": "#2E7D5B",       # France : vert (comme GMS)
    "rappels": "#C0392B",      # Rappels : rouge
    "vente_directe": "#8E6BB5",  # Vente directe (Pricco) : violet
    "gris": "#9E9E9E",
}

# Palette pour les heatmaps (mois les moins chers) : du vert (pas cher) au rouge (cher)
PALETTE_HEATMAP = "RdYlGn_r"

# Pour Plotly : mêmes couleurs, même police
PLOTLY_TEMPLATE = "simple_white"


def appliquer_style():
    """À appeler une fois au début de chaque notebook."""
    sns.set_theme(style="whitegrid")
    plt.rcParams.update({
        "figure.figsize": (10, 5),
        "figure.dpi": 110,
        "font.size": 11,
        "axes.titlesize": 14,
        "axes.titleweight": "bold",
        "axes.spines.top": False,
        "axes.spines.right": False,
    })


def finir_graphique(ax, titre, axe_y, date_donnees, nom_fichier=None):
    """Ajoute le titre, l'axe Y et la mention de la source (obligatoire), puis enregistre."""
    ax.set_title(titre, loc="left")
    ax.set_ylabel(axe_y)
    ax.set_xlabel("")
    fig = ax.get_figure()
    # La licence du RNM demande de citer la source sur chaque graphique
    fig.text(0.01, 0.01, f"Source : FranceAgriMer - RNM, données récupérées le {date_donnees}",
             fontsize=8, color=COULEURS["gris"])
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    if nom_fichier:
        fig.savefig(nom_fichier, bbox_inches="tight")
