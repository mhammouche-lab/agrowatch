# AgroWatch : de la ferme au rayon

Projet de web scraping et d'analyse de données, M1 Data & IA, Eugenia School.
On scrape les prix des **produits frais** sur le site du RNM (FranceAgriMer) : fruits, légumes, viande, poisson, produits laitiers et œufs, fleurs. On veut répondre à une question :
**de combien augmente le prix entre le marché de gros et le rayon, quand faut-il acheter, et où trouver les rappels officiels ?**

Source principale : FranceAgriMer - RNM (rnm.franceagrimer.fr), réutilisation autorisée avec mention de la source.
Rappels de produits : API publique RappelConso.

## Le projet en bref (mis à jour le 20 décembre 2026)

**Ce qu'on récupère :** 40 marchés du RNM, seulement en **détail** (prix en magasin) et chez les **grossistes** (prix de gros). Un marché = une page de prix du site, avec son numéro.

| Produits | Grandes surfaces | Magasins bio | Grossistes |
|---|---|---|---|
| Fruits et légumes | 2503 (fruits), 2502 (légumes) | 3026 (fruits), 3027 (légumes) | Rungis 123, Lyon 95 et 97, Lille 108, Avignon 30, Bordeaux 71, Marseille 52, Nantes 110, Nice 31, Strasbourg 27, Toulouse 66 ; bio : France 3002, Rungis 201, Nantes 513, Strasbourg 26 |
| Viande | 2501 | 3029 | Rungis 153, 156, 157, 158, 159, 162, 168 |
| Poisson | 2500 | - | Rungis 121, 502, 503, 504, 505 |
| Produits laitiers et œufs | 2504 | 3028 | 155, 1458, 3017 |
| Fleurs | - | - | Rungis 122 |

**Comment :** pour chaque marché et chaque date, on envoie le formulaire du site (requête POST), on lit le tableau avec BeautifulSoup, on nettoie avec pandas, puis on range tout dans une base SQLite. Le dashboard Streamlit affiche les résultats.

**Période :** une date par semaine (une par mois pour 155 et 3017), depuis 2015 ou depuis la première date disponible (mars 2022 pour les magasins bio).

**Marchés qu'on ne prend pas :** production, expédition et import, car on s'intéresse au prix payé par le client et au prix de gros. On laisse aussi Berlin et Munich (hors France), le gibier 165 (arrêté en 2018), Bordeaux bio 72 (arrêté en 2024) et le porc quotidien 154 (on garde le 168, par semaine).

## Où trouver quoi

