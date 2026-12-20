"""
Page « Rappels » du dashboard AgroWatch (personne 5).

Question : où trouver les rappels officiels de fruits et légumes ?
Source : RappelConso V2, DGCCRF, API data.economie.gouv.fr (Licence Ouverte 2.0).
Lit data/clean/rappels.csv, produit par  python scripts/api_rappels.py
Les calculs sont dans api/calculs.py (les mêmes que l'API) et les catégories
(type de risque, famille de produit) dans api/categories.py.

Lancer la page seule (depuis le dossier du projet) :
    streamlit run dashboard/page_rappels.py
"""

import html
import os
import sys

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api import calculs  # noqa: E402
from api.categories import COULEURS_TYPES, sans_accents  # noqa: E402
from dashboard.composants import cartes_rappels, pastille_risque, style_composants, verdict  # noqa: E402
from dashboard.habillage import ACCENT, TEXTE, TEXTE_2, TEXTE_3, TRAIT, hero, icone  # noqa: E402
from dashboard.theme import (ENCRE_CLAIRE, TERRE_CUITE, VERT, appliquer_theme, cartes_kpi,  # noqa: E402
                             mise_en_forme, section, source)

SOURCE = ("Source : RappelConso V2, DGCCRF, API data.economie.gouv.fr (Licence Ouverte 2.0). "
          "Fiches officielles : rappel.conso.gouv.fr. Catégories (type de risque, famille) : "
          "regroupement par mots-clés, projet AgroWatch.")

MOIS_COURTS = ["janv.", "févr.", "mars", "avr.", "mai", "juin",
               "juil.", "août", "sept.", "oct.", "nov.", "déc."]

# Produits proposés dans « Mon panier est-il concerné ? » (on peut en taper d'autres)
PANIER_PROPOSE = ["salade", "tomate", "pomme de terre", "carotte", "champignon", "fraise",
                  "pomme", "citron", "épinard", "avocat", "raisin", "datte"]


@st.cache_data
def charger():
    return calculs.rappels()


# ---------------------------------------------------------------------------
# Graphiques
# ---------------------------------------------------------------------------

SANS_BARRE = {"displayModeBar": False}


def evolution(df, lissage, en_part):
    """Aires empilées : rappels par mois et par type de risque.

    lissage : moyenne glissante sur N mois (1 = pas de lissage)
    en_part : True = en % du total du mois, False = en nombre de rappels"""
    mois = df["date_publication"].dt.to_period("M").dt.to_timestamp()
    t = (df.groupby([mois, "type_risque"]).size().unstack(fill_value=0)
           .reindex(columns=list(COULEURS_TYPES), fill_value=0))
    # tous les mois, même ceux sans rappel
    t = t.reindex(pd.date_range(t.index.min(), t.index.max(), freq="MS"), fill_value=0)
    t = t.rolling(lissage, min_periods=1).mean()
    if en_part:
        t = t.div(t.sum(axis=1).replace(0, 1), axis=0) * 100
    fig = go.Figure()
    for type_risque in t.columns:
        fig.add_trace(go.Scatter(
            x=t.index, y=t[type_risque], name=type_risque, stackgroup="un", mode="lines",
            line=dict(width=0.5, color=COULEURS_TYPES[type_risque]),
            hovertemplate="%{x|%m/%Y} : %{y:.1f}" + (" %" if en_part else " rappels") +
                          f"<extra>{type_risque}</extra>"))
    fig.update_yaxes(title_text="% des rappels du mois" if en_part else "rappels par mois",
                     ticksuffix=" %" if en_part else "", range=[0, 100] if en_part else None)
    fig = mise_en_forme(fig, hauteur=420)
    fig.update_layout(hovermode="x unified", margin_t=70,
                      legend=dict(orientation="h", x=0, y=1.02, yanchor="bottom", font_size=11))
    return fig


def barres_cliquables(compte, couleurs=None):
    """Barres horizontales ; on peut cliquer une barre pour filtrer la suite de la page."""
    tableau = compte.sort_values()
    fig = go.Figure(go.Bar(
        x=tableau.values, y=tableau.index, orientation="h",
        marker_color=[(couleurs or {}).get(n, VERT) for n in tableau.index],
        text=tableau.values, textposition="outside", cliponaxis=False,
        hovertemplate="%{y} : %{x} rappels<extra>cliquez pour filtrer</extra>"))
    fig.update_xaxes(title_text="", showticklabels=False, showgrid=False, range=[0, tableau.max() * 1.15])
    fig = mise_en_forme(fig, hauteur=70 + 34 * len(tableau))
    fig.update_layout(clickmode="event+select", dragmode=False, margin_r=40)
    return fig


