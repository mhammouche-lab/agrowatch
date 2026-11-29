"""
Thème visuel commun du dashboard : style « bulletin de marché ».

Le thème Streamlit (couleurs de fond, polices) est dans .streamlit/config.toml.
Ici : les couleurs des graphiques Plotly et quelques éléments de mise en page.

Exemple dans une page :
    from dashboard.theme import COULEURS_PRODUITS, appliquer_theme, en_tete, mise_en_forme
    appliquer_theme()
    en_tete("Prix des fruits en grande surface", "Marché RNM 2503 · Détail GMS · € TTC / kg")
    fig = px.line(...)
    mise_en_forme(fig)
"""

import html

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

# --- Palette -----------------------------------------------------------------
ENCRE = "#2A2622"        # texte
ENCRE_CLAIRE = "#6F665B"  # légendes, axes
PAPIER = "#F7F3EA"       # fond
FILET = "#D8CFBC"        # traits fins, grilles
VERT = "#2F5D3A"         # couleur principale
SAUGE = "#4F7F52"        # moins cher
TERRE_CUITE = "#B5562B"  # plus cher
BLE = "#C9A54C"          # accent

# Une couleur par produit, proche de sa couleur réelle (mêmes couleurs sur toutes les pages)
COULEURS_PRODUITS = {
    "pomme": "#A63D40", "poire": "#8A9A3B", "clémentine": "#E0812F", "fraise": "#C23B4E",
    "orange": "#E89B2D", "banane": "#D9B530", "raisin": "#6B3F69", "kiwi": "#6E8B3D",
    "abricot": "#E39B4F", "pêche": "#E5866B", "nectarine": "#D8674F", "prune": "#5B3D6B",
    "cerise": "#8E1F2F", "framboise": "#B02E57", "noix": "#7A5C3E", "marron chataigne": "#6B4A2F",
    "litchi": "#C96A6A",
    "tomate": "#C0392B", "pomme de terre": "#B08D57", "oignon": "#A67B5B", "carotte": "#E07B2F",
    "courgette": "#4F7F52", "poireau": "#7FA36B",
}
AUTRES_COULEURS = ["#2F5D3A", "#B5562B", "#C9A54C", "#5B7A99", "#7A5C3E", "#8A9A3B"]

# Échelle « moins cher -> plus cher » (sauge -> papier -> terre cuite)
ECHELLE_PRIX = [[0.0, SAUGE], [0.5, "#F3EEDF"], [1.0, TERRE_CUITE]]

POLICE = "Source Sans Pro, Helvetica Neue, Arial, sans-serif"
POLICE_TITRES = "Source Serif Pro, Georgia, serif"

# --- Gabarit Plotly ----------------------------------------------------------
pio.templates["agrowatch"] = go.layout.Template(layout=dict(
    font=dict(family=POLICE, size=13, color=ENCRE),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    colorway=AUTRES_COULEURS,
    margin=dict(l=10, r=10, t=30, b=10),
    hoverlabel=dict(bgcolor="white", bordercolor=FILET, font=dict(family=POLICE, color=ENCRE)),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0,
                title_text="", font=dict(color=ENCRE_CLAIRE)),
    xaxis=dict(showgrid=False, showline=True, linecolor=ENCRE_CLAIRE, ticks="outside",
               tickcolor=ENCRE_CLAIRE, ticklen=4, tickfont=dict(color=ENCRE_CLAIRE), title_text=""),
    yaxis=dict(showgrid=True, gridcolor=FILET, gridwidth=0.6, zeroline=False, showline=False,
               tickfont=dict(color=ENCRE_CLAIRE), title_font=dict(color=ENCRE_CLAIRE, size=12)),
))
GABARIT = "agrowatch"


def couleurs_pour(produits):
    """Couleur de chaque produit (les produits inconnus prennent une couleur de secours)."""
    autres = iter(AUTRES_COULEURS * 5)
    return {p: COULEURS_PRODUITS.get(p) or next(autres) for p in produits}


def mise_en_forme(fig, hauteur=380):
    fig.update_layout(template=GABARIT, height=hauteur)
    return fig


