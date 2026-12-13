"""
Habillage « moderne » du dashboard AgroWatch (personne 5).

Mêmes couleurs, même logo et mêmes motifs que dashboard/theme.py, avec une mise en page
de tableau de bord professionnel :
    - tout l'habillage par défaut de Streamlit est masqué (en-tête, menu, pied de page) ;
    - barre latérale blanche : logo, rubriques du menu, carte « état des données » en bas ;
    - barre du haut : titre de la page, recherche, lien vers la source ;
    - en-tête de page en carte blanche (texte à gauche, image des motifs à droite) + cartes de chiffres clés ;
    - fond neutre, cartes blanches arrondies, ombre légère, onglets en contrôle segmenté ;
    - typographie Inter partout, espacements multiples de 8 px ;
    - graphiques Plotly épurés (axes discrets, grille légère).

Pourquoi un fichier à part ? dashboard/theme.py appartient au groupe : on ne le modifie pas.
Ce fichier ajoute du CSS par-dessus et « enveloppe » mise_en_forme() pour les graphiques.
Il est appelé dans dashboard/app.py, donc il s'applique à toutes les pages.
"""

import base64
import html
import os
import sys

import streamlit as st

from dashboard import motifs, theme

# ---------------------------------------------------------------------------
# Palette : les couleurs du thème, plus des gris neutres
# ---------------------------------------------------------------------------
ACCENT = theme.VERT_FORET   # #1F5A2E : la seule couleur d'accent (liens actifs, boutons)
ACCENT_CLAIR = "#EAF3E6"    # fond très clair de l'accent
FOND = "#F4F6F3"            # fond de page
SURFACE = "#FFFFFF"         # cartes
TRAIT = "#E7EAE5"           # traits de 1 px
TEXTE = "#141F17"           # texte principal
TEXTE_2 = "#5B675E"         # texte secondaire
TEXTE_3 = "#8C968E"         # axes, aides
POLICE = "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
MENU = 256                  # largeur de la barre latérale (px)

# Gardés pour les autres fichiers de la personne 5
OMBRE = "0 1px 2px rgba(16, 24, 20, .04), 0 2px 8px rgba(16, 24, 20, .04)"
RAYON = "16px"

# Étiquettes pastel : (fond, texte)
TONS = {
    "vert": ("#E6F2E1", "#24621F"),
    "jaune": ("#FDF1D2", "#8A5A00"),
    "orange": ("#FBE6DA", "#9A3E14"),
    "bleu": ("#E3EDF5", "#2F5C7E"),
    "violet": ("#EEE7F4", "#5E3D78"),
    "gris": ("#EEF0EC", "#4A554C"),
}

# Petites icônes au trait (24 x 24), pour les cartes de chiffres clés
_TRAITS = {
    "graphique": '<path d="M4 19h16"/><path d="M7 15l4-4 3 3 5-6"/>',
    "couches": '<path d="M12 4l8 4-8 4-8-4 8-4z"/><path d="M4 12l8 4 8-4"/><path d="M4 16l8 4 8-4"/>',
    "alerte": '<path d="M12 4l9 16H3L12 4z"/><path d="M12 10v4"/><path d="M12 17h.01"/>',
    "calendrier": '<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M4 10h16M9 3v4M15 3v4"/>',
    "panier": '<path d="M4 9h16l-2 10H6L4 9z"/><path d="M9 9l3-5 3 5"/>',
    "feuille": '<path d="M5 19c0-8 5-14 14-14 0 9-6 14-14 14z"/><path d="M5 19l7-7"/>',
    "boussole": '<circle cx="12" cy="12" r="8"/><path d="M15 9l-2 4-4 2 2-4 4-2z"/>',
    "curseurs": '<path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="17" r="2"/>',
}
ICONES_STATS = ["graphique", "couches", "alerte", "calendrier"]


def icone(nom, couleur=None, taille=18):
    """Icône au trait en SVG (voir _TRAITS)."""
    return (f'<svg width="{taille}" height="{taille}" viewBox="0 0 24 24" fill="none" '
            f'stroke="{couleur or ACCENT}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
            f'{_TRAITS.get(nom, _TRAITS["graphique"])}</svg>')


_ICI = os.path.dirname(os.path.abspath(__file__))


