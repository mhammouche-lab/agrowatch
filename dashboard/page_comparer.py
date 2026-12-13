import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from dashboard import donnees, theme
from dashboard.habillage import hero

KG = "€ TTC / kg"


def deux_circuits(categorie, ville, bio):
    gros = donnees.filtrer(categorie=categorie, circuit="Gros", ville=ville, bio=bio)
    rayon = donnees.filtrer(categorie=categorie, circuit="Supermarché", bio=bio)
    gros = gros[gros["unite"] == KG].groupby(["produit", "semaine"], as_index=False)["prix"].median()
    rayon = rayon[rayon["unite"] == KG].groupby(["produit", "semaine"], as_index=False)["prix"].median()
    ensemble = gros.merge(rayon, on=["produit", "semaine"], suffixes=("_gros", "_rayon"))
    ensemble["coefficient"] = ensemble["prix_rayon"] / ensemble["prix_gros"]
    return ensemble


def graphique_deux_courbes(serie):
    mois = serie.assign(mois=serie["semaine"].dt.to_period("M").dt.to_timestamp())
    mois = mois.groupby("mois", as_index=False)[["prix_gros", "prix_rayon"]].median()
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=mois["mois"], y=mois["prix_gros"], name="Au marché de gros", mode="lines",
                             line=dict(color=theme.VERT, width=2.4, shape="spline", smoothing=0.6),
                             hovertemplate="%{y:.2f} €/kg<extra>gros</extra>"))
    fig.add_trace(go.Scatter(x=mois["mois"], y=mois["prix_rayon"], name="En supermarché", mode="lines",
                             line=dict(color=theme.TERRE_CUITE, width=2.4, shape="spline", smoothing=0.6),
                             fill="tonexty", fillcolor="rgba(210,98,42,0.10)",
                             hovertemplate="%{y:.2f} €/kg<extra>supermarché</extra>"))
    fig.update_yaxes(title_text="€ TTC / kg", rangemode="tozero")
    fig.update_layout(hovermode="x unified")
    return theme.mise_en_forme(fig, hauteur=380)


def graphique_coefficients(resume):
    resume = resume.sort_values("coefficient")
    fig = go.Figure(go.Bar(
        x=resume["coefficient"], y=[p.capitalize() for p in resume["produit"]], orientation="h",
        marker_color=theme.TERRE_CUITE, text=[f"× {c:.1f}".replace(".", ",") for c in resume["coefficient"]], textposition="outside",
        customdata=resume[["prix_gros", "prix_rayon"]].values,
        hovertemplate="%{y} : × %{x:.2f}<br>gros %{customdata[0]:.2f} €/kg · "
                      "supermarché %{customdata[1]:.2f} €/kg<extra></extra>"))
    fig.add_vline(x=1, line_color=theme.ENCRE_CLAIRE, line_dash="dot")
    fig.update_xaxes(title_text="Combien de fois plus cher en supermarché", range=[0, resume["coefficient"].max() * 1.18])
    return theme.mise_en_forme(fig, hauteur=80 + 30 * len(resume))


def afficher():
    theme.appliquer_theme()
    hero("Gros ou supermarché ?",
         "Pour un même produit et une même semaine, combien de fois plus cher il est en rayon "
         "qu'au marché de gros.",
         pastilles=[("Prix au kg, TTC", "vert"), ("FranceAgriMer – RNM", "gris")])

    categorie = donnees.choix_categorie("cat_comparer", ["Fruits et légumes", "Viande"])
    c1, c2 = st.columns([1.5, 1])
    with c1:
        bio = donnees.choix_bio("bio_comparer")
    villes = sorted(donnees.filtrer(categorie=categorie, circuit="Gros", bio="Avec le bio")["ville"].unique())
    options = ["Toutes les villes"] + villes if len(villes) > 1 else villes
    ville = c2.selectbox("Marché de gros", options, index=options.index("Rungis") if "Rungis" in options else 0,
                         key=f"ville_comparer_{categorie}")

    ensemble = deux_circuits(categorie, ville, bio)
    if ensemble.empty:
        st.info("Pas de semaine où le gros et le supermarché ont tous les deux un prix pour ce choix. "
                "Essayez « Avec le bio » ou une autre ville.")
        return
    if categorie == "Viande":
        st.caption("Pour la viande, le prix de gros est souvent celui de la carcasse ou de grosses découpes : "
                   "l'écart avec le rayon comprend aussi la découpe et la préparation.")

    produits = sorted(ensemble["produit"].unique())
    defaut = "tomate" if "tomate" in produits else ("poulet" if "poulet" in produits else produits[0])
    produit = st.selectbox("Produit", produits, index=produits.index(defaut), format_func=str.capitalize,
                           key=f"produit_comparer_{categorie}")
    serie = ensemble[ensemble["produit"] == produit]
    an = serie[serie["semaine"] > serie["semaine"].max() - pd.Timedelta(days=365)]
    dernier = serie.sort_values("semaine").iloc[-1]

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Au marché de gros", f"{donnees.prix_fr(dernier['prix_gros'])} €/kg")
    k2.metric("En supermarché", f"{donnees.prix_fr(dernier['prix_rayon'])} €/kg")
    k3.metric("Écart", f"+{donnees.prix_fr(dernier['prix_rayon'] - dernier['prix_gros'])} €/kg")
    k4.metric("Sur un an, en moyenne", f"× {an['coefficient'].median():.1f}".replace('.', ','))
    st.caption(f"Semaine du {dernier['semaine']:%d/%m/%Y}.")

    theme.section(None, f"{produit.capitalize()} : du gros au rayon",
                  "La zone orange montre ce qui s'ajoute entre le marché de gros et le magasin : transport, "
                  "pertes, salaires, marge… ce n'est pas seulement la marge du supermarché.")
    serie_periode = donnees.choix_periode(f"periode_comparer_{categorie}", serie, defaut=6)
    st.plotly_chart(graphique_deux_courbes(serie_periode), width="stretch", config=donnees.SANS_GRAPHIQUE_OUTILS)

    theme.section(None, "Tous les produits de la catégorie", "Écart médian sur les 12 derniers mois.")
    recents = ensemble[ensemble["semaine"] > ensemble["semaine"].max() - pd.Timedelta(days=365)]
    resume = recents.groupby("produit", as_index=False)[["prix_gros", "prix_rayon", "coefficient"]].median()
    st.plotly_chart(graphique_coefficients(resume), width="stretch", config=donnees.SANS_GRAPHIQUE_OUTILS)

    theme.source("Source : FranceAgriMer – RNM. Prix de gros convertis en TTC (TVA 5,5 %), "
                 "prix médian de la semaine.")
