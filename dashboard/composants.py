"""
Petits blocs visuels de la personne 5 : cartes de rappels avec photo, chiffres clés,
bandeau de résultat (panier).

Pourquoi un fichier à part ? dashboard/theme.py appartient au groupe (personne 1) :
on ne le modifie pas. Ici on réutilise seulement ses couleurs.

Utilisation dans une page :
    from dashboard.composants import style_composants, cartes_rappels
    style_composants()          # une fois, après appliquer_theme()
    cartes_rappels(df.head(6))
"""

import html

import streamlit as st

from dashboard import motifs
from dashboard.habillage import OMBRE, RAYON, TONS, TRAIT
from dashboard.theme import ENCRE, ENCRE_CLAIRE, VERT_NUIT

_TUILE = motifs.en_url(motifs.tuile("herbe"))  # motif visible si la photo ne charge pas

# Étiquette pastel de chaque type de risque : (fond, texte)
PASTELS_TYPES = {
    "Bactéries et virus": TONS["orange"],
    "Allergènes non déclarés": TONS["jaune"],
    "Pesticides": TONS["vert"],
    "Toxines et contaminants chimiques": TONS["violet"],
    "Corps étrangers": TONS["bleu"],
    "Emballage et conservation": ("#EEF5DA", "#4E6B1C"),
    "Étiquetage et autres": TONS["gris"],
}

_CSS = f"""
<style>
  /* Cartes de rappels (photo + infos) */
  .p5-cartes {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); gap: 1.1rem;
      margin: 0.4rem 0 1.1rem 0; }}
  .p5-carte {{ background: #fff; border-radius: {RAYON}; overflow: hidden; box-shadow: {OMBRE};
      border: 1px solid {TRAIT};
      display: flex; flex-direction: column; transition: transform .18s ease, box-shadow .18s ease; }}
  .p5-carte:hover {{ transform: translateY(-2px); box-shadow: 0 2px 4px rgba(16,40,24,.05), 0 14px 32px rgba(16,40,24,.10); }}
  .p5-photo {{ height: 140px; background: {_TUILE} center / 70px 70px repeat; position: relative;
      margin: 0.55rem 0.55rem 0 0.55rem; border-radius: 12px; overflow: hidden; }}
  .p5-photo img {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: contain;
      background: #fff; }}
  .p5-corps {{ padding: 0.8rem 1rem 1rem 1rem; display: flex; flex-direction: column; gap: 0.3rem; flex: 1; }}
  .p5-date {{ color: {ENCRE_CLAIRE}; font-size: 0.78rem; }}
  .p5-produit {{ font-weight: 600; color: {ENCRE}; line-height: 1.3; font-size: 0.95rem;
      display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }}
  .p5-marque {{ color: {ENCRE_CLAIRE}; font-size: 0.82rem; }}
  .p5-pastille {{ align-self: flex-start; max-width: 100%; font-size: 0.75rem; font-weight: 600;
      padding: 0.2rem 0.65rem; border-radius: 999px; margin-top: 0.2rem; white-space: nowrap; overflow: hidden;
      text-overflow: ellipsis; }}
  .p5-lien {{ margin-top: auto; padding-top: 0.5rem; font-size: 0.82rem; font-weight: 600;
      text-decoration: none !important; }}

  /* Chiffres clés : cartes séparées */
  .p5-chiffres {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 16px;
      margin: 0.4rem 0 1rem 0; }}
  .p5-chiffre {{ padding: 18px 20px; background: #fff; border: 1px solid {TRAIT}; border-radius: {RAYON};
      box-shadow: {OMBRE}; }}
  .p5-chiffre .nb {{ font-size: 1.7rem; font-weight: 650; color: {VERT_NUIT}; line-height: 1.1;
      letter-spacing: -0.025em; }}
  .p5-chiffre .txt {{ color: {ENCRE_CLAIRE}; font-size: 0.86rem; line-height: 1.45; margin-top: 0.35rem; }}

  /* Bandeau de résultat (liste de courses) */
  .p5-verdict {{ border-radius: 14px; padding: 0.9rem 1.15rem; font-weight: 600; margin: 0.3rem 0 0.8rem 0;
      box-shadow: {OMBRE}; background: #fff; border-left: 5px solid; }}
  .p5-verdict small {{ display: block; font-weight: 400; color: {ENCRE_CLAIRE}; margin-top: 0.15rem; }}
  .p5-verdict.ok {{ border-left-color: {TONS["vert"][1]}; color: {TONS["vert"][1]}; }}
  .p5-verdict.alerte {{ border-left-color: #D2622A; color: {TONS["orange"][1]}; }}
</style>
"""


def style_composants():
    """À appeler une fois par page, après appliquer_theme()."""
    st.markdown(_CSS, unsafe_allow_html=True)


def pastille_risque(type_risque):
    """Petite étiquette colorée avec le type de risque."""
    fond, texte = PASTELS_TYPES.get(type_risque, TONS["gris"])
    return (f'<span class="p5-pastille" style="background:{fond};color:{texte}">'
            f'{html.escape(type_risque)}</span>')


def cartes_rappels(df):
    """Affiche les rappels en cartes : photo officielle, date, produit, marque, risque, lien."""
    blocs = []
    for _, r in df.iterrows():
        image = r.get("image", "")
        photo = f'<img src="{html.escape(image)}" alt="" loading="lazy">' if image else ""
        date = r["date_publication"].strftime("%d/%m/%Y") if hasattr(r["date_publication"], "strftime") else ""
        marque = r.get("marque", "") or "sans marque"
        lien = r.get("lien_fiche", "")
        lien_html = (f'<a class="p5-lien" href="{html.escape(lien)}" target="_blank">Voir la fiche officielle →</a>'
                     if lien else "")
        blocs.append(
            f'<div class="p5-carte"><div class="p5-photo">{photo}</div>'
            f'<div class="p5-corps"><span class="p5-date">{date}</span>'
            f'<span class="p5-produit">{html.escape(r["produit"].capitalize())}</span>'
            f'<span class="p5-marque">{html.escape(marque)} · {html.escape(r.get("famille", ""))}</span>'
            f'{pastille_risque(r.get("type_risque", ""))}{lien_html}</div></div>')
    st.markdown(f'<div class="p5-cartes">{"".join(blocs)}</div>', unsafe_allow_html=True)


def chiffres_cles(faits):
    """Rangée de cartes « grand chiffre + phrase ». faits = [{chiffre, texte}] (calculs.faits_rappels)."""
    blocs = "".join(f'<div class="p5-chiffre"><div class="nb">{html.escape(f["chiffre"])}</div>'
                    f'<div class="txt">{html.escape(f["texte"])}</div></div>' for f in faits)
    st.markdown(f'<div class="p5-chiffres">{blocs}</div>', unsafe_allow_html=True)


def verdict(ok, titre, detail=""):
    """Bandeau vert (ok=True) ou orange (ok=False)."""
    st.markdown(
        f'<div class="p5-verdict {"ok" if ok else "alerte"}">{html.escape(titre)}'
        f'<small>{html.escape(detail)}</small></div>', unsafe_allow_html=True)
