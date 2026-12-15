import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from dashboard import donnees, theme
from dashboard.habillage import hero

CLES = ["produit", "unite", "semaine"]
CIRCUITS = {"prix_gros": "Gros", "prix_rayon": "Supermarché", "prix_bio": "Magasin bio"}
COURBES = [("prix_gros", "Au marché de gros", theme.VERT),
           ("prix_rayon", "En supermarché", theme.TERRE_CUITE),
           ("prix_bio", "En magasin bio", theme.BLE)]
DEFAUTS = ["tomate", "poulet", "oeuf"]


def garder_une_unite(tableau):
    paires = tableau[tableau["prix_rayon"].notna() & (tableau["prix_gros"].notna() | tableau["prix_bio"].notna())]
    comptes = paires.groupby(["produit", "unite"]).size().reset_index(name="n")
    gardees = comptes.sort_values("n").groupby("produit").tail(1)[["produit", "unite"]]
    return tableau.merge(gardees, on=["produit", "unite"])


@st.cache_data(show_spinner="Comparaison des prix…")
def comparaison(categorie, ville, bio):
    tableau = None
    for colonne, circuit in CIRCUITS.items():
        df = donnees.filtrer(categorie=categorie, circuit=circuit, ville=ville if circuit == "Gros" else None, bio=bio)
        df = donnees.prix_comparables(df).groupby(CLES, as_index=False)["prix"].median()
        df = df.rename(columns={"prix": colonne})
        tableau = df if tableau is None else tableau.merge(df, on=CLES, how="outer")
    tableau = garder_une_unite(tableau)
    tableau["coefficient"] = tableau["prix_rayon"] / tableau["prix_gros"]
    return tableau.sort_values(["produit", "semaine"])


def graphique_courbes(serie, unite):
    mois = serie.assign(mois=serie["semaine"].dt.to_period("M").dt.to_timestamp())
    mois = mois.groupby("mois", as_index=False)[["prix_gros", "prix_rayon", "prix_bio"]].median()
    fig = go.Figure()
    for colonne, nom, couleur in COURBES:
        if mois[colonne].notna().any():
            fig.add_trace(go.Scatter(x=mois["mois"], y=mois[colonne], name=nom, mode="lines",
                                     line=dict(color=couleur, width=2.8, shape="spline", smoothing=0.6),
                                     hovertemplate="%{y:.2f} €<extra>" + nom + "</extra>"))
    fig.update_yaxes(title_text=f"€ TTC / {unite}", rangemode="tozero")
    fig.update_layout(hovermode="x unified")
    return theme.mise_en_forme(fig, hauteur=400)


def graphique_coefficients(resume):
    resume = resume.sort_values("coefficient")
    couleurs = [theme.TERRE_CUITE if c > 1 else theme.VERT for c in resume["coefficient"]]
    fig = go.Figure(go.Bar(
        x=resume["coefficient"], y=[p.capitalize() for p in resume["produit"]], orientation="h",
        marker_color=couleurs, textposition="outside",
        text=[f"× {c:.1f}".replace(".", ",") for c in resume["coefficient"]],
        customdata=resume[["prix_gros", "prix_rayon", "nom_unite"]].values,
        hovertemplate="%{y} : × %{x:.2f}<br>gros %{customdata[0]:.2f} € · "
                      "supermarché %{customdata[1]:.2f} € (%{customdata[2]})<extra></extra>"))
    fig.add_vline(x=1, line_color=theme.ENCRE_CLAIRE, line_dash="dot")
    fig.update_xaxes(title_text="Prix en supermarché ÷ prix de gros", range=[0, resume["coefficient"].max() * 1.18])
    return theme.mise_en_forme(fig, hauteur=80 + 30 * len(resume))


def euros(prix):
    return "—" if pd.isna(prix) else f"{donnees.prix_fr(prix)} €"


def chiffres_cles(serie, unite):
    paires = serie.dropna(subset=["prix_gros", "prix_rayon"])
    if paires.empty:
        dernier = serie.dropna(subset=["prix_rayon", "prix_bio"]).iloc[-1]
    else:
        dernier = paires.iloc[-1]
    chiffres = [("Au marché de gros", euros(dernier["prix_gros"])), ("En supermarché", euros(dernier["prix_rayon"]))]
    if serie["prix_bio"].notna().any():
        chiffres.append(("En magasin bio", euros(dernier["prix_bio"])))
    if len(paires):
        ecart = dernier["prix_rayon"] - dernier["prix_gros"]
        an = paires[paires["semaine"] > paires["semaine"].max() - pd.Timedelta(days=365)]
        chiffres.append(("Écart gros → rayon", f"{'+' if ecart >= 0 else '−'}{donnees.prix_fr(abs(ecart))} €"))
        chiffres.append(("Médiane sur un an", f"× {an['coefficient'].median():.1f}".replace(".", ",")))
    for colonne, (nom, valeur) in zip(st.columns(len(chiffres)), chiffres):
        colonne.metric(nom, valeur)
    st.caption(f"Prix TTC, unité : {unite}. Semaine du {dernier['semaine']:%d/%m/%Y}.")
    if paires.empty:
        st.caption("Pas de prix de gros comparable pour ce produit : on compare le supermarché et le magasin bio.")