def comparaison(df, periode_a, periode_b):
    """Écart de répartition entre deux périodes, en points de % (barres divergentes)."""
    annee = df["date_publication"].dt.year
    a = df[annee.between(*periode_a)]["type_risque"].value_counts(normalize=True) * 100
    b = df[annee.between(*periode_b)]["type_risque"].value_counts(normalize=True) * 100
    t = pd.DataFrame({"A": a, "B": b}).reindex(list(COULEURS_TYPES)).fillna(0)
    t["ecart"] = t["B"] - t["A"]
    t = t.sort_values("ecart")
    fig = go.Figure(go.Bar(
        x=t["ecart"], y=t.index, orientation="h",
        marker_color=[TERRE_CUITE if e > 0 else VERT for e in t["ecart"]],
        text=[f"{e:+.1f} pts".replace("-", "−") for e in t["ecart"]], textposition="outside",
        cliponaxis=False, customdata=t[["A", "B"]].values,
        hovertemplate="%{y}<br>période A : %{customdata[0]:.1f} %<br>période B : %{customdata[1]:.1f} %"
                      "<extra></extra>"))
    fig.add_vline(x=0, line_color=ENCRE_CLAIRE, line_width=1)
    limite = max(t["ecart"].abs().max() * 1.35, 5)
    fig.update_xaxes(range=[-limite, limite], ticksuffix=" pts", title_text="")
    fig = mise_en_forme(fig, hauteur=330)
    fig.update_layout(margin_l=10, margin_r=30)
    return fig, len(df[annee.between(*periode_a)]), len(df[annee.between(*periode_b)])


def calendrier(df):
    """Carte de chaleur : une ligne par année, une colonne par mois, couleur = nombre de rappels."""
    t = (df.groupby([df["date_publication"].dt.year, df["date_publication"].dt.month]).size()
           .unstack(fill_value=0).reindex(columns=range(1, 13), fill_value=0).astype(float))
    # Les mois hors de la base (avant le premier rappel ou dans le futur) restent vides
    debut, fin = df["date_publication"].min().replace(day=1), df["date_publication"].max()
    for annee in t.index:
        for mois in t.columns:
            jour = pd.Timestamp(year=annee, month=mois, day=1)
            if jour < debut or jour > fin:
                t.loc[annee, mois] = None
    fig = go.Figure(go.Heatmap(
        z=t.values, x=MOIS_COURTS, y=[str(a) for a in t.index],
        text=t.map(lambda v: "" if pd.isna(v) else f"{int(v)}").values, texttemplate="%{text}",
        colorscale=[[0, "#F7F3E3"], [0.5, "#F6B31B"], [1, TERRE_CUITE]],
        xgap=3, ygap=3, hoverongaps=False, showscale=False,
        hovertemplate="%{x} %{y} : %{z} rappels<extra></extra>"))
    fig.update_yaxes(autorange="reversed", showgrid=False, type="category")
    fig.update_xaxes(showline=False, ticks="", side="top", showgrid=False)
    return mise_en_forme(fig, hauteur=80 + 40 * len(t))


def barres(compte, nom):
    """Petit graphique en barres horizontales (le plus fréquent en haut)."""
    tableau = pd.DataFrame({nom: list(compte.keys()), "rappels": list(compte.values())})
    fig = px.bar(tableau, x="rappels", y=nom, orientation="h", color_discrete_sequence=[TERRE_CUITE])
    fig.update_yaxes(autorange="reversed", title_text="")
    fig.update_traces(hovertemplate="%{y} : %{x} rappels<extra></extra>")
    return mise_en_forme(fig, hauteur=60 + 32 * len(tableau))


def barre_choisie(evenement):
    """Le nom de la barre cliquée dans un graphique (ou None)."""
    try:
        points = evenement.selection.points
    except AttributeError:
        return None
    return points[0]["y"] if points else None


# ---------------------------------------------------------------------------
# « Ma liste de courses est-elle concernée ? »
# ---------------------------------------------------------------------------