def _image(nom):
    """Une image du dossier assets/ en data URL (pour le CSS)."""
    with open(os.path.join(_ICI, "assets", nom), "rb") as f:
        return "data:image/svg+xml;base64," + base64.b64encode(f.read()).decode()


def _logo_texte_fonce():
    """Le même logo, avec « Agro » en vert foncé pour les fonds blancs."""
    with open(os.path.join(_ICI, "assets", "logo.svg"), encoding="utf-8") as f:
        svg = f.read().replace('fill="#FFFFFF"', f'fill="{theme.VERT_NUIT}"')
    svg = svg.replace('<tspan fill="#F6B31B">', f'<tspan fill="{theme.VERT}">')
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


ICONE = _image("icone.svg")
LOGO_FONCE = _logo_texte_fonce()
BANNIERE = motifs.en_url(motifs.mosaique(6, 2))

_CARTE = f"background: {SURFACE}; border: 1px solid {TRAIT} !important; border-radius: {RAYON}; box-shadow: {OMBRE};"

_CSS = f"""
<style>
  /* ============ 1. On masque l'habillage par défaut de Streamlit ============ */
  [data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"],
  [data-testid="stStatusWidget"], #MainMenu, footer, [data-testid="stAppDeployButton"],
  [data-testid="stSidebarCollapseButton"], [data-testid="stSidebarCollapsedControl"],
  [data-testid="stSidebarHeader"] {{ display: none !important; }}

  /* ============ 2. Base : fond, police, tailles ============ */
  html, body, .stApp, .stApp * {{ font-family: {POLICE}; }}
  .stApp [data-testid="stIconMaterial"] {{ font-family: "Material Symbols Rounded" !important; }}
  .stApp {{ background: {FOND}; color: {TEXTE}; }}
  .stApp h1, .stApp h2, .stApp h3, .stApp h4 {{ font-family: {POLICE} !important; color: {TEXTE};
      letter-spacing: -0.02em; font-weight: 600 !important; }}
  .stApp p, .stApp li {{ font-size: 0.92rem; }}
  .stApp a {{ color: {ACCENT}; }}
  .stApp .block-container {{ max-width: 1480px; padding: 0 32px 64px 32px; }}
  /* les blocs qui ne contiennent que du CSS ne doivent pas prendre de place */
  .stApp [data-testid="stElementContainer"]:has(style),
  .stApp [data-testid="stElementContainer"]:has(> [data-testid="stEmpty"]) {{ display: none; }}
  .stApp [data-testid="stMain"] {{ padding-left: {MENU}px; }}

  /* ============ 3. Barre latérale blanche : logo, rubriques, carte d'état en bas ============ */
  .stApp section[data-testid="stSidebar"] {{ position: fixed !important; top: 0; left: 0; bottom: 0;
      z-index: 999990; width: {MENU}px !important; min-width: {MENU}px !important; max-width: {MENU}px !important;
      background: {SURFACE}; border-right: 1px solid {TRAIT}; transform: none !important; box-shadow: none; }}
  .stApp [data-testid="stSidebarContent"] {{ padding: 72px 0 0 0 !important; background: {SURFACE};
      background-image: url("{LOGO_FONCE}"); background-repeat: no-repeat; background-size: 150px auto;
      background-position: 20px 16px; }}
  .stApp [data-testid="stSidebarContent"]::after {{ display: none !important; }}
  .stApp [data-testid="stSidebarUserContent"] {{ padding: 0 !important; }}
  .stApp [data-testid="stSidebarNav"] {{ padding: 0 12px !important; }}
  .stApp [data-testid="stSidebarNavSeparator"] {{ display: none !important; }}
  .stApp [data-testid="stSidebarNavItems"] {{ padding: 0 !important; margin: 0; max-height: none; }}
  .stApp [data-testid="stNavSectionHeader"] {{ margin: 20px 0 6px 0; padding: 0 12px; }}
  .stApp [data-testid="stNavSectionHeader"], .stApp [data-testid="stNavSectionHeader"] * {{
      color: {TEXTE_3} !important; font-size: 0.7rem !important; font-weight: 600 !important;
      text-transform: uppercase; letter-spacing: 0.08em; }}
  .stApp [data-testid="stSidebarNavLink"] {{ height: 40px; border-radius: 10px; margin: 2px 0;
      padding: 0 10px !important; gap: 10px; white-space: nowrap; }}
  .stApp [data-testid="stSidebarNavLink"] [data-testid="stIconMaterial"] {{ font-size: 20px !important;
      color: {TEXTE_3} !important; }}
  .stApp [data-testid="stSidebarNavLink"] span[label] p {{ color: {TEXTE_2} !important;
      font-size: 0.9rem; font-weight: 500; }}
  .stApp [data-testid="stSidebarNavLink"]:hover {{ background: #F2F4F1 !important; }}
  .stApp [data-testid="stSidebarNavLink"][aria-current="page"] {{ background: {ACCENT_CLAIR} !important; }}
  .stApp [data-testid="stSidebarNavLink"][aria-current="page"] [data-testid="stIconMaterial"],
  .stApp [data-testid="stSidebarNavLink"][aria-current="page"] span[label] p {{ color: {ACCENT} !important;
      font-weight: 600; }}
  .p5-etat-carte {{ position: fixed; left: 16px; bottom: 16px; width: {MENU - 32}px; box-sizing: border-box;
      background: {FOND}; border: 1px solid {TRAIT}; border-radius: 14px; padding: 14px 16px; }}
  .p5-etat-carte .t {{ display: flex; align-items: center; gap: 8px; font-weight: 600; font-size: 0.86rem;
      color: {TEXTE}; }}
  .p5-etat-carte .point {{ width: 8px; height: 8px; border-radius: 50%; background: {theme.VERT};
      box-shadow: 0 0 0 3px {ACCENT_CLAIR}; }}
  .p5-etat-carte .d {{ color: {TEXTE_2}; font-size: 0.8rem; margin-top: 4px; line-height: 1.45; }}

  /* ============ 4. Barre du haut (conteneur « p5-topbar ») ============ */
  .stApp .st-key-p5-topbar {{ position: sticky; top: 0; z-index: 1000; background: rgba(244, 246, 243, .86);
      backdrop-filter: saturate(180%) blur(10px); margin: 0 -32px 8px -32px; padding: 14px 32px; gap: 0;
      width: calc(100% + 64px) !important; max-width: none !important; }}
  .p5-titre-page {{ display: flex; flex-direction: column; justify-content: center; height: 44px; }}
  .p5-titre-page .fil {{ color: {TEXTE_3}; font-size: 0.78rem; }}
  .p5-titre-page .nom {{ color: {TEXTE}; font-size: 1.05rem; font-weight: 600; letter-spacing: -0.01em; }}
  .p5-actions {{ display: flex; justify-content: flex-end; align-items: center; gap: 8px; height: 44px; }}
  .p5-actions a {{ display: inline-flex; align-items: center; gap: 6px; height: 36px; padding: 0 14px;
      background: {SURFACE}; border: 1px solid {TRAIT}; border-radius: 10px; color: {TEXTE_2} !important;
      font-size: 0.84rem; font-weight: 500; text-decoration: none !important; }}
  .p5-actions a:hover {{ border-color: #CDD3CA; color: {TEXTE} !important; }}
  .stApp .st-key-p5-topbar [data-testid="stTextInputRootElement"] {{ background: {SURFACE};
      border: 1px solid {TRAIT}; border-radius: 12px; height: 42px; }}
  .stApp .st-key-p5-topbar [data-testid="stTextInputRootElement"]:focus-within {{ border-color: {ACCENT};
      box-shadow: 0 0 0 3px {ACCENT_CLAIR}; }}
  .stApp .st-key-p5-topbar input {{ background: transparent !important; }}

  /* ============ 5. En-tête de page : carte blanche, texte à gauche, image à droite ============ */
  .p5-hero, .stApp .aw-bandeau {{ display: grid; grid-template-columns: minmax(0, 1fr) clamp(200px, 36%, 460px);
      {_CARTE} overflow: hidden; margin: 8px 0 16px 0; min-height: 0; padding: 0; color: {TEXTE}; }}
  .p5-hero .texte, .stApp .aw-bandeau .texte {{ padding: 28px 32px; margin: 0; max-width: none; background: none;
      box-shadow: none; border-radius: 0; display: flex; flex-direction: column; justify-content: center; }}
  .p5-hero .image, .stApp .aw-bandeau .motifs {{ display: block; margin: 8px; border-radius: 12px;
      min-height: 168px; background: {BANNIERE} left top / 420px 140px repeat, {theme.VERT_FORET}; }}
  .p5-hero h1, .stApp .aw-bandeau h1 {{ font-size: 1.6rem !important; font-weight: 650 !important;
      color: {TEXTE} !important; margin: 0 0 6px 0 !important; padding: 0 !important; line-height: 1.25;
      letter-spacing: -0.025em; }}
  .p5-hero .sous, .stApp .aw-bandeau .aw-soustitre {{ color: {TEXTE_2}; font-size: 0.92rem; line-height: 1.55;
      max-width: 40rem; }}
  .p5-hero .pastilles {{ display: flex; flex-wrap: wrap; gap: 8px; margin-top: 16px; align-items: center; }}
  .p5-id {{ color: {TEXTE_3}; font-size: 0.8rem; margin-left: 4px; }}
  .stApp .aw-surtitre {{ align-self: flex-start; background: {TONS["gris"][0]}; color: {TONS["gris"][1]};
      letter-spacing: 0; text-transform: none; font-size: 0.76rem; font-weight: 500; border-radius: 999px;
      padding: 3px 10px; margin-bottom: 12px; }}
  @media (max-width: 900px) {{ .p5-hero, .stApp .aw-bandeau {{ grid-template-columns: 1fr; }}
      .p5-hero .image, .stApp .aw-bandeau .motifs {{ min-height: 72px; }} }}

  /* Cartes de chiffres clés sous l'en-tête */
  .p5-stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px;
      margin: 0 0 24px 0; }}
  .p5-stat {{ {_CARTE} padding: 18px 20px; }}
  .p5-stat .h {{ display: flex; align-items: center; gap: 10px; color: {TEXTE_2}; font-size: 0.84rem;
      font-weight: 500; }}
  .p5-stat .ic {{ width: 34px; height: 34px; border-radius: 10px; background: {ACCENT_CLAIR}; display: grid;
      place-items: center; flex: none; }}
  .p5-stat .v {{ font-size: 1.7rem; font-weight: 650; color: {TEXTE}; letter-spacing: -0.025em;
      margin-top: 14px; line-height: 1.1; }}

  /* ============ 6. Sections ============ */
  .stApp .aw-section {{ margin: 32px 0 4px 0; gap: 10px; display: flex; align-items: center; }}
  .stApp .aw-section .aw-num {{ display: inline-grid; place-items: center; width: 24px; height: 24px;
      border-radius: 7px; background: {ACCENT_CLAIR}; color: {ACCENT}; font-size: 0.76rem; font-weight: 600; }}
  .stApp .aw-section .aw-num.aw-tuile {{ display: none; }}
  .stApp .aw-section h3 {{ font-size: 1.08rem; font-weight: 600; margin: 0; padding: 0; }}
  .stApp .aw-explication {{ margin: 2px 0 12px 0; font-size: 0.86rem; color: {TEXTE_2}; max-width: 56rem; }}

  /* ============ 7. Surfaces : cartes blanches, coins arrondis, ombre légère ============ */
  .stApp [data-testid="stPlotlyChart"], .stApp [data-testid="stMetric"], .stApp .aw-cote,
  .stApp [data-testid="stExpander"] details, .stApp [data-testid="stDataFrame"] {{ {_CARTE} }}
  .stApp [data-testid="stDataFrame"] {{ overflow: hidden; }}
  .stApp [data-testid="stPlotlyChart"] {{ padding: 0; overflow: hidden; }}
  .stApp [data-testid="stMetric"] {{ padding: 18px 20px; }}
  .stApp [data-testid="stMetricLabel"] p {{ text-transform: none; letter-spacing: 0; font-size: 0.84rem;
      font-weight: 500; color: {TEXTE_2}; }}
  .stApp [data-testid="stMetricValue"], .stApp [data-testid="stMetricValue"] * {{ font-weight: 650;
      font-size: 1.6rem !important; color: {TEXTE}; line-height: 1.3; letter-spacing: -0.02em; }}
  .stApp [data-testid="stMetricDelta"] {{ font-size: 0.8rem; }}
  .stApp [class*="st-key-p5carte"], .stApp [class*="st-key-p5panneau"] {{ {_CARTE} padding: 20px; }}
  .stApp [class*="st-key-p5carte"] {{ transition: border-color .15s ease, box-shadow .15s ease; }}
  .stApp [class*="st-key-p5carte"]:hover {{ border-color: #CFD7CC !important;
      box-shadow: 0 4px 16px rgba(16, 24, 20, .07); }}
  .stApp .aw-cote {{ border-top: 1px solid {TRAIT} !important; padding: 18px 20px; }}

  /* Chiffres clés du thème commun : cartes séparées */
  .stApp .aw-kpis {{ gap: 16px; }}
  .stApp .aw-kpi {{ {_CARTE} padding: 18px 20px; }}
  .stApp .aw-kpi .ico {{ width: 40px; height: 40px; border-radius: 10px; background: {ACCENT_CLAIR}; }}
  .stApp .aw-kpi .ico:empty {{ display: none; }}
  .stApp .aw-kpi .lib {{ text-transform: none; letter-spacing: 0; font-size: 0.84rem; font-weight: 500;
      color: {TEXTE_2}; }}
  .stApp .aw-kpi .val {{ font-weight: 650; font-size: 1.5rem; color: {TEXTE}; letter-spacing: -0.02em; }}
  .stApp .aw-kpi .det {{ color: {TEXTE_3}; }}
  .stApp .aw-badge {{ border-radius: 999px; padding: 1px 8px; font-weight: 500; }}
  .stApp .aw-badge.ok {{ background: {TONS["vert"][0]}; color: {TONS["vert"][1]}; }}
  .stApp .aw-badge.attente {{ background: {TONS["jaune"][0]}; color: {TONS["jaune"][1]}; }}
  .stApp .aw-cote .ecart {{ border-radius: 999px; font-weight: 500; }}

  /* ============ 8. Onglets : contrôle segmenté (piste grise, onglet actif en blanc) ============ */
  .stApp [data-testid="stTabs"] [role="tablist"] {{ display: inline-flex !important; width: fit-content !important;
      max-width: 100%; gap: 2px;
      background: #E9ECE7; border: none; border-radius: 12px; padding: 4px; }}
  .stApp [data-testid="stTabs"] [role="tab"] {{ height: 36px; padding: 0 16px; border-radius: 9px;
      background: transparent; }}
  .stApp [data-testid="stTabs"] [role="tab"]:hover {{ background: rgba(255,255,255,.55); }}
  .stApp [data-testid="stTabs"] [role="tab"] p {{ font-weight: 500; color: {TEXTE_2}; font-size: 0.88rem; }}
  .stApp [data-testid="stTabs"] [role="tab"][aria-selected="true"] {{ background: {SURFACE};
      box-shadow: 0 1px 3px rgba(16,24,20,.10); }}
  .stApp [data-testid="stTabs"] [role="tab"][aria-selected="true"] p {{ color: {TEXTE}; font-weight: 600; }}
  .stApp [data-baseweb="tab-highlight"], .stApp [data-baseweb="tab-border"] {{ display: none; }}
  .stApp [data-testid="stTabs"] [data-baseweb="tab-panel"] {{ padding-top: 8px; }}

  /* ============ 9. Champs, boutons, puces, contrôles segmentés ============ */
  .stApp [data-testid="stWidgetLabel"] p {{ font-size: 0.82rem; font-weight: 500; color: {TEXTE_2}; }}
  .stApp [data-testid="stTextInputRootElement"], .stApp [data-baseweb="select"] > div {{ border-radius: 10px;
      border-color: {TRAIT}; background: {SURFACE}; }}
  .stApp button[kind="primary"] {{ background: {ACCENT}; border-color: {ACCENT}; border-radius: 10px;
      box-shadow: none; }}
  .stApp button[kind="secondary"] {{ border-radius: 10px; border-color: {TRAIT}; }}
  .stApp [data-testid="stButtonGroup"]:has(button[data-variant="segmented_control"]) [role="radiogroup"] {{
      background: #E9ECE7; border-radius: 10px; padding: 3px; gap: 0; }}
  .stApp button[data-variant="segmented_control"] {{ border: none !important; background: transparent;
      border-radius: 8px !important; height: 32px; color: {TEXTE_2}; }}
  .stApp button[data-variant="segmented_control"][aria-checked="true"] {{ background: {SURFACE};
      color: {TEXTE}; box-shadow: 0 1px 3px rgba(16,24,20,.12); }}
  .stApp button[data-variant="segmented_control"][aria-checked="true"] p {{ color: {TEXTE}; font-weight: 600; }}
  .stApp button[data-variant="pills"] {{ background: transparent !important; border: 1px solid {TRAIT} !important;
      border-radius: 999px !important; height: 32px; box-shadow: none; }}
  .stApp button[data-variant="pills"] p {{ color: {TEXTE_3}; font-size: 0.84rem; }}
  .stApp button[data-variant="pills"]:is([aria-checked="true"], [aria-pressed="true"]) {{
      background: {SURFACE} !important; border-color: #CFD7CC !important; box-shadow: 0 1px 3px rgba(16,24,20,.12); }}
  .stApp button[data-variant="pills"]:is([aria-checked="true"], [aria-pressed="true"]) p {{
      color: {TEXTE}; font-weight: 600; }}
  .stApp [data-testid="stPageLink"] a {{ border-radius: 10px; padding-left: 0; }}
  .stApp [data-testid="stPageLink"] a p {{ color: {ACCENT}; font-weight: 600; font-size: 0.86rem; }}
  .stApp [data-testid="stCaptionContainer"] {{ color: {TEXTE_3}; }}
  .stApp [data-testid="stAlert"] {{ border-radius: 12px; }}

  /* ============ 10. Pied de page ============ */
  .stApp .aw-source {{ border-top: 1px solid {TRAIT}; color: {TEXTE_3}; margin-top: 48px; padding-top: 16px;
      font-size: 0.78rem; }}
  .stApp .aw-source > span:first-child {{ display: none; }}

  /* ============ 11. Petits écrans : la barre latérale devient un rail d'icônes ============ */
  @media (max-width: 1000px) {{
    .stApp section[data-testid="stSidebar"] {{ width: 72px !important; min-width: 72px !important;
        max-width: 72px !important; }}
    .stApp [data-testid="stMain"] {{ padding-left: 72px; }}
    .stApp [data-testid="stSidebarContent"] {{ background-image: url("{ICONE}"); background-size: 40px 40px; }}
    .stApp [data-testid="stSidebarNavLink"] span[label], .stApp [data-testid="stNavSectionHeader"],
    .p5-etat-carte {{ display: none !important; }}
    .stApp [data-testid="stSidebarNav"] {{ padding: 0 12px !important; }}
  }}
</style>
"""


