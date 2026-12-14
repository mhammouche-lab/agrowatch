"""Comparaison exploratoire des historiques RNM des marchés de gros."""
from functools import reduce
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from dashboard.theme import TERRE_CUITE, VERT, mise_en_forme

DONNEES = Path(__file__).resolve().parents[1] / "data" / "clean"
MARCHES = {
    "123": "Rungis", "108": "Lille-Euralimentaire", "110": "Nantes",
    "201": "Rungis bio", "26": "Strasbourg bio", "27": "Strasbourg",
    "30": "Avignon-Cavaillon", "3002": "France bio, grossistes",
    "31": "Nice", "513": "Nantes bio", "52": "Marseille", "66": "Toulouse",
    "71": "Bordeaux-Brienne", "95": "Lyon-Corbas, légumes", "97": "Lyon-Corbas, fruits",
}
IDENTITE = ["libelle_brut", "origine", "bio", "variete", "conditionnement"]
CHAMPS = ["code_marche", "date_debut", "unite", "prix_ttc_kg", "produit", *IDENTITE]
RELEASE = "https://github.com/mhammouche-lab/agrowatch/releases/tag/donnees-2026-11-29"


@st.cache_data(show_spinner=False)
def charger_historiques(fichiers):
    morceaux = [pd.read_csv(chemin, usecols=CHAMPS, dtype={"code_marche": str})
                for chemin, _ in fichiers]
    df = pd.concat(morceaux, ignore_index=True)
    df["prix_ttc_kg"] = pd.to_numeric(df["prix_ttc_kg"], errors="coerce")
    df["date"] = pd.to_datetime(df["date_debut"], errors="coerce")
    df = df.loc[df["unite"].eq("kg") & df["prix_ttc_kg"].gt(0)
                & df["prix_ttc_kg"].lt(float("inf")) & df["code_marche"].isin(MARCHES)
                & df["date"].notna() & df["origine"].isin(["France", "Import"])
                & df["libelle_brut"].notna() & df["produit"].notna()].copy()
    for c in ["produit", *IDENTITE]:
        df[c] = df[c].fillna("").astype(str).str.strip().str.replace(r"\s+", " ", regex=True).str.casefold()
    df = df.loc[df["bio"].isin(["true", "false"]) & df["libelle_brut"].ne("")]
    df["semaine"] = df["date"] - pd.to_timedelta(df["date"].dt.weekday, unit="D")
    return df.drop_duplicates(["code_marche", "date", "produit", *IDENTITE], keep=False)


def references_communes(gauche, droite):
    champs = ["produit", *IDENTITE]
    return (gauche[champs].drop_duplicates().merge(droite[champs].drop_duplicates(), on=champs)
            .sort_values(champs, ignore_index=True))


def prix_par_semaine(df, ref, debut, fin):
    extrait = df.loc[df["date"].between(debut, fin)]
    for c in ["produit", *IDENTITE]:
        extrait = extrait.loc[extrait[c].eq(ref[c])]
    # Conserve le dernier relevé réel de la semaine (pas de prix estimé).
    return extrait.sort_values("date").drop_duplicates("semaine", keep="last").set_index("semaine")