def chercher_dans_panier(rappels_recents, produits):
    """Pour chaque produit de la liste, les rappels dont le nom contient ce mot.

    Renvoie une liste de (produit, tableau des rappels trouvés)."""
    noms = rappels_recents["produit"].map(sans_accents)
    resultats = []
    for produit in produits:
        mot = sans_accents(produit)
        # \b = début de mot : « pomme » trouve « pommes » mais pas « dépommé »
        masque = noms.str.contains(r"\b" + mot, regex=True)
        if mot == "pomme":  # « pomme » ne doit pas trouver « pomme de terre »
            masque &= ~noms.str.contains(r"pommes? de terre", regex=True)
        resultats.append((produit, rappels_recents[masque]))
    return resultats


def mon_panier(df_complet, numero):
    section(numero, "Ma liste de courses est-elle concernée ?",
            "Choisissez des produits : on cherche les rappels récents qui les citent. "
            "Un rappel ne concerne que certains lots : vérifiez toujours la fiche officielle.")
    c1, c2 = st.columns([3, 1])
    choix = c1.pills("Produits", PANIER_PROPOSE, selection_mode="multi",
                     default=["salade", "tomate"], key="panier_choix")
    autre = c1.text_input("Un autre produit ?", placeholder="ex. mangue, persil, lentilles",
                          key="panier_autre")
    mois = c2.select_slider("Sur les derniers", options=[1, 3, 6, 12, 24], value=6,
                            format_func=lambda m: f"{m} mois", key="panier_mois")
    produits = list(choix or []) + ([autre.strip()] if autre.strip() else [])
    if not produits:
        st.caption("Ajoutez au moins un produit.")
        return

    depuis = df_complet["date_publication"].max() - pd.DateOffset(months=mois)
    recents = df_complet[df_complet["date_publication"] >= depuis]
    trouves = chercher_dans_panier(recents, produits)

    concernes = [(p, r) for p, r in trouves if len(r)]
    if not concernes:
        verdict(True, f"Aucun rappel sur les {mois} derniers mois pour ces produits.",
                "Aucune fiche officielle ne les cite sur la période.")
        return
    total = sum(len(r) for _, r in concernes)
    verdict(False, f"{total} rappel(s) sur les {mois} derniers mois citent un de ces produits.",
            " · ".join(f"{p.capitalize()} : {len(r)}" for p, r in concernes))
    for produit, r in concernes:
        with st.expander(f"{produit.capitalize()} : {len(r)} rappel(s)", expanded=len(concernes) == 1):
            cartes_rappels(r.head(8))


# ---------------------------------------------------------------------------
# La page
# ---------------------------------------------------------------------------

def fiche_detail(r):
    """Panneau de détail d'un rappel (à droite de la liste), comme une fiche produit."""
    def champ(valeur, libelle):
        return (f'<div class="p5-champ"><div class="v">{html.escape(str(valeur) or "—")}</div>'
                f'<div class="l">{html.escape(libelle)}</div></div>')

    def bloc(titre, texte):
        if not str(texte).strip():
            return ""
        return f'<div class="p5-bloc"><div class="t">{html.escape(titre)}</div><div>{html.escape(str(texte))}</div></div>'

    image = r.get("image", "")
    photo = f'<div class="p5-detail-photo"><img src="{html.escape(image)}" alt=""></div>' if image else ""
    lien = r.get("lien_fiche", "")
    st.markdown(
        f'<div class="p5-detail">'
        f'<h2>{html.escape(r["produit"].capitalize())}</h2>'
        f'<div class="p5-ligne">{pastille_risque(r["type_risque"])}'
        f'<span class="p5-id">Fiche {html.escape(r.get("id_fiche", ""))}</span></div>'
        f'<div class="p5-champs">{champ(r.get("marque", "") or "sans marque", "Marque")}'
        f'{champ(r["date_publication"].strftime("%d/%m/%Y"), "Publié le")}'
        f'{champ(r.get("famille", ""), "Famille")}</div>'
        f'<div class="p5-detail-corps">{photo}<div>'
        f'{bloc("Motif du rappel", r.get("motif", ""))}{bloc("Risque", r.get("risque", ""))}'
        f'{bloc("Que faire ?", r.get("conduite_a_tenir", ""))}'
        f'{bloc("Distributeurs", r.get("distributeurs", ""))}{bloc("Zone de vente", r.get("zone_vente", ""))}'
        f'</div></div>'
        + (f'<a class="p5-bouton" href="{html.escape(lien)}" target="_blank">Ouvrir la fiche officielle</a>'
           if lien else "")
        + '</div>', unsafe_allow_html=True)