def afficher():
    theme.appliquer_theme()
    hero("Gros ou supermarché ?",
         "Le même produit, la même semaine : son prix au marché de gros, en supermarché et en magasin bio.",
         pastilles=[("Prix TTC", "vert"), ("Magasins bio depuis 2022", "jaune"), ("FranceAgriMer – RNM", "gris")])

    categorie = donnees.choix_categorie("cat_comparer", ["Fruits et légumes", "Viande", "Lait, fromage et œufs"])
    c1, c2 = st.columns([1.5, 1])
    with c1:
        bio = donnees.choix_bio("bio_comparer")
    if bio == "Sans le bio":
        st.caption("Choisissez « Avec le bio » ou « Bio uniquement » pour ajouter les magasins bio.")
    gros = donnees.prix_comparables(donnees.filtrer(categorie=categorie, circuit="Gros", bio=bio))
    if categorie == "Lait, fromage et œufs":
        gros = gros[gros["produit"] == "oeuf"]
    villes = sorted(gros["ville"].unique())
    options = ["Toutes les villes"] + villes if len(villes) != 1 else villes
    ville = c2.selectbox("Marché de gros", options, index=options.index("Rungis") if "Rungis" in options else 0,
                         format_func=lambda v: "France (moyenne nationale)" if v == "France" else v,
                         key=f"ville_comparer_{categorie}_{bio}")

    tableau = comparaison(categorie, ville, bio)
    if tableau.empty:
        st.info("Aucun produit n'a de prix à deux endroits la même semaine pour ce choix. "
                "Essayez « Avec le bio » ou une autre ville.")
        return
    if categorie == "Viande":
        st.caption("Pour la viande, le prix de gros est souvent celui de la carcasse ou de grosses découpes : "
                   "l'écart avec le rayon comprend aussi la découpe et la préparation.")
    if categorie == "Lait, fromage et œufs":
        st.caption("En magasin, nos données ne contiennent que les œufs et le lait UHT. "
                   "Le prix de gros des œufs, donné pour 100, est ramené à une boîte de 6.")

    produits = sorted(tableau["produit"].unique())
    defaut = next((p for p in DEFAUTS if p in produits), produits[0])
    produit = st.selectbox("Produit", produits, index=produits.index(defaut), format_func=str.capitalize,
                           key=f"produit_comparer_{categorie}_{bio}_{ville}")
    serie = tableau[tableau["produit"] == produit]
    unite = serie["unite"].iloc[0].replace("€ TTC / ", "")
    chiffres_cles(serie, unite)

    theme.section(None, f"{produit.capitalize()} : l'évolution des prix",
                  "Entre le marché de gros et le magasin s'ajoutent le transport, les pertes, les salaires et "
                  "la marge : l'écart n'est pas seulement la marge du supermarché.")
    serie_periode = donnees.choix_periode(f"periode_comparer_{categorie}_{produit}", serie, defaut=6)
    st.plotly_chart(graphique_courbes(serie_periode, unite), width="stretch", config=donnees.SANS_GRAPHIQUE_OUTILS)

    paires = tableau.dropna(subset=["coefficient"])
    recents = paires[paires["semaine"] > tableau["semaine"].max() - pd.Timedelta(days=365)]
    if len(recents):
        resume = recents.groupby(["produit", "unite"], as_index=False)[["prix_gros", "prix_rayon", "coefficient"]].median()
        resume["nom_unite"] = resume["unite"].str.replace("€ TTC / ", "")
        theme.section(None, f"Tous les produits comparés ({len(resume)})",
                      "Combien de fois plus cher en supermarché qu'au marché de gros, médiane des 12 derniers mois.")
        st.plotly_chart(graphique_coefficients(resume), width="stretch", config=donnees.SANS_GRAPHIQUE_OUTILS)

    theme.source("Source : FranceAgriMer – RNM. Prix de gros convertis en TTC (TVA 5,5 %). Chaque prix est la médiane "
                 "des variétés et origines relevées : elles ne sont pas toujours les mêmes en gros et en rayon.")
