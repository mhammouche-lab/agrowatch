"""
Thème visuel commun du dashboard : style « tableau de bord d'entreprise »,
moderne et sobre, aux couleurs de l'agriculture (vert forêt, blé, terre cuite).

Le thème Streamlit (couleurs de fond, polices, barre latérale) est dans .streamlit/config.toml.
Ici : les couleurs des graphiques Plotly et la mise en page (bandeau, cartes, sections).

Exemple dans une page :
    from dashboard.theme import COULEURS_PRODUITS, appliquer_theme, en_tete, mise_en_forme
    appliquer_theme()
    en_tete("Prix des fruits en grande surface", "Marché RNM 2503 · Détail GMS · € TTC / kg")
    fig = px.line(...)
    mise_en_forme(fig)
"""

import html
from contextlib import contextmanager
import os

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

from dashboard import motifs

DOSSIER_IMAGES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")

# --- Palette (style « motifs agricoles à plat ») ---------------------------------
ENCRE = "#15301F"         # texte (vert-noir)
ENCRE_CLAIRE = "#445749"  # légendes, axes
PAPIER = "#FBF8EF"        # fond de page (crème très léger)
CARTE = "#FFFFFF"         # fond des cartes
FILET = "#E4E6D8"         # traits fins, grilles
VERT_NUIT = "#0B4A24"     # barre latérale
VERT_FORET = "#1F5A2E"    # bandeau
VERT = "#3E9B3A"          # couleur principale (vert feuille, lisible sur blanc)
VERT_VIF = "#6CBF4B"      # vert vif des motifs
CITRON = "#9ACD4E"        # vert clair
SAUGE = "#3E9B3A"         # moins cher
TERRE_CUITE = "#D2622A"   # plus cher
BLE = "#F6B31B"           # jaune tournesol

# Une couleur par produit, proche de sa couleur réelle (mêmes couleurs sur toutes les pages)
COULEURS_PRODUITS = {
    "pomme": "#C0392B", "poire": "#9AAE3F", "clémentine": "#EE8A2C", "fraise": "#D63A55",
    "orange": "#F29E2E", "banane": "#E6C02E", "raisin": "#6C3F79", "kiwi": "#6E9B3D",
    "abricot": "#F0A04F", "pêche": "#EE8A6B", "nectarine": "#DC6A50", "prune": "#5B3D7B",
    "cerise": "#9B1B30", "framboise": "#C02E60", "noix": "#8A6540", "marron chataigne": "#6B4A2F",
    "litchi": "#D06F72",
    "tomate": "#D0372A", "pomme de terre": "#C29A5B", "oignon": "#B07D57", "carotte": "#EF7D23",
    "courgette": "#2E8B57", "poireau": "#86B26B",
}
AUTRES_COULEURS = ["#6CBF4B", "#F6B31B", "#1F5A2E", "#D2622A", "#3C6E91", "#9ACD4E"]

# Échelle « moins cher -> plus cher » (vert -> blanc cassé -> terre cuite)
ECHELLE_PRIX = [[0.0, "#4FA83D"], [0.5, "#F7F3E3"], [1.0, TERRE_CUITE]]

POLICE = "Poppins, Inter, -apple-system, Segoe UI, Helvetica Neue, Arial, sans-serif"
POLICE_TITRES = POLICE

# --- Gabarit Plotly ----------------------------------------------------------
pio.templates["agrowatch"] = go.layout.Template(layout=dict(
    font=dict(family=POLICE, size=13, color=ENCRE),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    colorway=AUTRES_COULEURS,
    margin=dict(l=8, r=8, t=36, b=8),
    hoverlabel=dict(bgcolor="white", bordercolor=FILET, font=dict(family=POLICE, color=ENCRE)),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0,
                title_text="", font=dict(color=ENCRE_CLAIRE)),
    xaxis=dict(showgrid=False, showline=True, linecolor=FILET, linewidth=1, ticks="",
               tickfont=dict(color=ENCRE_CLAIRE, size=12), title_text=""),
    yaxis=dict(showgrid=True, gridcolor=FILET, gridwidth=1, griddash="dot", zeroline=False,
               showline=False, tickfont=dict(color=ENCRE_CLAIRE, size=12),
               title_font=dict(color=ENCRE_CLAIRE, size=12)),
    bargap=0.28,
))
GABARIT = "agrowatch"


