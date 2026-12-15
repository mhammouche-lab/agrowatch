"""
Page « Simulateur gros → rayon » du dashboard AgroWatch (personne 5).

On fait bouger des curseurs pour comprendre d'où vient le prix en rayon :
    1. Décomposer un prix : prix de gros HT -> TVA 5,5 % -> écart jusqu'au rayon.
    2. Le prix en rayon selon le prix de gros, comparé aux semaines réellement observées.
    3. Combien coûte le même panier selon le mois d'achat (saisonnalité).

Quand les prix des coéquipiers sont chargés (data/agrowatch.db), les curseurs démarrent
sur les valeurs observées. Sinon, ils démarrent sur des valeurs d'exemple et la page
l'indique clairement.

Lancer la page seule (depuis le dossier du projet) :
    streamlit run dashboard/page_simulateur.py
"""

import os
import sys

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api import calculs  # noqa: E402
from common.nettoyage import TVA_FRUITS_LEGUMES  # noqa: E402
from dashboard.habillage import hero  # noqa: E402
from dashboard.theme import (BLE, ENCRE_CLAIRE, TERRE_CUITE, VERT, VERT_FORET, appliquer_theme,  # noqa: E402
                             mise_en_forme, section, source)

SANS_BARRE = {"displayModeBar": False}
PRODUITS_SUIVIS = ["tomate", "pomme de terre", "oignon", "carotte", "courgette",
                   "poireau", "pomme", "poire", "clémentine", "fraise"]  # common/schema.md, partie 4
MOIS_COURTS = ["janv.", "févr.", "mars", "avr.", "mai", "juin",
               "juil.", "août", "sept.", "oct.", "nov.", "déc."]


# ---------------------------------------------------------------------------
# Données (vides si les prix ne sont pas encore chargés)
# ---------------------------------------------------------------------------

@st.cache_data
def charger_ecart():
    if not calculs.base_existe():
        return pd.DataFrame()
    try:
        return calculs.ecart_gros_rayon()
    except Exception:  # base vide ou incomplète
        return pd.DataFrame()


@st.cache_data
def charger_saison():
    if not calculs.base_existe():
        return pd.DataFrame()
    try:
        return calculs.saisonnalite()
    except Exception:
        return pd.DataFrame()


def euros(valeur):
    return f"{valeur:.2f} €".replace(".", ",")


# ---------------------------------------------------------------------------
# Graphiques
# ---------------------------------------------------------------------------

def cascade(gros_ht, tva, ecart, rayon):
    """Graphique en cascade : du prix de gros HT au prix payé en rayon."""
    fig = go.Figure(go.Waterfall(
        orientation="v", measure=["absolute", "relative", "relative", "total"],
        x=["Gros HT", "TVA 5,5 %", "Écart<br>jusqu'au rayon", "Prix<br>en rayon"],
        y=[gros_ht, tva, ecart, rayon], text=[euros(v) for v in (gros_ht, tva, ecart, rayon)],
        textposition="outside", cliponaxis=False,
        connector=dict(line=dict(color=ENCRE_CLAIRE, width=1, dash="dot")),
        increasing=dict(marker=dict(color=TERRE_CUITE)), decreasing=dict(marker=dict(color=VERT)),
        totals=dict(marker=dict(color=VERT_FORET)),
        hovertemplate="%{x} : %{y:.2f} €/kg<extra></extra>"))
    fig.update_yaxes(title_text="€ / kg", rangemode="tozero", range=[0, rayon * 1.2])
    fig.update_xaxes(tickangle=0)
    fig = mise_en_forme(fig, hauteur=360)
    fig.update_layout(showlegend=False)
    return fig


