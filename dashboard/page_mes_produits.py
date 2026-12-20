from math import isfinite

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from common.marches import ICONES_CATEGORIES
from dashboard import donnees, theme
from dashboard.habillage import hero, pastille

MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
        "septembre", "octobre", "novembre", "décembre"]
LIEUX = {"Supermarché": "En supermarché", "Gros": "Au marché de gros", "Magasin bio": "En magasin bio"}


@st.cache_data(show_spinner=False)
def catalogue():
    df = donnees.semaines()
    return df.groupby("produit")["categorie"].first().to_dict()


def suivi(produit):
    for circuit in ["Supermarché", "Gros", "Magasin bio"]:
        df = donnees.filtrer(circuit=circuit, bio="Sans le bio", produits=[produit])
        if df.empty:
            df = donnees.filtrer(circuit=circuit, bio="Avec le bio", produits=[produit])
        if len(df):
            return circuit, df
    return None, None


def mini_courbe(hebdo, couleur):
    s = hebdo[hebdo["semaine"] > hebdo["semaine"].max() - pd.Timedelta(days=365)]
    fig = go.Figure(go.Scatter(x=s["semaine"], y=s["prix"], mode="lines", fill="tozeroy",
                               line=dict(color=couleur, width=2, shape="spline", smoothing=0.6),
                               fillcolor="rgba(62,155,58,0.08)", hovertemplate="%{x|%d/%m} : %{y:.2f} €<extra></extra>"))
    fig = theme.mise_en_forme(fig, hauteur=90)
    fig.update_layout(margin=dict(l=0, r=0, t=4, b=0), showlegend=False)
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False, rangemode="tozero")
    return fig


def carte_produit(produit, categorie):
    circuit, df = suivi(produit)
    if df is None:
        st.info(f"Pas de prix pour {produit}.")
        return None
    hebdo = donnees.par_semaine(df)
    unite = hebdo["unite"].iloc[0]
    dernier, ecart = donnees.conseil(hebdo)
    saison = donnees.saisonnalite(df)
    meilleurs = saison.sort_values("ecart_pct")["mois"].head(2).tolist()
    evol = donnees.evolution_un_an(donnees.par_mois(df))

    if ecart is None:
        avis, ton = "Pas assez d'historique", "gris"
    elif ecart <= -5:
        avis, ton = "Bon moment pour acheter", "vert"
    elif ecart >= 5:
        avis, ton = "Plus cher que d'habitude", "orange"
    else:
        avis, ton = "Prix habituel", "jaune"

    texte_unite = unite.replace("€ ", "").replace("TTC / ", "")
    if len(evol):
        e = evol["evolution"].iloc[0]
        couleur = "#9A3E14" if e > 0 else "#24621F"
        texte_evol = (f'<span style="color:{couleur};font-weight:600;font-size:.88rem">'
                      f'{"▲" if e > 0 else "▼"} {abs(e):.0f} % en un an</span>')
    else:
        texte_evol = ""
    with st.container(key=f"p5carte_produit_{produit}"):
        st.markdown(f'<div style="font-weight:600;font-size:1.05rem">{ICONES_CATEGORIES.get(categorie, "")} '
                    f'{produit.capitalize()}</div>'
                    f'<div style="color:#5B675E;font-size:.8rem;margin:2px 0 10px 0">'
                    f'{LIEUX[circuit]} · '
                    f'semaine du {dernier["semaine"]:%d/%m/%Y}</div>'
                    f'<div style="display:flex;align-items:baseline;gap:6px;flex-wrap:wrap">'
                    f'<span style="font-weight:700;font-size:1.7rem">{donnees.prix_fr(dernier["prix"])} €</span>'
                    f'<span style="color:#5B675E;font-size:.85rem">/ {texte_unite}</span></div>'
                    f'<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;'
                    f'flex-wrap:wrap;margin-top:6px">{texte_evol}{pastille(avis, ton, point=True)}</div>',
                    unsafe_allow_html=True)
        st.plotly_chart(mini_courbe(hebdo, theme.VERT), width="stretch", config={"staticPlot": True},
                        key=f"mini_{produit}")
        if meilleurs:
            st.caption("Le moins cher en " + " et ".join(MOIS[m - 1] for m in meilleurs))
    return hebdo.assign(produit=produit)


