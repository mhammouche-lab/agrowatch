"""
Dashboard AgroWatch : assemble toutes les pages (personne 5).

Lancer depuis le dossier du projet :
    streamlit run dashboard/app.py

Avant, il faut les données :
    python scripts/api_rappels.py     (rappels -> data/clean/rappels.csv)
    python common/base.py             (tous les CSV de data/clean/ -> data/agrowatch.db)

Ajouter la page d'un autre membre : il écrit dashboard/page_xxx.py avec une fonction
afficher(). Elle est déjà prévue dans PAGES ci-dessous : dès que le fichier existe
dans le dossier dashboard/, la page apparaît toute seule. Sinon, on voit « à venir ».
"""

import importlib
import os
import sys

import pandas as pd
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

st.set_page_config(page_title="AgroWatch", layout="wide",
                   page_icon=os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "icone.svg"))

from api import calculs  # noqa: E402
from dashboard.theme import appliquer_theme, chargement_cotations, en_tete, section  # noqa: E402


DONNEES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "clean")
FICHIERS_ACCUEIL = ("rungis.csv", "grossistes_fruits_legumes.csv", "gms_fruits.csv", "gms_legumes.csv")


def date_fr(jour):
    return pd.Timestamp(jour).strftime("%d/%m/%Y") if jour else "Indisponible"


@st.cache_data(show_spinner=False, max_entries=3)
def chiffres_accueil(fichiers):
    codes = set()
    colonnes = ["date_debut", "libelle_brut", "origine", "variete", "conditionnement", "bio", "prix_ttc_kg"]
    prix = pd.DataFrame(columns=colonnes)
    for chemin, _ in fichiers:
        if os.path.basename(chemin) == "rungis.csv":
            prix = pd.read_csv(chemin, usecols=colonnes + ["code_marche"])
            codes.update(prix["code_marche"].unique())
        else:
            codes.update(pd.read_csv(chemin, usecols=["code_marche"])["code_marche"].unique())
    jours = sorted(prix["date_debut"].dropna().unique())[-2:]
    if len(jours) < 2:
        return len(codes), jours[-1] if jours else None, None, []
    cle = ["libelle_brut", "origine", "variete", "conditionnement", "bio"]
    prix = prix.loc[prix["prix_ttc_kg"].gt(0) & prix["libelle_brut"].notna()]
    def extrait(jour):
        return prix.loc[prix.date_debut.eq(jour)].drop_duplicates(cle, keep=False)[cle + ["prix_ttc_kg"]]
    joint = extrait(jours[0]).merge(extrait(jours[1]), on=cle, suffixes=("_avant", "_apres"))
    joint["ecart"] = joint["prix_ttc_kg_apres"] - joint["prix_ttc_kg_avant"]
    changements = []
    for sens, tri in (("Plus forte hausse", joint.loc[joint.ecart.gt(0)].nlargest(1, "ecart")),
                      ("Plus forte baisse", joint.loc[joint.ecart.lt(0)].nsmallest(1, "ecart"))):
        if not tri.empty:
            ligne = tri.iloc[0]
            changements.append((sens, ligne["libelle_brut"], ligne["prix_ttc_kg_apres"], ligne["ecart"]))
    return len(codes), jours[-1], jours[0], changements


@st.cache_data(show_spinner=False, max_entries=3)
def nombre_rappels(modification):
    return len(calculs.rappels()) if calculs.rappels_existent() else None