def nuage(observe, coefficient, gros_ttc_choisi):
    """Prix en rayon selon le prix de gros : la droite suit le curseur, les points sont réels."""
    fig = go.Figure()
    maxi = max(gros_ttc_choisi * 1.6, 1)
    if not observe.empty:
        maxi = max(maxi, observe["prix_gros"].max() * 1.1)
        fig.add_trace(go.Scatter(
            x=observe["prix_gros"], y=observe["prix_rayon"], mode="markers", name="Semaines observées",
            marker=dict(color=VERT, size=6, opacity=0.45),
            customdata=observe["semaine"].dt.strftime("%d/%m/%Y"),
            hovertemplate="semaine du %{customdata}<br>gros %{x:.2f} € · rayon %{y:.2f} €<extra></extra>"))
    x = np.linspace(0, maxi, 50)
    fig.add_trace(go.Scatter(x=x, y=x * coefficient, mode="lines", name=f"Simulation × {coefficient:.2f}",
                             line=dict(color=TERRE_CUITE, width=3)))
    fig.add_trace(go.Scatter(x=x, y=x, mode="lines", name="Même prix (× 1)",
                             line=dict(color=ENCRE_CLAIRE, width=1, dash="dot")))
    fig.add_trace(go.Scatter(x=[gros_ttc_choisi], y=[gros_ttc_choisi * coefficient], mode="markers",
                             name="Votre réglage", marker=dict(color=BLE, size=16, line=dict(color=VERT_FORET, width=2))))
    fig.update_xaxes(title_text="Prix de gros TTC (€/kg)", range=[0, maxi])
    fig.update_yaxes(title_text="Prix en rayon (€/kg)", rangemode="tozero")
    fig = mise_en_forme(fig, hauteur=360)
    fig.update_layout(margin_t=60, legend=dict(orientation="h", x=0, y=1.02, yanchor="bottom", font_size=11))
    return fig


def cout_par_mois(indices, prix_moyen, kilos):
    """Barres : ce que coûte la même quantité chaque mois. Les 3 mois les moins chers en vert."""
    couts = [prix_moyen * i / 100 * kilos for i in indices]
    rangs = pd.Series(couts).rank(method="first")
    couleurs = [VERT if r <= 3 else (TERRE_CUITE if r > 9 else "#D9D6C3") for r in rangs]
    fig = go.Figure(go.Bar(x=MOIS_COURTS, y=couts, marker_color=couleurs,
                           text=[euros(c) for c in couts], textposition="outside", cliponaxis=False,
                           hovertemplate="%{x} : %{y:.2f} €<extra></extra>"))
    fig.add_hline(y=prix_moyen * kilos, line_color=ENCRE_CLAIRE, line_dash="dot")  # moyenne de l'année
    fig.update_yaxes(title_text="€ par mois", rangemode="tozero")
    return mise_en_forme(fig, hauteur=340), couts


# ---------------------------------------------------------------------------
# La page
# ---------------------------------------------------------------------------

