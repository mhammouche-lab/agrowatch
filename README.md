# AgroWatch : de la ferme au rayon

Projet de web scraping et d'analyse de données, M1 Data & IA, Eugenia School.

| | |
|---|---|
| **Le dashboard en ligne** | [agrowatch-eugenia.streamlit.app](https://agrowatch-eugenia.streamlit.app/) (le premier chargement peut prendre quelques minutes) |
| **Toutes les données en JSON** | [agrowatch.zip](https://github.com/mhammouche-lab/agrowatch/releases/download/donnees-2026-11-29/agrowatch.zip) (42 Mo ; 852 Mo et 1 377 973 prix une fois décompressé) |
| **Un extrait du JSON** | [data/agrowatch_extrait.json](data/agrowatch_extrait.json) (361 prix : jusqu'à 10 par marché, à la dernière date) |
| **Le script de scraping** | [scripts/collecter.py](scripts/collecter.py) |
| **Un test simple** | [tests/test_scraping_json.py](tests/test_scraping_json.py) : scrape une page et la convertit en JSON |

Le JSON complet n'est pas dans le code, car GitHub refuse les fichiers de plus de 100 Mo. Il est dans la [Release](https://github.com/mhammouche-lab/agrowatch/releases/tag/donnees-2026-11-29) du dépôt, avec les fichiers CSV de chaque marché.

## Objectif du projet

Nous avons récupéré **onze ans de prix des produits frais** sur le site du RNM (Réseau des nouvelles des marchés, FranceAgriMer) : fruits, légumes, viande, poisson, produits laitiers et œufs, fleurs. Le projet répond à trois questions :

1. **De combien le prix augmente-t-il entre le marché de gros et le rayon du supermarché ?**
2. **Quand faut-il acheter ?** (saisons, évolution sur 10 ans, bio ou non)
3. **Où trouver les rappels officiels de produits ?**

Sources : FranceAgriMer - RNM (rnm.franceagrimer.fr), réutilisation autorisée avec mention de la source ; RappelConso, DGCCRF (Licence Ouverte 2.0).

## Les données en bref

| | |
|---|---|
| Prix récupérés | **1 377 973** |
| Période | janvier 2015 → décembre 2026 (depuis mars 2022 pour les magasins bio) |
| Marchés | **40** : 9 en magasin (grandes surfaces et magasins bio), 31 chez les grossistes |
| Produits différents | 398 |
| Rappels de produits | 526 rappels de fruits et légumes, d'avril 2021 à novembre 2026 |

| Produits | Grandes surfaces | Magasins bio | Grossistes |
|---|---|---|---|
| Fruits et légumes | 2503 (fruits), 2502 (légumes) | 3026 (fruits), 3027 (légumes) | Rungis 123, Lyon 95 et 97, Lille 108, Avignon 30, Bordeaux 71, Marseille 52, Nantes 110, Nice 31, Strasbourg 27, Toulouse 66 ; bio : France 3002, Rungis 201, Nantes 513, Strasbourg 26 |
| Viande | 2501 | 3029 | Rungis 153, 156, 157, 158, 159, 162, 168 |
| Poisson | 2500 | - | Rungis 121, 502, 503, 504, 505 |
| Produits laitiers et œufs | 2504 | 3028 | 155, 1458, 3017 |
| Fleurs | - | - | Rungis 122 |

Un marché = une page de prix du site, avec son numéro. Nous avons gardé le **détail** (prix en magasin) et les **grossistes** (prix de gros), et laissé la production, l'expédition et l'import. Une date par semaine (une par mois pour 155 et 3017).

## Comment ça fonctionne

```
liste des dates  →  requête POST (marché + date)  →  page HTML  →  BeautifulSoup
      →  CSV brut  →  nettoyage  →  CSV propre  →  base SQLite  →  analyses, dashboard, JSON
```

1. **Collecte** ([scripts/collecter.py](scripts/collecter.py)) : le site n'a pas d'API. Pour chaque marché, le programme demande la liste des dates publiées, en garde une par semaine, envoie le formulaire du site (requête POST) et lit le tableau des prix avec BeautifulSoup. Une seconde de pause entre deux pages, et arrêt si le site refuse.
2. **Nettoyage** ([common/nettoyage.py](common/nettoyage.py)) : le site écrit tout dans un seul libellé, par exemple « POIRE Abate Fétel hors Fr. vrac ». Le programme le découpe en produit, variété, origine et conditionnement, puis calcule un prix TTC au kilo pour comparer les marchés.
3. **Vérification** ([scripts/verifier.py](scripts/verifier.py)) : colonnes, marchés, dates, doublons, prix nuls ou négatifs.
4. **Base de données** ([common/base.py](common/base.py)) : tous les fichiers dans une base SQLite.
5. **Export JSON** ([scripts/export_json.py](scripts/export_json.py)) : toutes les données dans un seul fichier, avec les noms en anglais (voir « Échantillons »).
6. **Dashboard** ([dashboard/app.py](dashboard/app.py)) et **API** ([api/main.py](api/main.py)) : les résultats, produit par produit.
7. **Mise à jour chaque semaine** ([update_weekly.py](update_weekly.py)) : ajoute seulement les nouvelles semaines.

Le site lui-même est présenté dans [docs/presentation_site.md](docs/presentation_site.md), et le détail de la collecte dans [docs/processus_scraping.md](docs/processus_scraping.md).

### Lancer le projet et le test

```bash
pip install -r requirements.txt
python -m tests.test_scraping_json              # scrape une page et l'écrit en JSON : doit finir par « Le test passe. »
```

Les données sont dans les [Releases](https://github.com/mhammouche-lab/agrowatch/releases) : mettre les CSV propres dans `data/clean/` et les CSV bruts dans `data/raw/`. Pour les recollecter soi-même :

```bash
python -m scripts.collecter gms_fruits --test   # 3 dates seulement, pour vérifier
python -m scripts.collecter gms_fruits          # tout l'historique (la liste des noms est en haut du fichier)
python -m scripts.verifier gms_fruits           # doit finir par « TOUT EST BON »
```

Puis :

```bash
python -m common.base                           # crée la base data/agrowatch.db
streamlit run dashboard/app.py                  # le dashboard
uvicorn api.main:app --reload                   # l'API
python -m scripts.export_json data/raw/*.csv    # le JSON final
python -m unittest discover -s tests -t .       # tous les tests
```

## Échantillons

### Le site

La page des fruits en grande surface (marché 2503). Chaque ligne du tableau devient un prix dans notre JSON.

![La page du site RNM pour les fruits en grande surface](figures/capture_site_rnm.png)

*Source : FranceAgriMer - RNM, capture du 22 décembre 2026.*

### Le JSON

Un prix tiré de [l'extrait](data/agrowatch_extrait.json) :

```json
{
  "product_label": "BANANE Afrique vrac",
  "product_name": "banane",
  "variety": null,
  "category": "fruits_vegetables",
  "date": "2026-11-23",
  "price": 1.73,
  "price_change": -0.11,
  "price_min": 0.99,
  "price_max": 1.99,
  "unit": "kg",
  "tax": "TTC",
  "price_per_kg": 1.73,
  "is_organic": false,
  "origin": "Import",
  "origin_detail": "Afrique",
  "packaging": "vrac",
  "market_stage": "Détail GMS",
  "market_name": "Fruits France DETAIL GMS",
  "market_id": 2503,
  "source": "FranceAgriMer - RNM"
}
```

### Le tableau des données

Les données sont rendues en **JSON**. Une ligne = le prix d'un produit, sur un marché, à une date :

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

Le fichier complet se recrée avec `python -m scripts.export_json data/raw/*.csv`, à partir des CSV bruts de la Release.

### Le dashboard

![La page d'accueil du dashboard](figures/capture_dashboard.png)

## Résultats et graphiques

**Gros → rayon : un produit coûte en médiane 1,5 fois plus cher en rayon qu'au marché de gros de Rungis**
(39 produits comparés en 2025, à la même semaine, prix de gros convertis en TTC). L'écart est presque nul pour le poulet (× 1,06), mais le prix double pour la pomme de terre (× 2,0) et fait plus que doubler pour l'oignon (× 2,3), le porc (× 2,5) ou le saumon (× 2,8). Seul le kiwi ressort moins cher en rayon (× 0,9). Cet écart n'est pas la marge du magasin : il comprend le transport, les pertes et les salaires.
→ [notebook](analyses/4_gros_vs_rayon.ipynb), page « Gros ou supermarché ? » du dashboard

Exemple pour la framboise de France, semaine par semaine :

![Écart entre prix de gros et prix en rayon](figures/ecart_gros_detail.png)

**Saisons des fruits : acheter au bon mois coûte jusqu'à 17 % de moins que la moyenne de l'année.**
La fraise coûte 17 % de moins que sa moyenne en mai, et 27 % de plus en mars. Les agrumes et la pomme sont les moins chers en janvier, les fruits d'été (abricot, pêche, nectarine) en juillet-août, après des débuts de saison chers en mai. La banane, importée toute l'année, ne varie presque pas.
→ [notebook](analyses/1_saisonnalite_fruits.ipynb)

![Prix des fruits mois par mois](figures/heatmap_mois_fruits.png)

**Légumes : environ +34 % en 10 ans en supermarché, avec un saut en 2023.**
La pomme de terre a le plus augmenté (+63 %, de 0,89 à 1,45 €/kg). La courgette est la seule en baisse, et la plus instable : son prix s'écarte en moyenne de 26 % de sa moyenne au cours d'une même année.
→ [notebook](analyses/2_evolution_volatilite.ipynb)

![Évolution du prix des légumes sur 10 ans](figures/evolution_10ans.png)

**Bio : environ +50 % en grande surface, mais pas plus cher en magasin bio.**
À produit, variété, origine et semaine identiques, le bio coûte en médiane 50 % de plus que le conventionnel (le lait seulement +19 %). Pour un produit bio, le magasin spécialisé est au même prix que la grande surface (−3 % en médiane), et souvent moins cher pour les fruits et légumes.
→ [notebook](analyses/3_bio.ipynb)

![Surcoût du bio](figures/bio_vs_conventionnel.png)

**France ou import : à Rungis, le produit importé est souvent moins cher**, par exemple 1,58 €/kg de moins pour la fraise et 4,01 €/kg de moins pour la framboise (médianes, même jour et même produit).
→ [notebook](analyses/4_gros_vs_rayon.ipynb)

**Rappels : 42 % des rappels de fruits et légumes sont dus aux pesticides.**
Le nombre de rappels a augmenté de 79 % entre 2022 (75) et 2025 (134). Sur toute la période, cela fait environ 1,8 rappel par semaine. Les agrumes sont rappelés presque toujours pour des pesticides (27 sur 29), les salades et herbes surtout pour des bactéries.
→ [notebook](analyses/5_rappels_vente_directe.ipynb), page « Les rappels » du dashboard

![Motifs des rappels](figures/rappels_motifs.png)

## Limites

- **Le site change la date sans prévenir :** si aucune page n'existe à la date demandée, il renvoie une autre semaine. Nous gardons toujours la date **écrite sur la page** et retirons les doublons.
- **Les prix ne sont pas tous comparables :** les grossistes sont en HT et les magasins en TTC, les œufs de gros sont vendus par 100 et les fleurs par 10 tiges. Seul le prix TTC au kilo (`price_per_kg`) permet de comparer, et il n'existe que pour les prix au kilo.
- **Ce sont des prix moyens** relevés par le RNM : pour toute la France en magasin, et par marché de gros chez les grossistes. Ce ne sont pas les prix d'un magasin précis.
- **L'écart gros → rayon n'est pas la marge du magasin** (transport, pertes, salaires).
- **Le bio se compare à variété égale :** sinon on compare des tomates cerises bio à des tomates rondes conventionnelles (surcoût de +125 % au lieu de +76 %).
- **Le site a changé certains libellés :** il a retiré « (le kg) » des libellés du marché 3027. Pour ajouter de nouvelles données bio aux anciennes, il faut enlever « (le kg) » des anciens libellés, sinon on crée des doublons.
- **2020 est incomplète** (pas de relevés de mars à septembre, Covid) et les magasins bio ne sont suivis que depuis mars 2022.
- **La vente directe n'est pas étudiée :** nous n'avons pas eu l'accord de l'INRAE pour utiliser les données Pricco.

Les problèmes rencontrés et leurs solutions sont détaillés dans [docs/limites.md](docs/limites.md). Les sources et leurs conditions de réutilisation sont dans [docs/sources.md](docs/sources.md), le respect du site (robots.txt, mentions légales) dans [docs/conformite.md](docs/conformite.md).

## L'équipe

| | Partie |
|---|---|
| Personne 1 | Fruits et viande en grande surface, saisonnalité des fruits, base SQLite, nettoyage et export JSON |
| Personne 2 | Légumes en grande surface, viande et poisson de Rungis, évolution et volatilité, mise à jour chaque semaine |
| Personne 3 | Le bio (magasins bio, lait et œufs), comparaison bio et conventionnel, filtres du dashboard |
| Personne 4 | Grossistes de Rungis et des autres villes, écart gros → rayon, France ou import, page « Mon panier », conformité |
| Personne 5 | Poisson en grande surface, rappels de produits, dashboard et API |

## Calendrier de travail

| Étape | Période prévue |
|---|---|
| Socle et architecture | Semaine 1 |
| Scraping des historiques | Semaines 1 et 2 |
| Nettoyage et normalisation | Mi-semaine 1 à fin de semaine 2 |
| Base de données SQLite | Semaines 1 et 2 |
| Analyses statistiques | Semaines 2 et 3 |
| Dashboard | Semaine 1 à début de semaine 4 |
| Automatisation | Mi-semaine 2 à mi-semaine 4 |
| Tests d'intégration | Semaines 3 et 4 |

Le détail par personne est dans le [planning en PDF](docs/AgroWatch_Calendriers_de_travail.pdf), écrit au début du projet.
