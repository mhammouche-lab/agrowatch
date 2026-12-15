# Dashboard AgroWatch (personne 5)

Ce dossier contient le dashboard complet de la personne 5. Il fonctionne seul et ne modifie aucun fichier du reste du projet : il a ses propres copies de `common/`, `api/` et `dashboard/`.

## Lancer le dashboard

Depuis le dossier `agrowatch` (Mac ou Linux), avec les fichiers CSV de la release déjà dans `data/clean/` :

```bash
cd personne5_dashboard
pip install -r requirements.txt
mkdir -p data/clean
cp ../data/clean/*.csv data/clean/
python scripts/api_rappels.py
python common/base.py
streamlit run dashboard/app.py
```

`python scripts/api_rappels.py` télécharge les rappels officiels (RappelConso). `python common/base.py` crée la base de données. Il faut le relancer quand les CSV changent.

## Les pages

Accueil, prix de gros, prix en supermarché, gros ou supermarché, catégories, villes, mes produits et panier, calendrier d'achat, rappels, simulateur de prix.

Sources : FranceAgriMer – RNM et RappelConso (DGCCRF).