def couleurs_pour(produits):
    """Couleur de chaque produit (les produits inconnus prennent une couleur de secours)."""
    autres = iter(AUTRES_COULEURS * 5)
    return {p: COULEURS_PRODUITS.get(p) or next(autres) for p in produits}


def mise_en_forme(fig, hauteur=380):
    # Fonds et marges écrits en clair : sinon le thème Streamlit des graphiques les remplace
    fig.update_layout(template=GABARIT, height=hauteur, paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font_family=POLICE,
                      margin=dict(l=8, r=8, t=36, b=8))
    fig.update_xaxes(automargin=True, gridcolor=FILET)
    fig.update_yaxes(automargin=True, gridcolor=FILET)
    fig.update_traces(selector=dict(type="bar"), marker_line_width=0)
    return fig


# --- Mise en page --------------------------------------------------------------
_BANDE = motifs.en_url(motifs.mosaique(6, 2))           # 6 tuiles x 2 rangs (bandeau)
_FRISE = motifs.en_url(motifs.mosaique(6, 1, ["herbe", "ble", "collines", "verger", "mais", "sillons"]))

_CSS = f"""
<style>
  .block-container {{ max-width: 1240px; padding-top: 3.6rem; padding-bottom: 3rem; }}
  h1, h2, h3 {{ letter-spacing: -0.01em; color: {ENCRE}; }}

  /* Barre latérale : vert forêt, page active en jaune tournesol */
  [data-testid="stSidebar"] {{ background: {VERT_NUIT}; }}
  [data-testid="stSidebar"] [data-testid="stSidebarNavLink"] {{ border-radius: 8px; margin: 2px 0; }}
  [data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] {{ background: {BLE}; }}
  [data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] * {{
      color: {VERT_NUIT} !important; font-weight: 600; }}
  [data-testid="stSidebarHeader"] img {{ height: 2.6rem; max-width: 100%; }}
  [data-testid="stSidebarContent"]::after {{ content: ""; position: absolute; left: 0; right: 0; bottom: 0;
      height: 52px; background: {_FRISE} left center / auto 100% repeat-x; }}

  /* Bandeau d'en-tête : aplat vert forêt + bande de motifs */
  .aw-bandeau {{ display: grid; grid-template-columns: minmax(0, 1fr) clamp(120px, 30%, 360px); border-radius: 14px;
      overflow: hidden; margin-bottom: 1.6rem; background: {VERT_FORET}; color: #fff; }}
  .aw-bandeau .texte {{ padding: 1.8rem 2rem 1.7rem 2rem; }}
  .aw-bandeau .motifs {{ background: {_BANDE} left top / 360px 120px repeat; min-height: 120px; }}
  .aw-surtitre {{ display: inline-block; font-size: 0.72rem; letter-spacing: 0.12em; text-transform: uppercase;
      font-weight: 700; color: {VERT_NUIT}; background: {BLE}; padding: 0.28rem 0.7rem; border-radius: 6px; }}
  .aw-bandeau h1 {{ color: #fff !important; font-size: 2.1rem; font-weight: 800; margin: 0.8rem 0 0.35rem 0;
      padding: 0; line-height: 1.15; }}
  .aw-soustitre {{ color: #E4F1DA; font-size: 1.02rem; max-width: 46rem; line-height: 1.5; }}
  @media (max-width: 800px) {{ .aw-bandeau {{ grid-template-columns: 1fr; }}
      .aw-bandeau .motifs {{ height: 60px; min-height: 60px; background-size: 180px 60px; }} }}

  /* Sections : pastille jaune tournesol, chiffre vert foncé */
  .aw-section {{ display: flex; align-items: center; gap: 0.7rem; margin: 2.2rem 0 0.2rem 0; }}
  .aw-section .aw-num {{ flex: none; width: 2rem; height: 2rem; border-radius: 8px; display: grid;
      place-items: center; font-weight: 800; font-size: 0.95rem; color: {VERT_NUIT}; background: {BLE}; }}
  .aw-section .aw-num.aw-tuile {{ background-size: cover; }}
  .aw-section h3 {{ margin: 0; padding: 0; font-size: 1.25rem; font-weight: 700; }}
  .aw-explication {{ color: {ENCRE_CLAIRE}; font-size: 0.92rem; margin: 0.2rem 0 0.8rem 2.7rem; }}

  /* Cartes à plat : fond blanc, filet fin, bande de couleur en haut (vert / jaune en alternance) */
  [data-testid="stMetric"] {{ background: {CARTE}; border: 1px solid {FILET}; border-radius: 12px;
      padding: 1rem 1.2rem; border-top: 5px solid {VERT_VIF}; }}
  [data-testid="stColumn"]:nth-child(even) [data-testid="stMetric"] {{ border-top-color: {BLE}; }}
  [data-testid="stMetricLabel"] p {{ color: {ENCRE_CLAIRE}; font-size: 0.78rem; font-weight: 600;
      text-transform: uppercase; letter-spacing: 0.06em; }}
  [data-testid="stMetricValue"] {{ font-weight: 800; color: {ENCRE}; }}
  [data-testid="stPlotlyChart"] {{ background: {CARTE}; border: 1px solid {FILET}; border-radius: 12px;
      padding: 0.6rem 0.8rem 0.4rem 0.8rem; }}
  [data-testid="stDataFrame"] {{ border-radius: 12px; overflow: hidden; border: 1px solid {FILET}; }}
  [data-testid="stExpander"] details {{ background: {CARTE}; border-radius: 12px; }}
  [data-testid="stAlert"] {{ border-radius: 12px; }}
  [data-testid="stTabs"] [role="tab"] p {{ font-weight: 600; }}

  /* Cartes de l'accueil, avec une tuile de motif en icône */
  .aw-kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 1rem;
      margin: 0.4rem 0 0.6rem 0; }}
  .aw-kpi {{ background: {CARTE}; border: 1px solid {FILET}; border-top: 5px solid {VERT_VIF};
      border-radius: 12px; padding: 1.1rem 1.2rem; display: flex; gap: 0.9rem; align-items: flex-start; }}
  .aw-kpi:nth-child(even) {{ border-top-color: {BLE}; }}
  .aw-kpi .ico {{ flex: none; width: 3rem; height: 3rem; border-radius: 8px; overflow: hidden;
      display: grid; place-items: center; font-size: 1.3rem; background: #EEF6E6; }}
  .aw-kpi .ico svg {{ width: 100%; height: 100%; display: block; }}
  .aw-kpi .lib {{ color: {ENCRE_CLAIRE}; font-size: 0.74rem; font-weight: 600; text-transform: uppercase;
      letter-spacing: 0.06em; }}
  .aw-kpi .val {{ font-size: 1.65rem; font-weight: 800; color: {ENCRE}; line-height: 1.2; margin-top: 0.15rem; }}
  .aw-kpi .det {{ color: {ENCRE_CLAIRE}; font-size: 0.8rem; margin-top: 0.15rem; }}
  .aw-badge {{ display: inline-block; font-size: 0.72rem; font-weight: 700; padding: 0.1rem 0.5rem;
      border-radius: 6px; }}
  .aw-badge.ok {{ background: {VERT_VIF}; color: {VERT_NUIT}; }}
  .aw-badge.attente {{ background: {BLE}; color: {VERT_NUIT}; }}

  /* Bandeau de prix (cotes) */
  .aw-cotes {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; }}
  .aw-cote {{ background: {CARTE}; border: 1px solid {FILET}; border-top: 5px solid {VERT_VIF};
      border-radius: 12px; padding: 1rem 1.15rem; }}
  .aw-cote:nth-child(even) {{ border-top-color: {BLE}; }}
  .aw-cote .nom {{ font-weight: 600; display: flex; align-items: center; gap: 0.5rem; }}
  .aw-cote .pastille {{ width: 0.75rem; height: 0.75rem; border-radius: 50%; display: inline-block; }}
  .aw-cote .prix {{ font-size: 1.9rem; font-weight: 800; line-height: 1.15; margin: 0.35rem 0; }}
  .aw-cote .prix small {{ font-size: 0.85rem; font-weight: 500; color: {ENCRE_CLAIRE}; }}
  .aw-cote .ecart {{ display: inline-block; font-weight: 700; font-size: 0.8rem; padding: 0.15rem 0.55rem;
      border-radius: 6px; }}
  .aw-cote .detail {{ color: {ENCRE_CLAIRE}; font-size: 0.78rem; margin-top: 0.45rem; }}
  .aw-plus {{ color: #A3421A; background: #FBE3D6; }}
  .aw-moins {{ color: #2E7A2B; background: #E2F3D6; }}

  /* Pied de page */
  .aw-source {{ display: flex; gap: 0.6rem; align-items: flex-start; color: {ENCRE_CLAIRE}; font-size: 0.8rem;
      border-top: 1px solid {FILET}; padding-top: 1rem; margin-top: 2.6rem; }}
</style>
"""