def graphique_ensemble(series):
    fig = go.Figure()
    couleurs = donnees.palette([s["produit"].iloc[0] for s in series])
    for s in series:
        produit = s["produit"].iloc[0]
        s = s[s["semaine"] > s["semaine"].max() - pd.Timedelta(days=365)].copy()
        if s.empty:
            continue
        mois = s.assign(mois=s["semaine"].dt.to_period("M").dt.to_timestamp()).groupby("mois", as_index=False)["prix"].median()
        mois["indice"] = 100 * mois["prix"] / mois["prix"].iloc[0]
        fig.add_trace(go.Scatter(x=mois["mois"], y=mois["indice"], name=produit.capitalize(), mode="lines+markers",
                                 line=dict(color=couleurs[produit], width=2.4, shape="spline", smoothing=0.6),
                                 marker=dict(size=5), hovertemplate="%{y:.0f}<extra>" + produit + "</extra>"))
    fig.add_hline(y=100, line_color=theme.ENCRE_CLAIRE, line_dash="dot")
    fig.update_yaxes(title_text="100 = prix d'il y a un an")
    fig.update_layout(hovermode="x unified")
    return theme.mise_en_forme(fig, hauteur=360)


def totaliser(selection, prix):
    sous_total, absentes = 0.0, []
    for reference, quantite in selection.items():
        valeur = prix.get(reference)
        if valeur is None or not isfinite(valeur) or valeur <= 0:
            absentes.append(reference)
        else:
            sous_total += float(quantite) * valeur
    return round(sous_total, 2), absentes


def dernier_prix(produit, circuit):
    df = donnees.filtrer(circuit=circuit, bio="Sans le bio", produits=[produit])
    if df.empty:
        df = donnees.filtrer(circuit=circuit, bio="Avec le bio", produits=[produit])
    if circuit == "Gros" and (df["ville"] == "Rungis").any():
        df = df[df["ville"] == "Rungis"]
    hebdo = donnees.par_semaine(donnees.prix_comparables(df))
    if hebdo.empty:
        return None
    return hebdo.sort_values("semaine").iloc[-1]


def unite_courte(unite):
    return unite.replace("€ ", "").replace("TTC / ", "").replace("HT / ", "")