def liste_et_detail(df):
    """Onglet « Rappels » : liste filtrable à gauche, fiche détaillée à droite."""
    gauche, droite = st.columns([5, 7], gap="large")
    with gauche:
        with st.container(key="p5panneau_liste"):
            ordre = st.segmented_control("Ordre", ["Plus récents", "Plus anciens"], default="Plus récents",
                                         key="ordre_liste", label_visibility="collapsed")
            comptes = df["type_risque"].value_counts()
            options = ["Tous"] + list(comptes.index)
            nombres = {"Tous": len(df), **comptes.to_dict()}
            choix = st.pills("Type de risque", options, default="Tous", key="puce_liste",
                             format_func=lambda o: f"{o}  {nombres[o]}", label_visibility="collapsed")
            liste = df if choix in (None, "Tous") else df[df["type_risque"] == choix]
            liste = liste.sort_values("date_publication", ascending=(ordre == "Plus anciens"))
            if liste.empty:
                st.info("Aucun rappel pour ce choix.")
                return
            par_page = 8
            pages = max(1, -(-len(liste) // par_page))
            page = st.session_state.get("page_liste", 1)
            page = min(page, pages)
            morceau = liste.iloc[(page - 1) * par_page: page * par_page]

            def etiquette(i):
                r = liste.loc[i]
                marque = r["marque"] or "sans marque"
                return f"**{r['produit'].capitalize()[:70]}**  \n{marque} · {r['date_publication']:%d/%m/%Y}"

            choisi = st.radio("Rappels", list(morceau.index), format_func=etiquette, key=f"liste_{choix}_{ordre}_{page}",
                              label_visibility="collapsed")
            c1, c2, c3 = st.columns([1, 2, 1], vertical_alignment="center")
            if c1.button("‹", key="page_moins", disabled=page <= 1, width="stretch"):
                st.session_state.page_liste = page - 1
                st.rerun()
            c2.markdown(f'<div style="text-align:center;color:#8A948C;font-size:.84rem">'
                        f'Page {page} sur {pages} · {len(liste)} rappels</div>', unsafe_allow_html=True)
            if c3.button("›", key="page_plus", disabled=page >= pages, width="stretch"):
                st.session_state.page_liste = page + 1
                st.rerun()
    with droite:
        fiche_detail(liste.loc[choisi])


def afficher():
    appliquer_theme()
    style_composants()
    st.markdown(_CSS_PAGE, unsafe_allow_html=True)
    if not calculs.rappels_existent():
        hero("Rappels de fruits et légumes", "Les rappels officiels publiés par l'État.",
             fil=["Tableau de bord", "Rappels"], pastilles=[("Données absentes", "jaune")])
        st.error("Fichier `data/clean/rappels.csv` absent. Dans le terminal, lancez : "
                 "`python scripts/api_rappels.py`")
        return
    tout = charger()
    hero("Rappels de fruits et légumes",
         "Les rappels officiels publiés par l'État : pourquoi, quand, et où trouver la fiche de chacun.",
         fil=["Tableau de bord", "Rappels"],
         pastilles=[("À jour", "vert"), ("Fruits et légumes", "gris")],
         identifiant=f"Source : RappelConso · {tout['date_publication'].max():%d/%m/%Y}",
         stats=[(len(tout), "rappels"),
                (f"{tout['date_publication'].min():%m/%Y}", "premier rappel"),
                (tout["type_risque"].nunique(), "types de risque"),
                (tout["famille"].nunique(), "familles de produits")])

    # --- Filtres communs à tous les onglets ---
    with st.container(key="p5panneau_filtres"):
        premier = tout["date_publication"].min().to_period("M").to_timestamp().date()
        dernier = tout["date_publication"].max().date()
        c0, c1, c2 = st.columns([3, 2, 2])
        debut, fin = c0.slider("Période", min_value=premier, max_value=dernier, value=(premier, dernier),
                               format="MM/YYYY")
        recherche = c1.text_input("Produit ou marque", placeholder="ex. salade, champignon",
                                  key="recherche_rappels")  # aussi rempli par la recherche du haut
        types_choisis = c2.multiselect("Types de risque", list(COULEURS_TYPES), placeholder="Tous")
    df = tout[tout["date_publication"].dt.date.between(debut, fin)]
    if recherche:
        df = df[df["produit"].str.contains(recherche, case=False, regex=False)
                | df["marque"].str.contains(recherche, case=False, regex=False)]
    if types_choisis:
        df = df[df["type_risque"].isin(types_choisis)]
    if df.empty:
        st.info("Aucun rappel pour ce choix.")
        return
    stats = calculs.stats_rappels(df)

    onglets = st.tabs(["Vue d'ensemble", "Rappels", "Tendances", "Comparer", "Ma liste de courses"])

    # --- Vue d'ensemble ---
    with onglets[0]:
        risque_1 = df["type_risque"].value_counts()
        famille_1 = df["famille"].value_counts().drop("Autres", errors="ignore")
        produit = df["produit"].iloc[0]
        cartes_kpi([
            {"libelle": "Rappels", "valeur": stats["total"], "icone": icone("alerte"),
             "detail": f"{df['marque'].replace('', pd.NA).nunique()} marques concernées"},
            {"libelle": "Risque n°1", "icone": icone("boussole"), "valeur": f"{100 * risque_1.iloc[0] / len(df):.0f} %",
             "detail": risque_1.index[0]},
            {"libelle": "Famille la plus rappelée", "icone": icone("feuille"), "valeur": int(famille_1.iloc[0]) if len(famille_1) else 0,
             "detail": famille_1.index[0] if len(famille_1) else "—"},
            {"libelle": "Dernier rappel", "icone": icone("calendrier"), "valeur": df["date_publication"].max().strftime("%d/%m/%Y"),
             "detail": produit if len(produit) <= 30 else produit[:30] + "…"},
        ])
        section(1, "Quels risques, quels produits ?",
                "Cliquez sur une barre pour ne garder que ce choix dans l'onglet « Rappels ».")
        g, d = st.columns(2)
        with g:
            clic_type = st.plotly_chart(barres_cliquables(df["type_risque"].value_counts(), COULEURS_TYPES),
                                        width="stretch", config=SANS_BARRE, on_select="rerun",
                                        selection_mode="points", key="clic_type")
        with d:
            clic_famille = st.plotly_chart(barres_cliquables(df["famille"].value_counts()),
                                           width="stretch", config=SANS_BARRE, on_select="rerun",
                                           selection_mode="points", key="clic_famille")
        section(2, "Calendrier des rappels", "Une case par mois : plus elle est foncée, plus il y a eu de rappels.")
        st.plotly_chart(calendrier(df), width="stretch", config=SANS_BARRE)

    type_clique, famille_cliquee = barre_choisie(clic_type), barre_choisie(clic_famille)
    choisis = df
    if type_clique:
        choisis = choisis[choisis["type_risque"] == type_clique]
    if famille_cliquee:
        choisis = choisis[choisis["famille"] == famille_cliquee]

    # --- Liste + fiche ---
    with onglets[1]:
        if type_clique or famille_cliquee:
            st.caption("Filtré par le graphique : " + " · ".join(x for x in (type_clique, famille_cliquee) if x)
                       + ". Double-cliquez dans le graphique pour annuler.")
        liste_et_detail(choisis)
        colonnes = [c for c in ["date_publication", "produit", "marque", "type_risque", "famille", "motif",
                                "distributeurs", "lien_fiche"] if c in choisis.columns]
        st.download_button("Exporter en CSV", choisis[colonnes].to_csv(index=False).encode("utf-8-sig"),
                           "rappels_agrowatch.csv", "text/csv", icon=":material/download:")

    # --- Tendances ---
    with onglets[2]:
        c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
        lissage = c1.slider("Lissage (moyenne glissante, en mois)", 1, 12, 3)
        affichage = c2.segmented_control("Afficher", ["Nombre", "Part en %"], default="Nombre")
        st.plotly_chart(evolution(df, lissage, affichage == "Part en %"), width="stretch", config=SANS_BARRE)
        g, d = st.columns(2)
        with g:
            section(1, "Motifs les plus fréquents")
            if stats["motifs"]:
                st.plotly_chart(barres(stats["motifs"], "motif"), width="stretch", config=SANS_BARRE)
        with d:
            section(2, "Risques détaillés")
            if stats["risques"]:
                st.plotly_chart(barres(stats["risques"], "risque"), width="stretch", config=SANS_BARRE)

    # --- Comparer deux périodes ---
    with onglets[3]:
        annees = sorted(tout["date_publication"].dt.year.unique().astype(int))
        if len(annees) >= 2:
            c1, c2 = st.columns(2)
            periode_a = c1.select_slider("Période A", annees, value=(annees[0], annees[len(annees) // 2 - 1]))
            periode_b = c2.select_slider("Période B", annees, value=(annees[len(annees) // 2], annees[-1]))
            fig, n_a, n_b = comparaison(tout, periode_a, periode_b)
            st.plotly_chart(fig, width="stretch", config=SANS_BARRE)
            st.caption(f"Période A : {n_a} rappels · période B : {n_b} rappels. Écart de part de chaque risque, "
                       "en points de pourcentage : orange = plus présent en B, vert = moins présent.")

    # --- Liste de courses ---
    with onglets[4]:
        mon_panier(tout, 1)

    source(SOURCE)


# Styles propres à cette page : liste cliquable et fiche détaillée
_CSS_PAGE = f"""
<style>
  .stApp .st-key-p5panneau_liste {{ padding: 16px; gap: 12px; }}
  .stApp .st-key-p5panneau_liste [role="radiogroup"] {{ gap: 8px; width: 100%; }}
  .stApp .st-key-p5panneau_liste [role="radiogroup"] > div {{ width: 100%; }}
  .stApp .st-key-p5panneau_liste [data-testid="stRadioOption"] {{ width: 100%; margin: 0; padding: 12px 14px;
      border: 1px solid {TRAIT}; border-radius: 10px; background: #FAFBF9; cursor: pointer; }}
  .stApp .st-key-p5panneau_liste [data-testid="stRadioOption"] > div > div:first-child {{ display: none; }}
  .stApp .st-key-p5panneau_liste [data-testid="stRadioOption"] p {{ font-size: 0.84rem; color: {TEXTE_3};
      line-height: 1.5; }}
  .stApp .st-key-p5panneau_liste [data-testid="stRadioOption"] strong {{ color: {TEXTE}; font-weight: 500;
      font-size: 0.92rem; }}
  .stApp .st-key-p5panneau_liste [data-testid="stRadioOption"]:hover {{ background: #fff; }}
  .stApp .st-key-p5panneau_liste [data-testid="stRadioOption"][data-selected="true"] {{ background: #fff;
      box-shadow: inset 3px 0 0 {ACCENT}; }}
  .p5-detail {{ background: #fff; border: 1px solid {TRAIT}; border-radius: 16px; padding: 24px 28px;
      box-shadow: 0 1px 2px rgba(16, 24, 20, .04), 0 2px 8px rgba(16, 24, 20, .04); }}
  .p5-detail h2 {{ font-size: 1.5rem !important; line-height: 1.3; margin: 0 0 12px 0 !important; padding: 0 !important; }}
  .p5-ligne {{ display: flex; gap: 12px; align-items: center; margin-bottom: 20px; }}
  .p5-ligne .p5-pastille {{ margin: 0; }}
  .p5-champs {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-bottom: 20px; }}
  .p5-champ {{ background: #F4F5F2; border-radius: 10px; padding: 12px 14px; }}
  .p5-champ .v {{ font-weight: 500; color: {TEXTE}; font-size: 0.94rem; white-space: nowrap; overflow: hidden;
      text-overflow: ellipsis; }}
  .p5-champ .l {{ color: {TEXTE_3}; font-size: 0.8rem; margin-top: 2px; }}
  .p5-detail-corps {{ display: grid; grid-template-columns: 160px 1fr; gap: 20px; }}
  .p5-detail-photo {{ width: 160px; height: 160px; border: 1px solid {TRAIT}; border-radius: 10px; overflow: hidden;
      background: #fff; }}
  .p5-detail-photo img {{ width: 100%; height: 100%; object-fit: contain; }}
  .p5-bloc {{ margin-bottom: 14px; font-size: 0.9rem; color: {TEXTE}; line-height: 1.5; }}
  .p5-bloc .t {{ color: {TEXTE_3}; font-size: 0.78rem; font-weight: 500; text-transform: uppercase;
      letter-spacing: 0.04em; margin-bottom: 2px; }}
  .p5-bouton {{ display: inline-block; margin-top: 8px; background: {ACCENT}; color: #fff !important;
      text-decoration: none !important; padding: 10px 18px; border-radius: 10px; font-weight: 500; font-size: 0.9rem; }}
</style>
"""


if __name__ == "__main__":
    st.set_page_config(page_title="AgroWatch · Rappels", page_icon="⚠️", layout="wide")
    afficher()