def afficher():
    appliquer_theme()
    ecart = charger_ecart()
    saison = charger_saison()
    avec_prix = not ecart.empty
    hero("Simulateur : du gros au rayon",
         "Faites glisser les curseurs pour voir d'où vient le prix payé en magasin, "
         "et combien on économise en achetant au bon moment.",
         pastilles=[("Valeurs observées" if avec_prix else "Valeurs d'exemple", "vert" if avec_prix else "jaune"),
                    ("TVA 5,5 %", "gris"), ("FranceAgriMer – RNM", "gris")],
         stats=[(ecart["produit"].nunique() if avec_prix else "—", "produits comparés"),
                (ecart["semaine"].nunique() if avec_prix else "—", "semaines gros + rayon"),
                ("Rungis → GMS", "comparaison")])
    if not avec_prix:
        st.info("Les prix de Rungis et des grandes surfaces ne sont pas encore chargés : les curseurs "
                "démarrent sur des valeurs d'exemple. Dès que `data/agrowatch.db` contient les prix, "
                "ils démarrent sur les valeurs réellement observées.")

    produits = sorted(ecart["produit"].unique()) if avec_prix else PRODUITS_SUIVIS
    produit = st.selectbox("Produit", produits, format_func=str.capitalize)

    # Valeurs de départ : observées si possible, sinon exemple
    observe = ecart[ecart["produit"] == produit] if avec_prix else pd.DataFrame()
    if len(observe):
        dernier = observe.sort_values("semaine").iloc[-1]
        gros_ht_depart = round(float(dernier["prix_gros"]) / (1 + TVA_FRUITS_LEGUMES), 2)
        coef_depart = round(float(observe["coefficient"].median()), 2)
        origine = (f"Départ : dernier prix de gros observé (semaine du {dernier['semaine']:%d/%m/%Y}) "
                   f"et coefficient médian observé sur {len(observe)} semaines.")
    else:
        gros_ht_depart, coef_depart = 1.50, 2.00
        origine = "Départ : valeurs d'exemple (1,50 €/kg et × 2,00)."

    # --- 1. Décomposer un prix ---
    section(1, "D'où vient le prix en rayon ?",
            "Attention : l'écart gros → rayon n'est pas la marge du magasin. Il paie aussi le transport, "
            "les pertes, l'emballage, les salaires et le loyer.")
    c1, c2 = st.columns(2)
    gros_ht = c1.slider("Prix de gros HT à Rungis (€/kg)", 0.10, 8.00, gros_ht_depart, 0.05,
                        key=f"gros_{produit}")
    coefficient = c2.slider("Coefficient gros → rayon (prix rayon ÷ prix gros TTC)", 1.00, 4.00,
                            coef_depart, 0.05, key=f"coef_{produit}")
    st.caption(origine)

    gros_ttc = gros_ht * (1 + TVA_FRUITS_LEGUMES)
    rayon = gros_ttc * coefficient
    tva = gros_ttc - gros_ht
    ecart_rayon = rayon - gros_ttc

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Prix en rayon (€/kg)", euros(rayon))
    k2.metric("Écart gros → rayon", euros(ecart_rayon), f"+{(coefficient - 1) * 100:.0f} %",
              delta_color="inverse")
    k3.metric("Part du prix de gros", f"{100 * gros_ht / rayon:.0f} %",
              help="Sur 1 € payé en rayon, la part qui correspond au prix de gros HT à Rungis.")
    if len(observe):
        k4.metric("Coefficient observé", f"× {coef_depart:.2f}".replace(".", ","),
                  f"réglage {coefficient - coef_depart:+.2f}".replace(".", ","), delta_color="off")
    else:
        k4.metric("TVA", euros(tva))

    g, d = st.columns(2)
    with g:
        st.plotly_chart(cascade(gros_ht, tva, ecart_rayon, rayon), width="stretch", config=SANS_BARRE)
    with d:
        st.plotly_chart(nuage(observe, coefficient, gros_ttc), width="stretch", config=SANS_BARRE)
    st.caption("À droite : chaque point est une semaine réelle (quand les prix sont chargés). "
               "La droite orange suit votre coefficient : les points au-dessus sont des semaines "
               "où l'écart était plus grand que votre réglage.")

    # --- 2. Le bon mois pour acheter ---
    section(2, "Combien coûte le même panier selon le mois ?",
            "Réglez la quantité achetée chaque mois : on calcule ce qu'elle coûte selon la saison, "
            "avec l'indice de prix mensuel (100 = prix moyen de l'année).")
    s = saison[saison["produit"] == produit].set_index("mois")["indice"] if not saison.empty else pd.Series()
    s = s.reindex(range(1, 13))
    if s.isna().all():
        st.info(f"Pas encore assez d'historique de prix en rayon pour « {produit} » "
                f"(il faut au moins {calculs.MIN_ANNEES} années).")
    else:
        s = s.interpolate(limit_direction="both")
        c1, c2 = st.columns(2)
        kilos = c1.slider("Quantité achetée par mois (kg)", 0.5, 20.0, 4.0, 0.5, key=f"kg_{produit}")
        prix_moyen = c2.slider("Prix moyen en rayon (€/kg)", 0.20, 15.0,
                               float(round(rayon, 2)) if rayon <= 15 else 15.0, 0.05,
                               key=f"moyen_{produit}", help="Par défaut : le prix simulé plus haut.")
        fig, couts = cout_par_mois(list(s.values), prix_moyen, kilos)
        st.plotly_chart(fig, width="stretch", config=SANS_BARRE)
        moins_chers = sorted(range(12), key=lambda m: couts[m])[:3]
        plus_chers = sorted(range(12), key=lambda m: couts[m])[-3:]
        gain = sum(couts[m] for m in plus_chers) - sum(couts[m] for m in moins_chers)
        k1, k2 = st.columns(2)
        k1.metric("Mois les moins chers", ", ".join(MOIS_COURTS[m] for m in sorted(moins_chers)))
        k2.metric("Économie sur 3 mois", euros(gain),
                  help="Même quantité achetée pendant les 3 mois les moins chers "
                       "plutôt que pendant les 3 mois les plus chers.")
        st.caption("Vert : les 3 mois les moins chers · orange : les 3 plus chers · "
                   "pointillés : la moyenne de l'année.")

    source("Source : FranceAgriMer – RNM (rnm.franceagrimer.fr), réutilisation autorisée avec mention "
           "de la source. TVA des fruits et légumes : 5,5 %. Calculs : api/calculs.py, projet AgroWatch.")


if __name__ == "__main__":
    st.set_page_config(page_title="AgroWatch · Simulateur", layout="wide")
    afficher()
