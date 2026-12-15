import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from dashboard import donnees, theme
from dashboard.habillage import hero

COULEURS_VILLES = ["#1F5A2E", "#D2622A", "#3C6E91", "#F6B31B", "#6CBF4B", "#7A5195",
                   "#B5577E", "#8A6540", "#9ACD4E", "#C0392B"]


def prix_recents(df):
    fin = df["semaine"].max()
    recents = df[df["semaine"] > fin - pd.Timedelta(days=91)]
    return recents.groupby("ville", as_index=False)["prix"].median()


def carte(recents, unite):
    points = recents.merge(donnees.coordonnees(), on="ville")
    mediane = points["prix"].median()
    points["ecart"] = (points["prix"] / mediane - 1) * 100
    fig = go.Figure(go.Scattergeo(
        lat=points["lat"], lon=points["lon"], text=points["ville"], mode="markers+text",
        textposition="top center", textfont=dict(size=12, color=theme.ENCRE),
        marker=dict(size=18 + 10 * (points["prix"] / points["prix"].max()), color=points["ecart"],
                    colorscale=theme.ECHELLE_PRIX, cmid=0, line=dict(width=1.5, color="white"),
                    colorbar=dict(title=dict(text="écart", side="top"), ticksuffix=" %",
                                  thickness=10, len=0.7, outlinewidth=0)),
        customdata=points[["prix", "ecart"]].values,
        hovertemplate="<b>%{text}</b><br>%{customdata[0]:.2f} " + unite + "<br>%{customdata[1]:+.0f} % "
                      "par rapport à la médiane<extra></extra>"))
    fig.update_geos(scope="europe", resolution=50, lonaxis_range=[-5, 9.5], lataxis_range=[41.5, 51.5],
                    showcountries=True, countrycolor="#B9C4B3", showland=True, landcolor="#E6EEDF",
                    showcoastlines=True, coastlinecolor="#B9C4B3", showocean=True, oceancolor="#F3F7F9", showlakes=False, showframe=False,
                    bgcolor="rgba(0,0,0,0)")
    fig = theme.mise_en_forme(fig, hauteur=520)
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0))
    return fig


def classement(recents, unite):
    r = recents.sort_values("prix", ascending=False)
    mediane = r["prix"].median()
    couleurs = [theme.TERRE_CUITE if p > mediane else theme.VERT for p in r["prix"]]
    fig = go.Figure(go.Bar(x=r["prix"], y=r["ville"], orientation="h", marker_color=couleurs,
                           text=[f"{donnees.prix_fr(p)} €" for p in r["prix"]], textposition="outside",
                           hovertemplate="%{y} : %{x:.2f} " + unite + "<extra></extra>"))
    fig.add_vline(x=mediane, line_color=theme.ENCRE_CLAIRE, line_dash="dot")
    fig.update_xaxes(title_text=unite, range=[0, r["prix"].max() * 1.2])
    return theme.mise_en_forme(fig, hauteur=80 + 40 * len(r))


def afficher():
    theme.appliquer_theme()
    gros = donnees.filtrer(categorie="Fruits et légumes", circuit="Gros", bio="Avec le bio")
    gros = gros[gros["ville"] != "France"]
    hero("Comparer les villes",
         "Le même produit ne coûte pas le même prix à Lille, Lyon ou Marseille : comparez les marchés de gros "
         "de toute la France.",
         pastilles=[("Fruits et légumes", "vert"), ("Marchés de gros", "gris")],
         stats=[(gros["ville"].nunique(), "villes", "boussole"),
                (gros["produit"].nunique(), "produits", "graphique"),
                (donnees.date_fr(gros["semaine"].max()), "dernier relevé", "calendrier")])
    st.caption("Pour la viande, le poisson, les produits laitiers et les fleurs, FranceAgriMer ne publie que "
               "le marché de Rungis : la comparaison entre villes porte donc sur les fruits et légumes.")

    c1, c2 = st.columns([1.3, 1])
    with c1:
        bio = donnees.choix_bio("bio_villes")
    df = donnees.filtrer(categorie="Fruits et légumes", circuit="Gros", bio=bio)
    df = donnees.unite_principale(df[df["ville"] != "France"])
    villes_par_produit = df[df["semaine"] > df["semaine"].max() - pd.Timedelta(days=365)].groupby("produit")["ville"].nunique()
    produits = sorted(villes_par_produit[villes_par_produit >= 3].index)
    if not produits:
        st.info("Pas assez de villes pour ce choix.")
        return
    produit = c2.selectbox("Produit", produits, index=produits.index("tomate") if "tomate" in produits else 0,
                           format_func=str.capitalize, key=f"produit_villes_{bio}")
    serie = df[df["produit"] == produit]
    unite = serie["unite"].iloc[0]
    hebdo = serie.groupby(["ville", "semaine"], as_index=False)["prix"].median()
    recents = prix_recents(hebdo)

    moins_cher = recents.sort_values("prix").iloc[0]
    plus_cher = recents.sort_values("prix").iloc[-1]
    k1, k2, k3 = st.columns(3)
    k1.metric(f"Le moins cher · {donnees.prix_fr(moins_cher['prix'])} {unite}", moins_cher["ville"])
    k2.metric(f"Le plus cher · {donnees.prix_fr(plus_cher['prix'])} {unite}", plus_cher["ville"])
    k3.metric("Différence", f"{(plus_cher['prix'] / moins_cher['prix'] - 1) * 100:.0f} %")

    st.caption("Chaque marché ne vend pas exactement les mêmes variétés : l'écart vient aussi de ce qui est vendu.")
    gauche, droite = st.columns([1.25, 1])
    with gauche:
        theme.section(None, "Sur la carte", "Prix médian des 3 derniers mois. Vert : moins cher que la médiane des villes.")
        st.plotly_chart(carte(recents, unite), width="stretch", config=donnees.SANS_GRAPHIQUE_OUTILS)
    with droite:
        theme.section(None, "Le classement")
        st.plotly_chart(classement(recents, unite), width="stretch", config=donnees.SANS_GRAPHIQUE_OUTILS)

    theme.section(None, "Dans le temps", "Prix médian de chaque mois, ville par ville.")
    villes = list(recents.sort_values("prix")["ville"])
    choisies = st.pills("Villes", villes, selection_mode="multi", default=villes[:2] + villes[-2:],
                        key=f"pills_villes_{produit}_{bio}")
    hebdo_periode = donnees.choix_periode(f"periode_villes_{produit}", hebdo, defaut=4)
    mensuel = hebdo_periode[hebdo_periode["ville"].isin(choisies or villes)].assign(
        mois=lambda d: d["semaine"].dt.to_period("M").dt.to_timestamp())
    mensuel = mensuel.groupby(["ville", "mois"], as_index=False)["prix"].median()
    mensuel = mensuel.rename(columns={"ville": "produit"}).assign(unite=unite)
    couleurs = dict(zip(villes, COULEURS_VILLES))
    st.plotly_chart(donnees.courbes(mensuel, couleurs=couleurs), width="stretch", config=donnees.SANS_GRAPHIQUE_OUTILS)

    theme.source("Source : FranceAgriMer – RNM, marchés de gros (MIN) de chaque ville.")