@contextmanager
def chargement_cotations(message="Chargement des cotations…"):
    """Remplace les noms techniques des caches par un état de chargement accessible."""
    zone = st.empty()
    texte = html.escape(message)
    zone.html(f"""<div class="aw-chargement" role="status" aria-live="polite">
      <strong>{texte}</strong>
      <span class="aw-squelette" aria-hidden="true"></span>
      <span class="aw-squelette aw-squelette-graphique" aria-hidden="true"></span>
    </div><style>
      .aw-chargement {{display:grid;gap:.55rem;color:#244132;padding:1rem;
        border:1px solid #c0cdbb;border-radius:12px;background:#fffdf6;}}
      .aw-squelette {{display:block;border-radius:7px;background:#e3ecdc;height:1.4rem;max-width:45%;}}
      .aw-squelette-graphique {{max-width:none;height:4.5rem;background:
        repeating-linear-gradient(90deg,#e3ecdc 0,#e3ecdc 17%,#f4f7f0 18%,#f4f7f0 20%);}}
    </style>""")
    try:
        yield
    finally:
        zone.empty()


def appliquer_theme():
    """À appeler une fois en haut de chaque page."""
    st.logo(os.path.join(DOSSIER_IMAGES, "logo.svg"), size="large",
            icon_image=os.path.join(DOSSIER_IMAGES, "icone.svg"))
    st.markdown(_CSS, unsafe_allow_html=True)