def appliquer_habillage():
    """À appeler une fois par affichage, dans dashboard/app.py (avant la page)."""
    st.markdown(_CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Graphiques : on enveloppe mise_en_forme() du thème commun
# ---------------------------------------------------------------------------

_mise_en_forme_d_origine = theme.mise_en_forme


def mise_en_forme_epuree(fig, hauteur=380):
    """La mise en forme du thème, puis : police Inter, axes discrets, grille très légère."""
    fig = _mise_en_forme_d_origine(fig, hauteur)
    fig.update_layout(font_family=POLICE, font_color=TEXTE, hoverlabel_font_family=POLICE, separators=", ",
                      legend_font_color=TEXTE_2, legend_font_size=12, margin=dict(l=20, r=20, t=44, b=16))
    fig.update_xaxes(showline=False, tickfont=dict(color=TEXTE_3, size=11), gridcolor="#F0F1EE",
                     title_font=dict(color=TEXTE_3, size=11))
    fig.update_yaxes(showline=False, tickfont=dict(color=TEXTE_3, size=11), gridcolor="#F0F1EE",
                     griddash="solid", title_font=dict(color=TEXTE_3, size=11))
    return fig


def installer_graphiques():
    """Remplace theme.mise_en_forme par la version épurée, pour toutes les pages.

    À appeler dans app.py AVANT d'importer les pages (elles font
    « from dashboard.theme import mise_en_forme » au moment de leur import)."""
    theme.mise_en_forme = mise_en_forme_epuree
    # Les pages déjà importées (après un rechargement) gardent l'ancienne fonction : on la remplace aussi
    for nom, module in list(sys.modules.items()):
        if nom.startswith("dashboard.page_") and getattr(module, "mise_en_forme", None) is _mise_en_forme_d_origine:
            module.mise_en_forme = mise_en_forme_epuree


# ---------------------------------------------------------------------------
# Blocs
# ---------------------------------------------------------------------------

def pastille(texte, ton="gris", point=False):
    """Étiquette pastel arrondie. ton : vert, jaune, orange, bleu, violet, gris."""
    fond, couleur = TONS.get(ton, TONS["gris"])
    rond = (f'<span style="width:6px;height:6px;border-radius:50%;background:{couleur};display:inline-block">'
            f'</span>' if point else "")
    return (f'<span style="display:inline-flex;align-items:center;gap:6px;background:{fond};color:{couleur};'
            f'font-size:.78rem;font-weight:500;padding:3px 10px;border-radius:999px;white-space:nowrap">'
            f'{rond}{html.escape(str(texte))}</span>')


def hero(titre, sous_titre, fil=None, pastilles=None, stats=None, identifiant=None):
    """En-tête de page : carte blanche avec le texte à gauche et l'image des motifs à droite,
    puis une rangée de cartes de chiffres clés.

    fil         : gardé pour compatibilité (le fil d'Ariane est maintenant dans la barre du haut)
    pastilles   : liste de (texte, ton), ex. [("À jour", "vert"), ("RappelConso", "gris")]
    stats       : liste de (valeur, libellé) ou (valeur, libellé, icône) ; icône = une clé de _TRAITS
    identifiant : petit texte gris après les pastilles, ex. « Source : DGCCRF »"""
    past = "".join(pastille(t, ton, point=(i == 0)) for i, (t, ton) in enumerate(pastilles or []))
    if identifiant:
        past += f'<span class="p5-id">{html.escape(identifiant)}</span>'
    past_html = f'<div class="pastilles">{past}</div>' if past else ""
    st.markdown(
        f'<div class="p5-hero"><div class="texte"><h1>{html.escape(titre)}</h1>'
        f'<div class="sous">{html.escape(sous_titre)}</div>{past_html}</div>'
        f'<div class="image"></div></div>', unsafe_allow_html=True)
    if stats:
        blocs = []
        for i, s in enumerate(stats):
            v, l = s[0], s[1]
            nom = s[2] if len(s) > 2 else ICONES_STATS[i % len(ICONES_STATS)]
            blocs.append(f'<div class="p5-stat"><div class="h"><span class="ic">{icone(nom)}</span>'
                         f'{html.escape(l[:1].upper() + l[1:])}</div><div class="v">{html.escape(str(v))}</div></div>')
        st.markdown(f'<div class="p5-stats">{"".join(blocs)}</div>', unsafe_allow_html=True)


def barre_haute(page=None, liens=None):
    """Barre du haut, collée en haut de l'écran : titre de la page, recherche (colonne du milieu), liens.

    page  : titre de la page affichée
    liens : liste de (texte, adresse web) affichés à droite
    Renvoie la colonne du milieu, où app.py place le champ de recherche."""
    barre = st.container(key="p5-topbar")
    g, m, d = barre.columns([1.4, 2.2, 1.4], vertical_alignment="center")
    g.markdown(f'<div class="p5-titre-page"><span class="fil">Tableau de bord</span>'
               f'<span class="nom">{html.escape(page or "AgroWatch")}</span></div>', unsafe_allow_html=True)
    if liens:
        d.markdown('<div class="p5-actions">' + "".join(
            f'<a href="{html.escape(u)}" target="_blank">{html.escape(t)} ↗</a>' for t, u in liens) + "</div>",
            unsafe_allow_html=True)
    return m


def carte_etat(titre, detail):
    """Petite carte en bas de la barre latérale : état des données."""
    st.sidebar.markdown(f'<div class="p5-etat-carte"><div class="t"><span class="point"></span>'
                        f'{html.escape(titre)}</div><div class="d">{html.escape(detail)}</div></div>',
                        unsafe_allow_html=True)