def mon_panier(choix):
    theme.section(None, "Mon panier",
                  "Indiquez les quantités que vous achetez : on calcule ce que coûte le même panier en "
                  "supermarché et au marché de gros (Rungis quand il existe).")
    derniers = {c: {p: dernier_prix(p, c) for p in choix} for c in ["Supermarché", "Gros"]}
    unites = {}
    for p in choix:
        for c in ["Supermarché", "Gros"]:
            if derniers[c][p] is not None:
                unites[p] = derniers[c][p]["unite"]
                break
    quantites = {}
    for depart in range(0, len(choix), 4):
        for col, produit in zip(st.columns(4), choix[depart:depart + 4]):
            if produit in unites:
                quantites[produit] = col.number_input(f"{produit.capitalize()} ({unite_courte(unites[produit])})",
                                                      min_value=0.1, value=1.0, step=0.1, key=f"quantite_{produit}")
    if not quantites:
        return
    lignes, totaux = [], {}
    for circuit in ["Supermarché", "Gros"]:
        prix = {p: float(d["prix"]) for p, d in derniers[circuit].items()
                if d is not None and p in unites and d["unite"] == unites[p]}
        montant, absentes = totaliser(quantites, prix)
        totaux[circuit] = (montant, absentes)
        for p in quantites:
            if p not in prix:
                continue
            lignes.append({"Produit": p.capitalize(), "Où": circuit, "Quantité": quantites[p],
                           "Unité": unite_courte(unites[p]), "Prix": prix[p],
                           "Sous-total": round(quantites[p] * prix[p], 2)})

    k1, k2, k3 = st.columns(3)
    for col, circuit, nom in [(k1, "Supermarché", "En supermarché"), (k2, "Gros", "Au marché de gros")]:
        montant, absentes = totaux[circuit]
        if len(absentes) == len(quantites):
            col.metric(nom, "—")
            col.caption("Aucun prix pour ces produits ici.")
        else:
            col.metric(nom, f"{donnees.prix_fr(montant)} €")
            if absentes:
                col.caption("Total des articles cotés. Sans prix ici : " + ", ".join(absentes))
    communs = [p for p in quantites if p not in totaux["Supermarché"][1] and p not in totaux["Gros"][1]]
    if communs:
        rayon = sum(l["Sous-total"] for l in lignes if l["Où"] == "Supermarché" and l["Produit"].lower() in communs)
        gros = sum(l["Sous-total"] for l in lignes if l["Où"] == "Gros" and l["Produit"].lower() in communs)
        if gros > 0:
            k3.metric("Gros → rayon", f"× {rayon / gros:.1f}".replace(".", ","))
            k3.caption(f"Le supermarché est {rayon / gros:.1f} fois plus cher sur les {len(communs)} produits présents aux deux endroits.".replace(".", ",", 1))
    with st.expander("Le détail du panier"):
        st.dataframe(pd.DataFrame(lignes), hide_index=True, width="stretch",
                     column_config={"Prix": st.column_config.NumberColumn(format="%.2f €"),
                                    "Sous-total": st.column_config.NumberColumn(format="%.2f €")})
    st.caption("Estimation à partir des derniers prix relevés. Ce n'est pas un devis : un produit sans prix "
               "n'est jamais compté comme gratuit.")


def enregistrer():
    donnees.ecrire_favoris(st.session_state["mes_produits"])


def afficher():
    theme.appliquer_theme()
    produits = catalogue()
    if "mes_produits" not in st.session_state:
        st.session_state["mes_produits"] = [p for p in donnees.lire_favoris() if p in produits]
    hero("Mes produits et mon panier",
         "Les produits que vous achetez souvent, réunis au même endroit : leur prix, leur évolution, "
         "le bon moment pour les acheter et ce que coûte votre panier.",
         pastilles=[("Enregistré sur cet ordinateur", "vert")])
    if page_comparaison := st.session_state.get("pages_agrowatch", {}).get("comparer-references"):
        st.page_link(page_comparaison, label="Comparer des références", icon=":material/compare_arrows:")


    st.multiselect("Les produits que je suis", sorted(produits), key="mes_produits", on_change=enregistrer,
                   format_func=lambda p: f"{ICONES_CATEGORIES.get(produits[p], '')} {p.capitalize()}",
                   placeholder="Ajoutez un produit : tomate, saumon, poulet, rose…")
    choix = st.session_state["mes_produits"]
    if not choix:
        st.info("Ajoutez des produits ci-dessus pour les suivre.")
        return

    series = []
    for depart in range(0, len(choix), 3):
        colonnes = st.columns(3)
        for col, produit in zip(colonnes, choix[depart:depart + 3]):
            with col:
                hebdo = carte_produit(produit, produits[produit])
                if hebdo is not None:
                    series.append(hebdo)

    if len(series) > 1:
        theme.section(None, "Mes produits sur un an", "Tous partent de 100 il y a un an : on voit tout de suite "
                      "lesquels ont le plus augmenté.")
        st.plotly_chart(graphique_ensemble(series), width="stretch", config=donnees.SANS_GRAPHIQUE_OUTILS)

    mon_panier(choix)

    theme.source("« Bon moment pour acheter » : le dernier prix est au moins 5 % sous le prix habituel à la même "
                 "période des 3 années précédentes. Source : FranceAgriMer – RNM.")