def en_tete(titre, sous_titre, surtitre="AgroWatch · Observatoire des prix des fruits et légumes"):
    st.markdown(
        f'<div class="aw-bandeau"><div class="texte"><span class="aw-surtitre">{html.escape(surtitre)}</span>'
        f'<h1>{html.escape(titre)}</h1>'
        f'<div class="aw-soustitre">{html.escape(sous_titre)}</div></div>'
        f'<div class="motifs"></div></div>',
        unsafe_allow_html=True)


def section(numero, titre, explication=None):
    if numero:
        num = f'<span class="aw-num">{numero}</span>'
    else:
        num = (f'<span class="aw-num aw-tuile" style=\'background-image:'
               f'{motifs.en_url(motifs.tuile("ble"))}\'></span>')
    st.markdown(f'<div class="aw-section">{num}<h3>{html.escape(titre)}</h3></div>',
                unsafe_allow_html=True)
    if explication:
        st.markdown(f'<div class="aw-explication">{html.escape(explication)}</div>',
                    unsafe_allow_html=True)


def cartes_kpi(cartes):
    """Rangée de cartes « chiffre clé ».

    cartes : liste de dicts {libelle, valeur, motif (nom d'une tuile de dashboard/motifs.py)
             ou icone (emoji), detail (facultatif), badge (facultatif), badge_ok (True = vert, False = jaune)}
    """
    blocs = []
    for c in cartes:
        badge = ""
        if c.get("badge"):
            badge = (f' <span class="aw-badge {"ok" if c.get("badge_ok") else "attente"}">'
                     f'{html.escape(c["badge"])}</span>')
        detail = (f'<div class="det">{html.escape(c.get("detail", ""))}{badge}</div>'
                  if c.get("detail") or badge else "")
        icone = motifs.tuile(c["motif"]) if c.get("motif") else c.get("icone", "")
        blocs.append(f'<div class="aw-kpi"><div class="ico">{icone}</div><div>'
                     f'<div class="lib">{html.escape(c["libelle"])}</div>'
                     f'<div class="val">{html.escape(str(c["valeur"]))}</div>{detail}</div></div>')
    st.markdown(f'<div class="aw-kpis">{"".join(blocs)}</div>', unsafe_allow_html=True)


def cotes(lignes):
    """Bandeau de prix façon bulletin de marché, en cartes.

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
            f'<div class="prix">{format(l["prix"], ".2f").replace(".", ",")} € <small>/ kg</small></div>{ecart}'
            f'<div class="detail">{html.escape(l["detail"])}</div></div>')
    st.markdown(f'<div class="aw-cotes">{"".join(blocs)}</div>', unsafe_allow_html=True)


def source(texte):
    st.markdown(f'<div class="aw-source"><span>📄</span><span>{html.escape(texte)}</span></div>',
                unsafe_allow_html=True)
