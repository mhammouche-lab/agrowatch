import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from common.marches import CATEGORIES, ICONES_CATEGORIES
from dashboard import donnees, theme
from dashboard.habillage import hero

TEXTES = {
    "Gros": ("Prix de gros",
             "Ce que paient les commerçants et les restaurateurs au marché de gros, avant que les produits "
             "arrivent en magasin."),
    "Supermarché": ("Prix en supermarché",
                    "Ce que vous payez en grande surface, relevé chaque semaine par FranceAgriMer."),
}


def graphique_evolutions(evol):
    evol = evol.sort_values("evolution")
    if len(evol) > 16:
        evol = evol.iloc[list(range(8)) + list(range(len(evol) - 8, len(evol)))]
    couleurs = [theme.TERRE_CUITE if e > 0 else theme.VERT for e in evol["evolution"]]
    fig = go.Figure(go.Bar(
        x=evol["evolution"], y=[p.capitalize() for p in evol["produit"]], orientation="h",
        marker_color=couleurs, text=[f"{e:+.0f} %" for e in evol["evolution"]], textposition="outside",
        hovertemplate="%{y} : %{x:+.1f} % en un an<extra></extra>"))
    fig.add_vline(x=0, line_color=theme.ENCRE_CLAIRE, line_width=1)
    marge = max(5, evol["evolution"].abs().max() * 0.25)
    fig.update_xaxes(ticksuffix=" %", title_text="Évolution sur un an (3 derniers mois vs l'an dernier)",
                     range=[min(0, evol["evolution"].min()) - marge, max(0, evol["evolution"].max()) + marge])
    return theme.mise_en_forme(fig, hauteur=80 + 28 * len(evol))


def page_circuit(circuit):
    theme.appliquer_theme()
    titre, sous_titre = TEXTES[circuit]
    tout = donnees.filtrer(circuit=circuit, bio="Avec le bio")
    disponibles = [c for c in CATEGORIES if c in set(tout["categorie"])]
    absentes = [c for c in CATEGORIES if c not in disponibles]

    hero(titre, sous_titre,
         pastilles=[(f"Dernier relevé : {donnees.date_fr(tout['semaine'].max())}", "vert"),
                    ("FranceAgriMer – RNM", "gris")],
         stats=[(len(disponibles), "catégories", "couches"),
                (tout["produit"].nunique(), "produits", "graphique"),
                (tout.loc[tout["ville"] != "France", "ville"].nunique() if circuit == "Gros" else "France", "villes" if circuit == "Gros" else "zone", "boussole"),
                ((tout["semaine"].min() + pd.Timedelta(days=7)).year, "suivi depuis", "calendrier")])

    categorie = donnees.choix_categorie(f"cat_{circuit}", disponibles)
    if absentes and circuit == "Supermarché":
        st.caption("Pas de relevé en supermarché pour " + ", ".join(a.lower() for a in absentes)
                   + " dans les données FranceAgriMer. Vous les trouvez dans les prix de gros.")

    c1, c2, c3 = st.columns([1.5, 1, 1.5])
    with c1:
        bio = donnees.choix_bio(f"bio_{circuit}")
    ville = None
    if circuit == "Gros":
        villes = sorted(tout.loc[tout["categorie"] == categorie, "ville"].unique())
        options = ["Toutes les villes"] + villes if len(villes) > 1 else villes
        ville = c2.selectbox("Ville", options, key=f"ville_{circuit}_{categorie}")

    df = donnees.filtrer(categorie=categorie, circuit=circuit, ville=ville, bio=bio)
    if df.empty:
        st.info("Aucun prix pour ce choix. Essayez « Avec le bio » ou une autre ville.")
        return
    with c3:
        df_periode = donnees.choix_periode(f"periode_{circuit}", df)

    produits = sorted(df["produit"].unique())
    cle = f"produits_{circuit}_{categorie}"
    if cle not in st.session_state:
        st.session_state[cle] = donnees.produits_les_plus_suivis(df)
    choix = st.multiselect("Produits à afficher", produits, key=cle, format_func=str.capitalize,
                           placeholder="Choisissez des produits")

    mensuel_tout = donnees.par_mois(df)
    evol = donnees.evolution_un_an(mensuel_tout)

    if choix:
        couleurs = donnees.palette(choix)
        cartes = evol[evol["produit"].isin(choix)].set_index("produit").reindex(choix).dropna(subset=["prix"])
        donnees.cartes_prix([{"nom": p.capitalize(), "couleur": couleurs[p], "prix": r["prix"], "unite": r["unite"],
                              "evolution": r["evolution"], "detail": f"Prix de {donnees.date_fr(r['mois'])}"}
                             for p, r in cartes.iterrows()])
        theme.section(None, "L'évolution des prix", "Prix médian de chaque mois. Survolez la courbe pour lire les valeurs.")
        mensuel = donnees.par_mois(df_periode[df_periode["produit"].isin(choix)])
        st.plotly_chart(donnees.courbes(mensuel, couleurs=couleurs), width="stretch",
                        config=donnees.SANS_GRAPHIQUE_OUTILS)
        if mensuel["unite"].nunique() > 1:
            st.caption("Ces produits n'ont pas tous la même unité de prix : comparez plutôt leur évolution.")

    theme.section(None, f"Ce qui a le plus bougé en un an · {ICONES_CATEGORIES[categorie]} {categorie}",
                  "En vert les produits moins chers que l'an dernier, en orange ceux qui ont augmenté.")
    if evol.empty:
        st.info("Pas assez d'historique pour calculer une évolution sur un an.")
    else:
        st.plotly_chart(graphique_evolutions(evol), width="stretch", config=donnees.SANS_GRAPHIQUE_OUTILS)
        with st.expander("Voir tous les prix de la catégorie"):
            tableau = evol.sort_values("produit").assign(produit=lambda d: d["produit"].str.capitalize())
            st.dataframe(tableau[["produit", "prix", "unite", "evolution"]], hide_index=True, width="stretch",
                         column_config={"produit": "Produit",
                                        "prix": st.column_config.NumberColumn("Dernier prix", format="%.2f"),
                                        "unite": "Unité",
                                        "evolution": st.column_config.NumberColumn("En un an", format="%+.0f %%")})

    theme.source("Source : FranceAgriMer – RNM (rnm.franceagrimer.fr). Prix de gros convertis en TTC au kg "
                 "quand c'est possible, sinon dans leur unité d'origine (HT).")


def gros():
    page_circuit("Gros")


def supermarche():
    page_circuit("Supermarché")
