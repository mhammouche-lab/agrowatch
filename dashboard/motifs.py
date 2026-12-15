"""
Motifs agricoles « à plat » du dashboard (dessinés en SVG, sans image externe).

Six tuiles carrées : champ labouré, maïs, blé, vergers, collines, herbe.
    tuile("ble")          -> code SVG d'une tuile
    mosaique(3, 2)        -> code SVG d'une mosaïque de tuiles
    en_url(svg)           -> le SVG en « data URI » pour le CSS (background-image)
"""

from urllib.parse import quote

VERT_NUIT = "#0B4A24"   # vert très foncé
VERT_FONCE = "#0E5A2B"  # vert foncé
VERT_FEUILLE = "#6CBF3F"  # vert vif
VERT_TENDRE = "#A6DB6A"   # vert clair
JAUNE = "#F5B41A"         # jaune blé
CREME = "#FFF6DC"

T = 120  # taille d'une tuile


def _sillons():
    """Champ labouré : vagues vert foncé sur vert vif."""
    lignes = []
    for i in range(8):
        y = 12 + i * 14
        d = f"M-6 {y}" + "".join(f" q7.5 -7 15 0 t15 0" for _ in range(1)) \
            + "".join(" t15 0" for _ in range(7))
        lignes.append(f'<path d="{d}" fill="none" stroke="{VERT_FONCE}" stroke-width="4" '
                      f'stroke-linecap="round"/>')
    return VERT_FEUILLE, "".join(lignes)


def _mais():
    """Épis de maïs jaunes entre deux feuilles, sur vert foncé."""
    epis = []
    for ligne in range(3):
        for col in range(3):
            x = 20 + col * 40 + (10 if ligne % 2 else 0)
            y = 22 + ligne * 38
            if x > 112:
                x -= 120
            epis.append(
                f'<g transform="translate({x} {y})">'
                f'<path d="M0 12 Q-11 6 -12 -4 Q-4 2 0 6Z" fill="{VERT_FEUILLE}"/>'
                f'<path d="M0 12 Q11 6 12 -4 Q4 2 0 6Z" fill="{VERT_FEUILLE}"/>'
                f'<ellipse cx="0" cy="-2" rx="5" ry="10" fill="{JAUNE}"/></g>')
    return VERT_FONCE, "".join(epis)


def _ble():
    """Tiges de blé vertes sur jaune."""
    tiges = []
    for x in (24, 60, 96):
        feuilles = "".join(
            f'<ellipse cx="{x - 7}" cy="{y}" rx="7" ry="3.2" transform="rotate(-35 {x - 7} {y})" '
            f'fill="{VERT_FEUILLE}"/>'
            f'<ellipse cx="{x + 7}" cy="{y}" rx="7" ry="3.2" transform="rotate(35 {x + 7} {y})" '
            f'fill="{VERT_FEUILLE}"/>' for y in range(22, 92, 13))
        tiges.append(f'<path d="M{x} 12 V118" stroke="{VERT_FEUILLE}" stroke-width="3"/>'
                     f'<ellipse cx="{x}" cy="12" rx="3.5" ry="7" fill="{VERT_FEUILLE}"/>{feuilles}')
    sol = "".join(f'<path d="M{x} 104 V120" stroke="{VERT_FONCE}" stroke-width="2"/>'
                  for x in range(6, 120, 8))
    return JAUNE, "".join(tiges) + sol


def _verger():
    """Arbres ronds verts sur jaune."""
    arbres = []
    for i, (x, y) in enumerate([(22, 24), (60, 24), (98, 24), (40, 60), (80, 60),
                                (22, 96), (60, 96), (98, 96)]):
        arbres.append(
            f'<circle cx="{x}" cy="{y}" r="15" fill="{VERT_FEUILLE}"/>'
            f'<path d="M{x} {y + 13} V{y - 8} M{x} {y + 2} l-6 -6 M{x} {y - 2} l6 -6" '
            f'stroke="{VERT_FONCE}" stroke-width="2.2" fill="none" stroke-linecap="round"/>')
    return JAUNE, "".join(arbres)


def _collines():
    """Rangées d'arcs jaunes et de points sur vert vif."""
    motif = []
    for ligne in range(7):
        y = 14 + ligne * 16
        decalage = 0 if ligne % 2 else 10
        for x in range(-10 + decalage, 130, 20):
            motif.append(f'<path d="M{x - 9} {y + 4} Q{x} {y - 6} {x + 9} {y + 4}" fill="none" '
                         f'stroke="{JAUNE}" stroke-width="2.4" stroke-linecap="round"/>')
            motif.append(f'<circle cx="{x}" cy="{y + 6}" r="1.8" fill="{VERT_FONCE}"/>')
    return VERT_FEUILLE, "".join(motif)


def _herbe():
    """Brins d'herbe recourbés vert tendre sur vert foncé."""
    brins = []
    for ligne in range(4):
        y = 30 + ligne * 28
        for x in range(10 + (8 if ligne % 2 else 0), 120, 16):
            brins.append(f'<path d="M{x} {y} V{y - 14} q0 -6 6 -6" fill="none" stroke="{VERT_TENDRE}" '
                         f'stroke-width="2.4" stroke-linecap="round"/>')
    return VERT_NUIT, "".join(brins)


TUILES = {"sillons": _sillons, "mais": _mais, "ble": _ble,
          "verger": _verger, "collines": _collines, "herbe": _herbe}
ORDRE = ["sillons", "mais", "ble", "verger", "collines", "herbe"]


def _groupe(nom, x=0, y=0):
    fond, contenu = TUILES[nom]()
    return (f'<g transform="translate({x} {y})"><svg width="{T}" height="{T}" viewBox="0 0 {T} {T}">'
            f'<rect width="{T}" height="{T}" fill="{fond}"/>{contenu}</svg></g>')


def tuile(nom, taille=None):
    taille = taille or T
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{taille}" height="{taille}" '
            f'viewBox="0 0 {T} {T}">{_groupe(nom)}</svg>')


def mosaique(colonnes=3, lignes=2, ordre=None):
    ordre = ordre or ORDRE
    blocs = [_groupe(ordre[(l * colonnes + c) % len(ordre)], c * T, l * T)
             for l in range(lignes) for c in range(colonnes)]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{colonnes * T}" height="{lignes * T}" '
            f'viewBox="0 0 {colonnes * T} {lignes * T}">{"".join(blocs)}</svg>')


def en_url(svg):
    return f'url("data:image/svg+xml,{quote(svg)}")'
