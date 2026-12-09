# Personne 5 : dashboard, rappels, poisson

À lire d'abord : [les consignes pour tous](README.md).

## 1. Collecter 1 marché

```
python -m scripts.collecter gms_poisson
python -m scripts.verifier gms_poisson
```

- [ ] Affiche « TOUT EST BON »
- [ ] Les fichiers sont dans la Release, avec `rappels.csv`

## 2. Réunir toutes les pages
Télécharger les CSV propres de tout le monde dans `data/clean/`, puis :

```
python common/base.py
python -m streamlit run dashboard/app.py
```

- [ ] Chaque page s'ouvre sans erreur

## 3. Adapter le dashboard aux nouvelles données
- [ ] **Accueil** (`dashboard/app.py`) : la carte « Stades de marché » affiche le nombre de marchés sur 4. Avec 40 marchés, elle serait fausse
- [ ] **Accueil** : le texte parle seulement de fruits et légumes
- [ ] **Comparaison Rungis et magasins** (`api/calculs.py`, `ecart_gros_rayon`) : elle prend tous les grossistes. Garder seulement Rungis (`code_marche` 123), ou la ville choisie
- [ ] **Nouvelle page** pour la viande, le poisson, les produits laitiers et œufs, et les fleurs. Attention : beaucoup de prix ne sont pas au kilo (litre, 6 œufs, 10 tiges), donc afficher la colonne `unite`
- [ ] **Filtre par ville** pour les grossistes : Rungis 123, Lyon 95 et 97, Lille 108, Avignon 30, Bordeaux 71, Marseille 52, Nantes 110, Nice 31, Strasbourg 27, Toulouse 66
- [ ] **Filtres bio et origine** : utiliser `dashboard/filtres.py` de la personne 3

## 4. Finir l'analyse des rappels
- [ ] Notebook `analyses/5_rappels_vente_directe.ipynb` avec un graphique et des conclusions

## 5. Ouvrir la PR
- [ ] Depuis `personne-5`, en dernier

## 6. PDF : l'utilisation des données
- [ ] Les statistiques, les observations et les conclusions envoyées par tout le monde
- [ ] Des captures du dashboard

## À envoyer aux autres
- [ ] À la personne 3 : tes problèmes rencontrés
