# Tableau des données

## Les prix (site RNM de FranceAgriMer)

Une ligne = le prix d'un produit, sur un marché, à une date.

| Nom | Format | Description | Exemple |
|---|---|---|---|
| `product_label` | str | Nom complet, comme sur le site | POMME Golden France 136/180g vrac |
| `product_name` | str | Produit | pomme |
| `variety` | str ou null | Variété | Golden |
| `category` | str | Catégorie : fruits_vegetables, meat, fish, dairy_eggs ou flowers | fruits_vegetables |
| `date` | str (AAAA-MM-JJ) | Début de la semaine, jour du marché, ou 1er du mois pour un prix mensuel | 2026-11-23 |
| `price` | float ou null | Prix moyen en euros, pour l'unité indiquée | 2.47 |
| `price_change` | float ou null | Variation depuis le relevé précédent, en euros | 0.06 |
| `price_min` | float ou null | Prix le plus bas | 1.69 |
| `price_max` | float ou null | Prix le plus haut | 2.99 |
| `unit` | str | Unité du prix : kg, pièce, litre... | kg |
| `tax` | str | Prix TTC (magasins) ou HT (grossistes) | TTC |
| `price_per_kg` | float ou null | Prix TTC au kilo, calculé par nous pour comparer | 2.47 |
| `is_organic` | bool | Bio ou pas | false |
| `origin` | str | France, Import ou inconnue | France |
| `origin_detail` | str ou null | Pays ou région | France |
| `packaging` | str ou null | Conditionnement : vrac, sachet, barquette... | vrac |
| `market_stage` | str | Stade : Détail GMS, Détail magasins bio ou Grossistes | Détail GMS |
| `market_name` | str | Nom du marché | Fruits France DETAIL GMS |
| `market_id` | int | Numéro du marché sur le site | 2503 |
| `source` | str | Source des données | FranceAgriMer - RNM |

`null` = le site ne donne pas l'information. On ne met jamais 0 à la place.