def accueil():
    appliquer_theme()
    en_tete("AgroWatch : de la ferme au rayon",
            "Comparez les cotations de fruits et légumes. Explorez les prix de saison et les rappels officiels.")
    with st.container(key="accueil_actions"):
        a, b = st.columns(2)
        a.page_link(pages_par_route["panier"], label="Comparer mon panier", icon=":material/shopping_basket:", width="stretch")
        b.page_link(pages_par_route["fruits"], label="Voir les prix de saison", icon=":material/calendar_month:", width="stretch")

    fichiers = []
    for nom in FICHIERS_ACCUEIL:
        chemin = os.path.join(DONNEES, nom)
        if os.path.isfile(chemin):
            fichiers.append((chemin, os.stat(chemin).st_mtime_ns))
    with chargement_cotations("Chargement des cotations…"):
        nb, dernier, precedent, changements = chiffres_accueil(tuple(fichiers))
        rappels = os.path.join(DONNEES, "rappels.csv")
        n_rappels = nombre_rappels(os.stat(rappels).st_mtime_ns if os.path.isfile(rappels) else 0)

    section(None, "À la une")
    if changements:
        st.caption(f"Rungis · variation entre les relevés du {date_fr(precedent)} et du {date_fr(dernier)}, pour des références identiques.")
        for col, (sens, nom, prix, ecart) in zip(st.columns(len(changements)), changements):
            col.metric(sens, f"{prix:.2f} €/kg".replace(".", ","), f"{ecart:+.2f} €/kg".replace(".", ","))
            col.caption(nom)
    else:
        st.info("Aucune variation vérifiable entre deux relevés récents de Rungis.")

    section(None, "Les chiffres clés")
    for col, (libelle, detail, route) in zip(st.columns(3), (
        (f"{nb} séries de prix", "Marchés et rayons présents dans les fichiers de cotations.", "panier"),
        (date_fr(dernier), "Date du dernier relevé disponible à Rungis.", "panier"),
        (f"{n_rappels} rappels officiels" if n_rappels is not None else "Rappels indisponibles",
         "Rappels de fruits et légumes dans les données chargées.", "rappels"),
    )):
        with col.container(border=True):
            st.page_link(pages_par_route[route], label=libelle)
            st.caption(detail)


def pied_de_page():
    st.markdown("""
<section class="aw-footer" aria-label="Sources et mentions">
  <strong>AgroWatch · Observatoire des prix des fruits et légumes</strong>
  <div>Prix : <a href="https://rnm.franceagrimer.fr/rnm/">FranceAgriMer – Réseau des nouvelles des marchés (RNM)</a>.
       Rappels : <a href="https://rappel.conso.gouv.fr/">RappelConso – DGCCRF</a>.</div>
  <div><a href="https://rnm.franceagrimer.fr/rnm/enquetes.shtml">Méthodologie des relevés</a> ·
       <a href="https://rnm.franceagrimer.fr/rnm/infolegal.shtml">Mentions et réutilisation des données RNM</a> ·
       <a href="https://github.com/mhammouche-lab/agrowatch/issues">Contact équipe AgroWatch</a></div>
  <div>Prix d’observation, sans commande ni paiement. Projet M1 Data &amp; IA, Eugenia School.</div>
</section>
""", unsafe_allow_html=True)


def page_a_venir(titre, qui):
    def afficher():
        appliquer_theme()
        en_tete(titre, "Cette rubrique est indisponible pour le moment.")
        st.info("Données indisponibles. Retrouvez les relevés chargés dans Mon panier.")
    return afficher


def charger_page(module, titre, qui):
    """Renvoie la fonction afficher() de dashboard/<module>.py, ou une page « à venir »."""
    try:
        return importlib.import_module(f"dashboard.{module}").afficher
    except ModuleNotFoundError as erreur:
        if erreur.name != f"dashboard.{module}":
            raise  # le fichier existe mais il lui manque une bibliothèque : on veut voir l'erreur
        return page_a_venir(titre, qui)


# (titre dans le menu, fichier dans dashboard/, auteur, adresse, icône)
PAGES = [
    ("Accueil", None, "personne 5", "accueil", ":material/space_dashboard:"),
    ("Les 3 réponses", "page_reponses", "personne 5", "reponses", ":material/insights:"),
    ("Prix des fruits", "page_prix_fruits", "personne 1", "fruits", ":material/nutrition:"),
    ("Prix des légumes", "page_prix_legumes", "personne 2", "legumes", ":material/eco:"),
    ("Mon panier (gros → rayon)", "page_panier", "personne 4", "panier", ":material/shopping_basket:"),
    ("Rappels", "page_rappels", "personne 5", "rappels", ":material/campaign:"),
]

try:
    from dashboard.panier_etat import hydrater, compter_articles, total_courant, couverture_courante
except ModuleNotFoundError as erreur:
    if erreur.name != "dashboard.panier_etat":
        raise
    hydrater = lambda: None
    compter_articles = lambda: 0
    total_courant = lambda: None
    couverture_courante = lambda: (0, 0)
