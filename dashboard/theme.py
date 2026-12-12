import os

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

DOSSIER_IMAGES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")

ENCRE = "#15301F"
ENCRE_CLAIRE = "#56685B"
FILET = "#E4E6D8"
VERT_FORET = "#1F5A2E"
VERT = "#3E9B3A"
SAUGE = "#3E9B3A"
TERRE_CUITE = "#D2622A"
BLE = "#F6B31B"

COULEURS_PRODUITS = {
    "pomme": "#C0392B", "poire": "#9AAE3F", "clémentine": "#EE8A2C", "fraise": "#D63A55",
    "orange": "#F29E2E", "banane": "#E6C02E", "raisin": "#6C3F79", "kiwi": "#6E9B3D",
    "abricot": "#F0A04F", "pêche": "#EE8A6B", "nectarine": "#DC6A50", "prune": "#5B3D7B",
    "cerise": "#9B1B30", "framboise": "#C02E60", "tomate": "#D0372A", "pomme de terre": "#C29A5B",
    "oignon": "#B07D57", "carotte": "#EF7D23", "courgette": "#2E8B57", "poireau": "#86B26B",
}
AUTRES_COULEURS = ["#6CBF4B", "#F6B31B", "#1F5A2E", "#D2622A", "#3C6E91", "#9ACD4E"]

ECHELLE_PRIX = [[0.0, "#4FA83D"], [0.5, "#F7F3E3"], [1.0, TERRE_CUITE]]

pio.templates["agrowatch"] = go.layout.Template(layout=dict(
    font=dict(family="Inter, Arial, sans-serif", size=13, color=ENCRE),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    colorway=AUTRES_COULEURS,
    legend=dict(orientation="h", y=1.08, x=0, title_text=""),
    xaxis=dict(showgrid=False, linecolor=FILET, title_text=""),
    yaxis=dict(gridcolor=FILET, zeroline=False),
))


def couleurs_pour(produits):
    couleurs = {}
    numero = 0
    for produit in produits:
        if produit in COULEURS_PRODUITS:
            couleurs[produit] = COULEURS_PRODUITS[produit]
        else:
            couleurs[produit] = AUTRES_COULEURS[numero % len(AUTRES_COULEURS)]
            numero = numero + 1
    return couleurs


def mise_en_forme(fig, hauteur=380):
    fig.update_layout(template="agrowatch", height=hauteur, margin=dict(l=10, r=10, t=40, b=10))
    return fig


def appliquer_theme():
    st.logo(os.path.join(DOSSIER_IMAGES, "logo.svg"), size="large",
            icon_image=os.path.join(DOSSIER_IMAGES, "icone.svg"))


def en_tete(titre, sous_titre, surtitre=None):
    st.title(titre)
    st.write(sous_titre)
    st.divider()


def section(numero, titre, explication=None):
    if numero:
        st.subheader(f"{numero}. {titre}")
    else:
        st.subheader(titre)
    if explication:
        st.caption(explication)


def cartes_kpi(cartes):
    colonnes = st.columns(len(cartes))
    for i in range(len(cartes)):
        carte = cartes[i]
        colonnes[i].metric(carte["libelle"], carte["valeur"], help=carte.get("detail"), border=True)


def cotes(lignes):
    for debut in range(0, len(lignes), 4):
        colonnes = st.columns(4)
        morceau = lignes[debut:debut + 4]
        for i in range(len(morceau)):
            ligne = morceau[i]
            if ligne["ecart_pct"] is None:
                ecart = None
            else:
                ecart = f"{ligne['ecart_pct']:+.0f} % vs d'habitude"
            colonnes[i].metric(ligne["nom"], f"{ligne['prix']:.2f} €/kg", ecart,
                               delta_color="inverse", help=ligne["detail"], border=True)


def source(texte):
    st.divider()
    st.caption(texte)
