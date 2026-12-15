"""
Page « Bio ou conventionnel ? » du dashboard (personne 5, données et méthode de la personne 3).

Deux questions, avec la méthode du notebook analyses/3_bio.ipynb :
    1. En grande surface, de combien le bio est-il plus cher que le conventionnel ?
    2. Pour un produit bio, vaut-il mieux le magasin spécialisé ou la grande surface ?

Données : table prix de data/agrowatch.db (marchés 2502, 2503, 3026, 3027), prix au kg TTC.
Calculs : api/equipe.py (surcout_bio, magasin_bio_vs_gms).

Lancer la page seule :  python -m streamlit run dashboard/page_bio.py
"""

import os
import sys

import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api import equipe  # noqa: E402
from dashboard.theme import (ENCRE_CLAIRE, SAUGE, TERRE_CUITE, appliquer_theme, en_tete,  # noqa: E402
                             mise_en_forme, section, source)


@st.cache_data
def charger():
    return equipe.surcout_bio(), equipe.magasin_bio_vs_gms()


def barres(df, colonne, titre_axe, survol):
    """Barres horizontales : vert = moins cher, terre cuite = plus cher."""
    df = df.sort_values(colonne)
    fig = go.Figure(go.Bar(
        x=df[colonne], y=df["produit"].str.capitalize(), orientation="h",
        marker_color=[TERRE_CUITE if v > 0 else SAUGE for v in df[colonne]],
        text=[f"{v:+.0f} %".replace("-", "−") for v in df[colonne]], textposition="outside",
        cliponaxis=False, customdata=df[survol].values,
        hovertemplate="%{y} : %{x:+.0f} %<br>" + "<br>".join(
            f"{nom} : %{{customdata[{i}]:.2f}}" for i, nom in enumerate(survol)) + "<extra></extra>"))
    fig.add_vline(x=0, line=dict(color=ENCRE_CLAIRE, width=1))
    fig.update_xaxes(title_text=titre_axe)
    fig.update_yaxes(showgrid=False)
    return mise_en_forme(fig, hauteur=90 + 30 * len(df))


def afficher():
    appliquer_theme()
    en_tete("Bio ou conventionnel ?",
            "Combien coûte le bio en plus, et où l'acheter moins cher : en grande surface "
            "ou en magasin spécialisé bio ?")

    if not equipe.base_existe():
        st.error("La base n'existe pas encore. Dans le terminal, lancez : `python common/base.py`")
        return
    surcout, magasins = charger()
    if surcout.empty and magasins.empty:
        st.info("Pas encore de prix bio à comparer. Il faut les fichiers de `data/clean/` : "
                "`gms_fruits.csv`, `gms_legumes.csv` (personnes 1 et 2) et `bio_magasins.csv` "
                "(personne 3, `python scraping/bio_magasins.py`), puis `python common/base.py`.")
        st.markdown("**Méthode prévue (personne 3)** : même semaine, même produit, même origine, "
                    "prix au kg uniquement, médiane de la semaine, depuis mars 2022 ; un produit "
                    f"compte s'il a au moins {equipe.MIN_SEMAINES_BIO} semaines comparables.")
        return

    # --- 1. Le surcoût du bio en grande surface ---
    section(1, "En grande surface, combien coûte le bio en plus ?",
            "Prix bio ÷ prix conventionnel − 1, chaque semaine, pour le même produit et la même origine. "
            "On garde la médiane des semaines.")
    if surcout.empty:
        st.info("Pas assez de semaines où le même produit est relevé en bio et en conventionnel.")
    else:
        m1, m2, m3 = st.columns(3)
        m1.metric("Surcoût médian du bio", f"+{surcout['surcout_median_pct'].median():.0f} %")
        moins = surcout.iloc[0]
        plus = surcout.iloc[-1]
        m2.metric(f"Le plus petit : {moins['produit']}", f"{moins['surcout_median_pct']:+.0f} %")
        m3.metric(f"Le plus grand : {plus['produit']}", f"{plus['surcout_median_pct']:+.0f} %")
        st.plotly_chart(barres(surcout, "surcout_median_pct", "Surcoût médian du bio (%)",
                               ["prix_conv_median", "prix_bio_median"]),
                        width="stretch", config={"displayModeBar": False})
        st.caption("Au survol : prix médian conventionnel puis bio, en € TTC le kg.")

    # --- 2. Magasin bio ou grande surface ? ---
    section(2, "Un produit bio : magasin spécialisé ou grande surface ?",
            "Prix en magasin bio ÷ prix bio en grande surface − 1. Négatif (vert) : le magasin bio "
            "est moins cher.")
    if magasins.empty:
        st.info("Pas assez de semaines où le même produit bio est relevé dans les deux circuits.")
    else:
        st.plotly_chart(barres(magasins, "ecart_median_pct", "Écart médian magasin bio vs grande surface (%)",
                               ["prix_gms_bio", "prix_magasin_bio"]),
                        width="stretch", config={"displayModeBar": False})
        tableau = magasins.rename(columns={
            "produit": "Produit", "prix_gms_bio": "Bio en GMS (€/kg)", "prix_magasin_bio": "Magasin bio (€/kg)",
            "ecart_median_pct": "Écart médian (%)",
            "part_semaines_magasin_moins_cher": "Semaines où le magasin est moins cher (%)",
            "nb_semaines": "Semaines comparées"})
        st.dataframe(tableau, hide_index=True, width="stretch")

    source("Source : FranceAgriMer – RNM, marchés 2502 et 2503 (DÉTAIL GMS), 3026 et 3027 (magasins "
           "spécialisés bio), prix en € TTC le kg. Méthode : personne 3 (analyses/3_bio.ipynb). "
           "Traitement : projet AgroWatch.")


if __name__ == "__main__":
    st.set_page_config(page_title="AgroWatch · Bio ou conventionnel", layout="wide")
    afficher()