hydrater()
nombre_panier = compter_articles()
montant_panier = total_courant()
badge = ""
if nombre_panier:
    badge = f" ({nombre_panier} article{'s' if nombre_panier > 1 else ''}"
    if montant_panier is not None:
        couverture = couverture_courante()
        prefixe = " · sous-total " if couverture and len(set(couverture)) > 1 else " · "
        badge += prefixe + f"{montant_panier:.2f} €".replace(".", ",")
    badge += ")"

pages = []
pages_par_route = {}
for titre, module, qui, adresse, icone in PAGES:
    fonction = accueil if module is None else charger_page(module, titre, qui)
    if adresse == "panier" and badge:
        titre = "Mon panier" + badge
    pages.append(st.Page(fonction, title=titre, url_path=adresse, icon=icone,
                         default=(module is None)))
    pages_par_route[adresse] = pages[-1]

st.html("""
<style>
[data-testid="stAppDeployButton"], [data-testid="stMainMenu"], #MainMenu,
[data-testid="stStatusWidget"], [data-testid="InputInstructions"] {display:none!important;}
[data-testid="stSidebarNavLink"] {min-height:44px; height:auto; white-space:normal;}
[data-testid="stSidebarNavLink"] span {white-space:normal; overflow-wrap:anywhere; color:#f5fff3;}
[data-testid="stSidebarNavLink"][aria-current="page"] span {color:#0b4a24;}
[data-testid="stAppViewContainer"] :is(button,a,input,select,textarea,summary,[tabindex]):focus-visible {
    outline:3px solid #134c28 !important; outline-offset:3px !important;
}
[data-testid="stSidebar"] :is(a,button):focus-visible {
    outline:3px solid #f6b31b !important; outline-offset:3px !important;
}
[data-testid="stMain"] :is(button,[role=tab],summary) {min-height:44px;}
[data-testid="stMain"] [role=radiogroup] label {min-height:44px;}
[data-testid="stMain"] small, [data-testid="stMain"] [data-testid="stCaptionContainer"] {
    color:#445749;
}
[data-testid="stMetricValue"], [data-testid="stMetricValue"] :is(div,span) {white-space:normal; overflow:visible; text-overflow:clip;}
.st-key-agrowatch_retour button {color:#1f5a2e; font-weight:650;}
.st-key-accueil_actions [data-testid="stPageLink"] a {
    min-height:50px; border:2px solid #1f5a2e; border-radius:12px; font-weight:700; padding:.45rem .8rem;
}
.st-key-accueil_actions [data-testid="stColumn"]:first-child a {background:#174726;color:#fff;}
.st-key-accueil_actions [data-testid="stColumn"]:first-child a :is(p,span,svg) {color:#fff !important;}
.st-key-accueil_actions [data-testid="stColumn"]:first-child a:hover {background:#0b351c;}
.aw-footer {margin-top:2rem;padding:1.15rem 0;border-top:1px solid #afbaa9; color:#394d40; overflow-wrap:anywhere;}
.aw-footer a {color:#1f5a2e;text-decoration:underline;}
@media (max-width:640px) {
    [data-testid="stMainBlockContainer"] {padding-left:1rem;padding-right:1rem;}
    [data-testid="stMain"] [data-testid="stHorizontalBlock"] {flex-wrap:wrap;}
    [data-testid="stMain"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {flex:1 1 100%;min-width:0;}
    [data-testid="stMain"] [data-testid="stPlotlyChart"],
    [data-testid="stMain"] [data-testid="stDataFrame"] {max-width:100%; min-width:0;}
    .aw-bandeau .texte {padding:1.2rem !important;}
    .aw-bandeau h1 {font-size:1.75rem !important;}
    .aw-kpis, .aw-cotes {grid-template-columns:minmax(0,1fr) !important;}
}
</style>
""")
page = st.navigation(pages)
accueil_route = pages_par_route["accueil"].url_path
pages_par_url = {p.url_path: p for p in pages}
historique = st.session_state.setdefault("agrowatch_historique", [])
if not historique or historique[-1] != page.url_path:
    historique.append(page.url_path)

if page.url_path != accueil_route:
    with st.container(key="agrowatch_retour"):
        precedente = historique[-2] if len(historique) > 1 else accueil_route
        if st.button("Retour", type="tertiary", icon=":material/arrow_back:", key="agrowatch_retour_action"):
            historique[:] = historique[:-2] if len(historique) > 1 else []
            st.switch_page(pages_par_url[precedente])

page.run()
pied_de_page()
