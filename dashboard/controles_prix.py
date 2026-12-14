"""Controls shared by the retail pages."""
import streamlit as st

from dashboard.panier_etat import ajouter_article

MAX_COURBES = 4


def ajouter_depuis_rayon(df, marche, prefixe):
    """Select an exact priced reference instead of adding a product median."""
    cotes = df.dropna(subset=["date_debut", "libelle_brut", "prix_ttc_kg"])
    cotes = cotes.loc[cotes["prix_ttc_kg"].gt(0)].sort_values("date_debut", ascending=False)
    if cotes.empty:
        return
    with st.expander("Ajouter au panier"):
        produits = sorted(cotes["produit"].dropna().unique())
        if not produits:
            return
        produit = st.selectbox("Produit à ajouter", produits, format_func=str.capitalize, key=f"{prefixe}_add_produit")
        lignes = cotes.loc[cotes["produit"].eq(produit)]
        dates = lignes["date_debut"].dt.strftime("%Y-%m-%d")
        date = st.selectbox("Date du prix", dates.unique(), key=f"{prefixe}_add_date")
        lignes = lignes.loc[dates.eq(date)].drop_duplicates("libelle_brut", keep=False)
        if lignes.empty:
            st.info("Aucune référence avec un prix unique à cette date.")
            return
        prix = lignes.set_index("libelle_brut")["prix_ttc_kg"].to_dict()
        reference = st.selectbox("Référence exacte", list(prix), key=f"{prefixe}_add_ref")
        st.caption(f"{prix[reference]:.2f} € TTC/kg")
        if st.button("Ajouter au panier", key=f"{prefixe}_add_button"):
            ajouter_article(marche, reference, date, prix=float(prix[reference]))
            st.success("Article ajouté. Retrouvez-le dans Mon panier.")


def axe_temps(fig):
    fig.update_xaxes(title_text="Date de cotation", nticks=8, automargin=True)
    return fig.update_yaxes(automargin=True)