def afficher_historique():
    st.session_state.setdefault("explorer_gros_visible", False)

    def ouvrir_ou_fermer():
        st.session_state["explorer_gros_visible"] = not st.session_state["explorer_gros_visible"]

    visible = st.session_state["explorer_gros_visible"]
    st.button("Masquer les prix de gros" if visible else "Explorer les prix de gros",
              key="explorer_gros", on_click=ouvrir_ou_fermer)
    if not visible:
        return
    with st.container(border=True):
        st.markdown("#### Comparer les marchés de gros")
        st.caption("Même référence RNM, en € TTC/kg. Chaque point affiche la date du relevé. "
                   "Une semaine sans prix reste vide.")
        chemins = (DONNEES / "rungis.csv", DONNEES / "grossistes_fruits_legumes.csv")
        fichiers = tuple((p, p.stat().st_mtime_ns) for p in chemins if p.is_file())
        if not fichiers:
            st.info("Ajoutez les historiques de gros dans le dossier des données pour commencer.")
            st.link_button("Voir les fichiers source", RELEASE)
            return
        df = charger_historiques(fichiers)
        marches = [m for m in MARCHES if m in set(df["code_marche"])]
        if len(marches) < 2:
            st.info("Il manque un deuxième marché. Ajoutez grossistes_fruits_legumes.csv.")
            st.link_button("Voir les fichiers source", RELEASE)
            return
        if len(marches) < len(MARCHES):
            st.caption(f"{len(marches)} séries disponibles sur {len(MARCHES)}.")
        col1, col2 = st.columns(2)
        a = col1.selectbox("Premier marché de gros", marches, format_func=MARCHES.get)
        autres = [m for m in marches if m != a]
        b = col2.selectbox("Deuxième marché de gros", autres, index=autres.index("110") if "110" in autres else 0,
                           format_func=MARCHES.get)
        tiers = [m for m in marches if m not in (a, b)]
        c = st.selectbox("Troisième marché de gros (facultatif)", tiers, index=None,
                         placeholder="Ajouter un troisième marché", format_func=MARCHES.get) if tiers else None
        codes = (a, b, c) if c else (a, b)
        selection = [df.loc[df["code_marche"].eq(m)] for m in codes]
        commun = reduce(references_communes, selection)
        if commun.empty:
            st.info("Aucune référence identique pour les marchés sélectionnés. Changez ou retirez un marché.")
            return
        bas = min(m["date"].min() for m in selection)
        haut = max(m["date"].max() for m in selection)
        premiere = max(bas, haut - pd.DateOffset(years=1))
        cles = ["produit", *IDENTITE]
        colonnes = [*cles, "semaine"]
        recentes = [m.loc[m["date"].between(premiere, haut), colonnes].drop_duplicates()
                    for m in selection]
        couverture = (reduce(lambda x, y: x.merge(y, on=colonnes), recentes)
                      .groupby(cles, as_index=False).size().rename(columns={"size": "communes"}))
        commun = (commun.merge(couverture, how="left", on=cles)
                  .sort_values(["communes", "produit", "libelle_brut"], ascending=[False, True, True]))
        produits = sorted(commun["produit"].unique())
        produit = st.selectbox("Produit à comparer", produits,
                               index=produits.index(commun.iloc[0]["produit"]), format_func=str.capitalize)
        choix = commun.loc[commun["produit"].eq(produit)].reset_index(drop=True)
        i = st.selectbox("Référence RNM", list(choix.index), format_func=lambda i:
                         f"{choix.loc[i, 'libelle_brut'].upper()} · {choix.loc[i, 'origine'].capitalize()} · "
                         f"{'Bio' if choix.loc[i, 'bio'] == 'true' else 'Conventionnel'}",
                         key=f"historique_gros_reference_{a}_{b}_{c}_{produit}")
        ref = choix.loc[i]
        bornes = st.date_input("Période à comparer", value=(premiere.date(), haut.date()),
                               min_value=bas.date(), max_value=haut.date(), format="DD/MM/YYYY")
        if len(bornes) != 2:
            st.caption("Choisissez une date de début puis une date de fin.")
            return
        debut, fin = map(pd.Timestamp, bornes)
        debut_iso, fin_iso = (j - pd.Timedelta(days=j.weekday()) for j in (debut, fin))
        semaines = pd.date_range(debut_iso, fin_iso, freq="W-MON")
        series = [prix_par_semaine(m, ref, debut, fin).reindex(semaines) for m in selection]
        nb = int(pd.concat([ligne["prix_ttc_kg"].notna() for ligne in series], axis=1).all(axis=1).sum())
        if not any(s["prix_ttc_kg"].notna().any() for s in series):
            st.info("Aucun relevé de cette référence sur la période choisie.")
            return
        groupe = "les trois marchés" if c else "les deux marchés"
        st.write(f"**{nb} semaine(s) avec un prix dans {groupe}.**")
        if not nb:
            st.info("Aucune semaine avec un prix pour tous les marchés sélectionnés.")
        fig = go.Figure()
        tableau = pd.DataFrame({"Semaine du": semaines.date})
        for code, s, couleur in zip(codes, series, (VERT, TERRE_CUITE, "#4b5e98")):
            nom = MARCHES[code]
            dates = s["date"].dt.strftime("%d/%m/%Y")
            fig.add_scatter(x=semaines, y=s["prix_ttc_kg"], customdata=dates,
                            name=nom, mode="lines+markers", connectgaps=False, line_color=couleur,
                            hovertemplate="Relevé : %{customdata}<br>%{y:.2f} € TTC/kg<extra>%{fullData.name}</extra>")
            tableau[f"{nom} · date"] = dates.to_numpy()
            tableau[f"{nom} · €/kg TTC"] = s["prix_ttc_kg"].to_numpy()
        fig.update_yaxes(title_text="€ TTC / kg")
        st.plotly_chart(mise_en_forme(fig, hauteur=340), width="stretch")
        with st.expander("Voir les dates et les prix relevés"):
            st.dataframe(tableau, hide_index=True, width="stretch", height=290)
        st.link_button("Voir les fichiers source", RELEASE)