# --- Mise en page --------------------------------------------------------------
_CSS = f"""
<style>
  .block-container {{ max-width: 1150px; padding-top: 3.6rem; }}
  h1, h2, h3 {{ letter-spacing: -0.01em; }}
  .aw-surtitre {{ font-size: 0.78rem; letter-spacing: 0.12em; text-transform: uppercase;
                  color: {VERT}; font-weight: 600; margin-bottom: 0.2rem; }}
  .aw-soustitre {{ color: {ENCRE_CLAIRE}; font-size: 1.02rem; margin-top: -0.4rem; }}
  .aw-filet {{ border: none; border-top: 2px solid {ENCRE}; margin: 0.6rem 0 1.4rem 0; }}
  .aw-section {{ border-top: 1px solid {FILET}; padding-top: 0.4rem; margin-top: 1.6rem; }}
  .aw-section .aw-num {{ color: {TERRE_CUITE}; font-weight: 700; margin-right: 0.4rem; }}
  .aw-cotes {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
               border-top: 1px solid {FILET}; border-bottom: 1px solid {FILET}; }}
  .aw-cote {{ padding: 0.9rem 1rem 0.8rem 0; }}
  .aw-cote + .aw-cote {{ border-left: 1px solid {FILET}; padding-left: 1rem; }}
  .aw-cote .nom {{ font-weight: 600; display: flex; align-items: center; gap: 0.45rem; }}
  .aw-cote .pastille {{ width: 0.62rem; height: 0.62rem; border-radius: 50%; display: inline-block; }}
  .aw-cote .prix {{ font-family: {POLICE_TITRES}; font-size: 2.0rem; line-height: 1.15; margin: 0.25rem 0; }}
  .aw-cote .prix small {{ font-family: {POLICE}; font-size: 0.85rem; color: {ENCRE_CLAIRE}; }}
  .aw-cote .ecart {{ font-weight: 600; font-size: 0.92rem; }}
  .aw-cote .detail {{ color: {ENCRE_CLAIRE}; font-size: 0.8rem; }}
  .aw-plus {{ color: {TERRE_CUITE}; }}
  .aw-moins {{ color: {SAUGE}; }}
  .aw-source {{ color: {ENCRE_CLAIRE}; font-size: 0.8rem; border-top: 1px solid {FILET};
                padding-top: 0.5rem; margin-top: 2rem; }}
</style>
"""


def appliquer_theme():
    """À appeler une fois en haut de chaque page."""
    st.markdown(_CSS, unsafe_allow_html=True)


def en_tete(titre, sous_titre, surtitre="AgroWatch · Observatoire des prix des fruits et légumes"):
    st.markdown(f'<div class="aw-surtitre">{html.escape(surtitre)}</div>', unsafe_allow_html=True)
    st.title(titre)
    st.markdown(f'<div class="aw-soustitre">{html.escape(sous_titre)}</div><hr class="aw-filet">',
                unsafe_allow_html=True)


def section(numero, titre, explication=None):
    st.markdown(f'<div class="aw-section"></div>', unsafe_allow_html=True)
    st.subheader(f"{numero}. {titre}" if numero else titre)
    if explication:
        st.caption(explication)


def cotes(lignes):
    """Bandeau de prix façon bulletin de marché.

    lignes : liste de dicts {nom, couleur, prix, ecart_pct, detail}
    """
    blocs = []
    for l in lignes:
        if l["ecart_pct"] is None:
            ecart = '<span class="ecart">—</span>'
        else:
            classe = "aw-plus" if l["ecart_pct"] > 0 else "aw-moins"
            fleche = "▲" if l["ecart_pct"] > 0 else "▼"
            ecart = (f'<span class="ecart {classe}">{fleche} {abs(l["ecart_pct"]):.0f} % '
                     f'{"plus cher" if l["ecart_pct"] > 0 else "moins cher"} que d\'habitude</span>')
        blocs.append(
            f'<div class="aw-cote"><div class="nom"><span class="pastille" '
            f'style="background:{l["couleur"]}"></span>{html.escape(l["nom"])}</div>'
            f'<div class="prix">{l["prix"]:.2f} € <small>/ kg</small></div>{ecart}'
            f'<div class="detail">{html.escape(l["detail"])}</div></div>')
    st.markdown(f'<div class="aw-cotes">{"".join(blocs)}</div>', unsafe_allow_html=True)


def source(texte):
    st.markdown(f'<div class="aw-source">{html.escape(texte)}</div>', unsafe_allow_html=True)