| Je cherche... | C'est ici |
|---|---|
| Le site qu'on scrape | [Page des fruits du RNM](https://rnm.franceagrimer.fr/prix?M2503:MARCHE) |
| Le code du scraping | [common/scraper_rnm.py](common/scraper_rnm.py) |
| Le code du nettoyage | [common/nettoyage.py](common/nettoyage.py) |
| Le tableau des données | [Plus bas sur cette page](#le-tableau-des-données) |
| Les données | [Releases](https://github.com/mhammouche-lab/agrowatch/releases), pas dans le code |
| La création du JSON | [scripts/export_json.py](scripts/export_json.py) |
| La base de données SQLite | [common/base.py](common/base.py) |
| La collecte, marché par marché | [scripts/collecter.py](scripts/collecter.py) |
| La vérification des données | [scripts/verifier.py](scripts/verifier.py) |
| L'analyse des fruits | [Notebook](analyses/1_saisonnalite_fruits.ipynb) et [graphique](figures/heatmap_mois_fruits.png) |
| L'analyse des légumes | [Notebook](analyses/2_evolution_volatilite.ipynb) |
| L'analyse du bio | [Notebook](analyses/3_bio.ipynb) |
| La comparaison Rungis et magasins | [Notebook](analyses/4_gros_vs_rayon.ipynb) |
| Le dashboard | [dashboard/app.py](dashboard/app.py) : `python -m common.base`, puis `streamlit run dashboard/app.py` |
| Les tests | [tests/](tests) |
| Qui a fait quoi | [Plus bas sur cette page](#qui-fait-quoi) |
| La présentation du site | [docs/presentation_site.md](docs/presentation_site.md) |
| Les limites rencontrées | [docs/limites.md](docs/limites.md) et [pièges connus du site](#pièges-connus-du-site-rnm) |
| Le plan du rendu PDF | [docs/plan_pdf.md](docs/plan_pdf.md) |

Le travail en cours reste sur la branche de chaque personne, puis rejoint `main` quand il est prêt.

## Le tableau des données

Les données sont rendues en **JSON**. Une ligne = le prix d'un produit, sur un marché, à une date :

| Nom | Format | Description | Exemple |
|---|---|---|---|
| `product_label` | str | Nom complet, comme sur le site | POMME Golden France 136/180g vrac |
| `product_name` | str | Produit | pomme |
| `variety` | str ou null | Variété | Golden |
| `category` | str | Catégorie : fruits_vegetables, meat, fish, dairy_eggs ou flowers | fruits_vegetables |
| `date` | str (AAAA-MM-JJ) | Début de la semaine, jour du marché, ou 1er du mois pour un prix mensuel | 2026-11-23 |
| `price` | float | Prix moyen en euros, pour l'unité indiquée | 2.47 |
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

Pour créer le JSON à partir d'un CSV brut : `python -m scripts.export_json data/raw/gms_fruits_brut.csv`

---

## Démarrer (tout le monde, le premier jour)

```bash
git clone <adresse du dépôt>
cd agrowatch
pip install -r requirements.txt
python -m tests.test_commun      # doit afficher "Tous les tests passent."
```

Puis chacun crée sa branche : `git checkout -b personne-1` (ou 2, 3, 4, 5).

## Ce qui est déjà prêt (le socle commun)

| Fichier | À quoi ça sert |
|---|---|
| `common/scraper_rnm.py` | La fonction de scraping que tout le monde utilise. On change seulement le code du marché. |
| `common/nettoyage.py` | Le découpage des libellés et le calcul du prix TTC au kg, identiques pour tous. |
| `common/schema.md` | Le format des données : les colonnes, dans l'ordre, avec leurs règles. |
| `common/style.py` | Les couleurs et le style des graphiques, et la mention obligatoire de la source. |
| `data/fake.csv` | 10 vraies lignes au bon format, pour commencer les analyses et le dashboard sans attendre. |
| `tests/` | Deux vraies pages du RNM enregistrées et des tests qui vérifient que tout marche. |

Vérifications faites le 25/11/2026 : le robots.txt du RNM n'interdit que `/catalogue?`, les pages `/prix` sont autorisées, et les mentions légales autorisent la réutilisation avec citation de la source.

### Exemple : récupérer ses données

```bash
python -m scripts.collecter gms_legumes --test   # 3 dates seulement, pour vérifier
python -m scripts.collecter gms_legumes          # tout l'historique -> data/raw/gms_legumes_brut.csv et data/clean/gms_legumes.csv
python -m scripts.verifier gms_legumes           # doit finir par « TOUT EST BON »
```

La liste des noms de fichiers et de leurs marchés est dans `FICHIERS`, en haut de `scripts/collecter.py`.

Avant de lancer l'historique complet, testez avec `--test`, et donnez votre adresse de contact au scraper (elle n'est pas écrite dans le code), dans le terminal, avant de lancer le script :

```bash
export AGROWATCH_CONTACT="votre.adresse@ecole.fr"     # Mac / Linux
$env:AGROWATCH_CONTACT = "votre.adresse@ecole.fr"     # Windows (PowerShell)
```

À refaire à chaque nouveau terminal.

---

## Qui fait quoi

### Personne 1 : fruits et viande en grande surface
**Source :** RNM, Fruits France DETAIL GMS, marché **2503** (rnm.franceagrimer.fr/prix?M2503:MARCHE), € TTC/kg, chaque semaine depuis 2015. **En plus :** viande en grande surface **2501** ; grossistes œufs **1458**, fleurs **122**, produits laitiers **155** et **3017**.

**Ce qu'elle fait :**
- Scrape l'historique des fruits en supermarché et le nettoie
- Trouve les mois les moins chers pour chaque fruit
- Construit la page « Prix » des fruits dans le dashboard
- Crée la base SQLite commune à partir des fichiers propres de chacun
- Scrape les 5 marchés en plus
- Réunit les données de tout le monde dans un seul JSON

**Ce qu'elle livre :**
- `data/clean/gms_fruits.csv`, `gms_viande.csv` et `grossistes_oeufs_laitiers_fleurs.csv`
- `analyses/1_saisonnalite_fruits.ipynb` + `figures/heatmap_mois_fruits.png`
- `dashboard/page_prix_fruits.py`
- `data/agrowatch.db` et le script `common/base.py` qui la crée
- Le JSON final (`scripts/export_json.py`) et `docs/tableau_donnees.md`

**Créer la base commune** (après avoir mis les CSV propres dans `data/clean/`) : `python -m common.base`. Détails dans `common/schema.md`, partie 5.

### Personne 2 : légumes en grande surface, viande et poisson de gros
**Source :** RNM, Légumes France DETAIL GMS, marché **2502** (rnm.franceagrimer.fr/prix?M2502:MARCHE), € TTC/kg, chaque semaine depuis 2015. **En plus :** grossistes de Rungis, viande (**153, 156, 157, 158, 159, 162, 168**) et poisson (**121, 502, 503, 504, 505**).

**Ce qu'elle fait :**
- Scrape l'historique des légumes en supermarché et le nettoie
- Analyse l'évolution des prix sur 10 ans et les produits les plus volatils
- Construit la page « Prix » des légumes dans le dashboard
- Met en place la mise à jour automatique chaque semaine
- Scrape les 12 marchés en plus et les ajoute à la mise à jour
- Adapte le nettoyage aux nouveaux produits : unités, TVA des fleurs, dates mensuelles (**fait**)

**Ce qu'elle livre :**
- `data/clean/gms_legumes.csv`, `rungis_viande.csv` et `rungis_poisson.csv`
- `analyses/2_evolution_volatilite.ipynb` + `figures/evolution_10ans.png`, `figures/volatilite.png`
- `dashboard/page_prix_legumes.py`
- `update_weekly.py`

### Personne 3 : le bio
**Sources :** RNM, magasins spécialisés bio, fruits marché **3026** (rnm.franceagrimer.fr/prix?M3026:MARCHE) et légumes marché **3027** (rnm.franceagrimer.fr/prix?M3027:MARCHE), depuis mars 2022 ; plus les lignes « biologique » des fichiers GMS des personnes 1 et 2. **En plus :** magasins bio, lait et œufs **3028** et viande **3029** ; lait et œufs en grande surface **2504**.

**Ce qu'elle fait :**
- Scrape les prix des magasins bio et les nettoie
- Scrape les 3 marchés en plus, et livre `data/clean/gms_lait_oeufs.csv` pour le 2504
- Compare le bio et le conventionnel, puis les magasins bio et les supermarchés
- Crée les filtres bio et origine du dashboard
- Tient à jour ce README et la liste des sources

**Ce qu'elle livre :**
- `data/clean/bio_magasins.csv` (3026, 3027, 3028, 3029 : 20 251 prix, 240 semaines par marché, mars 2022 à novembre 2026) et `data/clean/gms_lait_oeufs.csv` (2504 : 2 994 prix, 2015 à novembre 2026), avec `python -m scripts.collecter bio_magasins` et `python -m scripts.collecter gms_lait_oeufs`
- `analyses/3_bio.ipynb` + `figures/bio_vs_conventionnel.png`, `figures/magasin_bio_vs_gms.png`, `figures/surcout_bio_evolution.png`
- `dashboard/filtres.py`
- `README.md` et `docs/sources.md`

**Utiliser les filtres bio et origine dans une page du dashboard :**
```python
from dashboard.filtres import afficher_filtres
df_filtre = afficher_filtres(df, cle="fruits")   # filtres dans la barre latérale, renvoie le DataFrame filtré
```
Par défaut le filtre bio est sur « Conventionnel », pour ne pas mélanger bio et conventionnel dans les prix moyens. Une page peut changer ça avec `bio_defaut="Tous"` ou `bio_defaut="Bio"`.

### Personne 4 : le prix de gros
**Source :** RNM, MIN de Rungis, marché **123** (rnm.franceagrimer.fr/prix?M0123:MARCHE), € HT/kg, une date par semaine depuis 2015. **En plus :** les grossistes de fruits et légumes des autres villes, Lyon **95** et **97**, Lille **108**, Avignon **30**, Bordeaux **71**, Marseille **52**, Nantes **110**, Nice **31**, Strasbourg **27**, Toulouse **66**, et bio **3002, 201, 513, 26**. Conformité : robots.txt (rnm.franceagrimer.fr/robots.txt) et mentions légales (rnm.franceagrimer.fr/rnm/infolegal.shtml).

**Ce qu'elle fait :**
- Adapte son script à toutes les villes (les jours de marché changent selon les villes)
- Scrape les prix des grossistes ; `nettoyer()` les convertit automatiquement en TTC
- Calcule l'écart entre prix de gros et prix en rayon, et compare France et import
- Construit la page « Mon panier » du dashboard
- Garde les preuves de conformité (captures datées) et obtient l'accord du prof

**Ce qu'elle livre :**
- `data/clean/rungis.csv` et `grossistes_fruits_legumes.csv`
- `analyses/4_gros_vs_rayon.ipynb` + `figures/ecart_gros_detail.png`, `figures/france_vs_import.png`
- `dashboard/page_panier.py`
- `docs/conformite.md` (captures du robots.txt et des mentions légales, réponse du prof)

### Personne 5 : dashboard, rappels et poisson en grande surface
**Sources :** RappelConso, export CSV officiel sur data.gouv.fr (jeu « RappelConso V2 – Rappels de produits »), filtré sur l'alimentation ; Pricco de l'INRAE (pricco.sk8.inrae.fr, 2021-2024), seulement si l'INRAE donne son accord. **En plus :** RNM, poisson en grande surface **2500**.

**Ce qu'elle fait :**
- Importe les rappels alimentaires et, si c'est autorisé, les prix de vente directe
- Analyse les types et motifs de rappels, et compare vente directe et supermarché
- Construit la page « Rappels » et assemble toutes les pages du dashboard
- Scrape le poisson en grande surface
- Ajoute au dashboard une page pour les nouveaux produits et un filtre par ville pour les grossistes
- Prépare les slides et la démonstration

**Ce qu'elle livre :**
- `data/clean/rappels.csv` (+ `data/clean/pricco.csv` si autorisé) et `data/clean/gms_poisson.csv`
- `analyses/5_rappels_vente_directe.ipynb` + `figures/rappels_motifs.png`
- `dashboard/page_rappels.py` et `dashboard/app.py` (qui assemble toutes les pages)
- Les slides de la présentation

---

## Calendrier de travail sur un mois

Le [planning détaillé en PDF](docs/AgroWatch_Calendriers_de_travail.pdf) présente le calendrier principal et les cinq calendriers individuels. Les échéances ci-dessous sont comptées à partir du démarrage du projet. Ce calendrier date du début du projet : pour la date de fin et les tâches ajoutées depuis, voir « Qui fait quoi ».

| Étape | Période prévue |
|---|---|
| Socle et architecture | Semaine 1 |
| Scraping des historiques | Semaines 1 et 2 |
| Nettoyage et normalisation | Mi-semaine 1 à fin de semaine 2 |
| Base de données SQLite | Début de semaine 1 à fin de semaine 2 |
| Analyses statistiques | Début de semaine 2 à fin de semaine 3 |
| Dashboard | Début de semaine 1 à début de semaine 4 |
| Automatisation | Mi-semaine 2 à première moitié de semaine 4 |
| Tests d’intégration | Début de semaine 3 à fin de semaine 4 |
| Présentation et soutenance | Semaine 4 |

| Échéance | Livrable attendu |
|---|---|
| Fin de semaine 1 | Scrapers testés, échantillons propres, schéma SQLite et première démo de la collecte RNM jusqu’à un graphique du dashboard |
| Fin de semaine 2 | Historiques normalisés, couverture vérifiée et périmètre des analyses fixé |
| Fin de semaine 3 | Analyses, graphiques et pages intégrés dans une version démontrable, avec un premier essai réussi de la mise à jour |
| Fin de semaine 4 | Automatisation stabilisée, tests rejoués, corrections et soutenance |

Une démonstration collective en fin de chaque semaine permet de repérer rapidement les incompatibilités entre les contributions.

### Échéances et livrables par personne

Tous les livrables du tableau sont attendus en fin de semaine. Les responsabilités et les noms de fichiers sont détaillés dans la section « Qui fait quoi ».

| Responsable | Semaine 1 | Semaine 2 | Semaine 3 | Semaine 4 |
|---|---|---|---|---|
| Personne 1 · Fruits et SQLite | Échantillon fruits, schéma SQLite et première version de `common/base.py` | `gms_fruits.csv` et import des fichiers propres disponibles | Notebook de saisonnalité, carte thermique et page Prix fruits intégrée | Script de création vérifié, base reproductible et résultats prêts pour la soutenance |
| Personne 2 · Légumes et automatisation | Échantillon légumes normalisé | `gms_legumes.csv` et première version de `update_weekly.py` | Notebook et graphiques d’évolution et de volatilité, page Prix légumes intégrée et première mise à jour réussie | Script hebdomadaire vérifié et procédure de relance documentée |
| Personne 3 · Bio, filtres et sources | Échantillon bio et règles de filtrage convenues avec la personne 5 | `bio_magasins.csv` et périmètre des comparaisons bio et GMS fixé | Notebook bio, deux graphiques et `dashboard/filtres.py` intégré | Filtres validés, README et `docs/sources.md` à jour |
| Personne 4 · Rungis, panier et conformité | Échantillon Rungis, test de rapprochement gros–rayon sur deux ou trois produits et preuves de conformité datées | `rungis.csv` et méthode de comparaison documentée | Notebook gros–rayon, graphiques sur les écarts et les origines, page Mon panier intégrée | Calculs du panier vérifiés et `docs/conformite.md` finalisé |
| Personne 5 · Rappels, assemblage et démo | Dashboard initial et échantillon RappelConso | `rappels.csv` et `pricco.csv` si l’INRAE autorise son usage | Notebook, page Rappels et dashboard complet démontrable | Dashboard stabilisé, slides et scénario de démo préparés avec le groupe |

---

## Règles pour travailler ensemble

- **Pour la collecte :** on utilise le script commun (`scripts/collecter.py`), sans enlever la pause de 1 seconde (elle était de 3 secondes pour les premières collectes). Si le site refuse (403 ou 429), on arrête.
- **Les noms de fichiers** de « Qui fait quoi » sont à respecter : la base et la mise à jour cherchent ces noms dans `data/clean/`. Le CSV brut porte le même nom avec `_brut`, dans `data/raw/`.
- **On récupère `main` avant de commencer**, et on ouvre une PR dès que son code est prêt.
- **Chacun ne modifie que ses propres fichiers.** Les fichiers de `common/` ne changent qu'après accord du groupe.
- **Le format des données ne change pas** sans prévenir tout le monde (voir `common/schema.md`).
- **Un libellé mal découpé ?** On corrige dans `common/nettoyage.py`, puis on relance `python -m tests.test_commun`.
- **Chaque graphique** utilise `common/style.py` et affiche la source.
- **Les données ne vont pas dans le code** (voir `.gitignore`) : on les partage dans une release GitHub (onglet *Releases* du dépôt, ex. `donnees-2026-11-29`), avec la date dans le nom du fichier.
- **Une branche par personne**, et on fusionne dans `main` ensemble, pendant les jours en classe.
- **Binômes :** personnes 1 + 2 (grande surface), personnes 3 + 4 (bio et gros). La personne 5 assemble le dashboard.

## Pièges connus du site RNM

- Les œufs de gros (1458) sont en prix pour 100 pièces et les fleurs (122) en prix pour 10 tiges : toujours regarder la colonne `unite`.
- Les marchés 155 et 3017 sont mensuels : `date_debut` est le 1er du mois.
- Si on demande une date trop ancienne ou un dimanche, le site renvoie une autre date sans prévenir. Le scraper garde toujours la date **affichée** et supprime les doublons.
- Les prix de gros (Rungis) sont **HT**, ceux du détail sont **TTC**. On compare toujours `prix_ttc_kg`.
- Les prix « à la pièce », « la botte » ou « la barquette » n'ont pas de `prix_ttc_kg` : on ne les compare pas aux prix au kg.
- L'écart entre prix de gros et prix en rayon n'est pas la marge du magasin (transport, pertes, salaires).
- Dans les magasins spécialisés bio (marchés 3026, 3027, 3028 et 3029), tous les produits sont bio, même si le libellé ne dit pas « biologique ». `scripts/collecter.py` met `bio = True` pour ces lignes.
- Les séries magasins bio commencent en mars 2022 : toutes les comparaisons bio partent de là.
- Pour comparer bio et conventionnel, il faut la même variété : sinon on compare des tomates cerises bio à des tomates rondes conventionnelles (+125 % au lieu de +76 %). Le notebook 3 et `api/equipe.py` comparent à même type de variété.
- Le site a retiré « (le kg) » des libellés du marché 3027 : si on ajoute de nouvelles données bio aux anciennes, enlever « (le kg) » des anciens libellés pour éviter les doublons.

La liste complète des sources et leurs conditions de réutilisation est dans `docs/sources.md`.
