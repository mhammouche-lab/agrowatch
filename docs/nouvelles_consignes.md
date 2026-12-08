# Nouvelles consignes (8 décembre 2026)

Décidées après le point avec le prof.

## 1. Grossistes

- Récupérer les données de **tous les autres marchés de grossistes**, en plus de Rungis.
- Prendre les prix **par semaine**, au lieu de par jour.
- Remonter jusqu'à **2015**, comme pour les fruits et légumes.

Liste des marchés : https://rnm.franceagrimer.fr/prix?MARCHES&FRUITS-ET-LEGUMES&GROSSISTES

## 2. Rendu en JSON

Le prof demande les données en **JSON**, avec pour chaque prix :

- le nom
- le prix
- la variation
- le prix min et le prix max
- bio ou pas
- le type de stade (détail, grossistes...)
- etc.

Exemple :

```json
{
  "nom": "POMME Reinette grise du Canada France +170g vrac",
  "date": "2026-11-23",
  "prix": 3.54,
  "variation": -0.03,
  "min": 2.99,
  "max": 4.2,
  "bio": false,
  "stade": "Détail GMS"
}
```

Le script `scripts/export_json.py` crée ce fichier à partir d'un CSV brut, avec quelques informations en plus (origine, unité, marché...) :

```
python -m scripts.export_json data/raw/gms_fruits_brut.csv
```

Il suffit de mettre le nom de son propre CSV brut. Le JSON est créé dans `data/clean/`.
