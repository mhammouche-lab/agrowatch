# Sources des données

Les 40 marchés collectés sont listés dans le README (« Le projet en bref ») et, avec le fichier de chacun, dans `scripts/collecter.py` (dictionnaire `FICHIERS`). Ce tableau détaille les sources de l'analyse bio et du premier périmètre. Les fichiers sont dans la release `donnees-2026-11-29`.

Tenu à jour par la personne 3. Chaque fois qu'une source est ajoutée, scrapée à nouveau ou abandonnée, on met à jour ce tableau.

## Sources utilisées

| Source | Ce qu'on récupère | URL | Unité | Période | Fréquence | Qui | Fichier propre | Dernière récupération |
|---|---|---|---|---|---|---|---|---|
| FranceAgriMer, RNM, marché 2503 | Fruits, détail grande surface (GMS) | rnm.franceagrimer.fr/prix?M2503:MARCHE | € TTC / kg | 2015 à aujourd'hui | Hebdomadaire | Personne 1 | `data/clean/gms_fruits.csv` | 04/12/2026 |
| FranceAgriMer, RNM, marché 2502 | Légumes, détail grande surface (GMS) | rnm.franceagrimer.fr/prix?M2502:MARCHE | € TTC / kg | 2015 à aujourd'hui | Hebdomadaire | Personne 2 | `data/clean/gms_legumes.csv` | 08/12/2026 |
| FranceAgriMer, RNM, marché 3026 | Fruits, magasins spécialisés bio | rnm.franceagrimer.fr/prix?M3026:MARCHE | € TTC / kg | mars 2022 à nov. 2026 (240 semaines) | Hebdomadaire | Personne 3 | `data/clean/bio_magasins.csv` | 13/12/2026 |
| FranceAgriMer, RNM, marché 3027 | Légumes, magasins spécialisés bio | rnm.franceagrimer.fr/prix?M3027:MARCHE | € TTC / kg | mars 2022 à nov. 2026 (240 semaines) | Hebdomadaire | Personne 3 | `data/clean/bio_magasins.csv` | 13/12/2026 |
| FranceAgriMer, RNM, marché 3028 | Lait et œufs, magasins spécialisés bio | rnm.franceagrimer.fr/prix?M3028:MARCHE | € TTC (litre, boîte…) | mars 2022 à nov. 2026 (240 semaines) | Hebdomadaire | Personne 3 | `data/clean/bio_magasins.csv` | 13/12/2026 |
| FranceAgriMer, RNM, marché 3029 | Viande, magasins spécialisés bio | rnm.franceagrimer.fr/prix?M3029:MARCHE | € TTC / kg | mars 2022 à nov. 2026 (240 semaines) | Hebdomadaire | Personne 3 | `data/clean/bio_magasins.csv` | 13/12/2026 |
| FranceAgriMer, RNM, marché 2504 | Lait et œufs, détail grande surface (GMS) | rnm.franceagrimer.fr/prix?M2504:MARCHE | € TTC (litre, boîte…) | 2015 à aujourd'hui | Hebdomadaire | Personne 3 | `data/clean/gms_lait_oeufs.csv` | 13/12/2026 |
| FranceAgriMer, RNM, marché 123 | MIN de Rungis, prix de gros | rnm.franceagrimer.fr/prix?M0123:MARCHE | € HT / kg (converti en TTC) | janv. 2015 à déc. 2026 (623 semaines) | Quotidien (1 jour / semaine retenu) | Personne 4 | `data/clean/rungis.csv` | 08/12/2026 |
| RappelConso V2 (data.economie.gouv.fr) | Rappels de produits alimentaires (526 fiches) | API data.economie.gouv.fr, jeu « rappelconso-v2-gtin-espaces » | | avril 2021 à nov. 2026 | API (`scripts/api_rappels.py`) | Personne 5 | `data/clean/rappels.csv` | 01/12/2026 |
| Pricco, INRAE | Prix de vente directe | pricco.sk8.inrae.fr | | 2021 à 2024 | | Personne 5 | | **abandonné** : pas d'accord de l'INRAE |

## Conditions de réutilisation

- **RNM (FranceAgriMer)** : réutilisation autorisée avec mention de la source (mentions légales : rnm.franceagrimer.fr/rnm/infolegal.shtml). Le robots.txt n'interdit que `/catalogue?` ; les pages `/prix` sont autorisées. Vérifié le 25/11/2026, preuves dans `docs/conformite.md` (personne 4).
- Mention à afficher sur chaque graphique : « Source : FranceAgriMer - RNM, données récupérées le JJ/MM/AAAA » (fait automatiquement par `common/style.py`).
- **RappelConso** : données publiques, Licence Ouverte 2.0 (data.economie.gouv.fr).
- **Pricco** : pas utilisé, faute d'accord écrit de l'INRAE.

## Règles de collecte

- Une pause entre deux requêtes : 1 seconde dans `scripts/collecter.py` (3 secondes pour les premières collectes), 3 secondes pour la mise à jour hebdomadaire.
- Un User-Agent qui dit qui nous sommes, et un arrêt immédiat en cas de refus (403 ou 429).
- Une collecte interrompue reprend là où elle s'était arrêtée, sans redemander les pages déjà lues.
- Les données ne vont pas dans le code : elles sont partagées dans les releases GitHub du dépôt (ex. `donnees-2026-11-29`), avec la date dans le nom du fichier.

## Remarques sur les données bio

- Dans les marchés 3026, 3027, 3028 et 3029, tous les produits sont bio, même si le libellé ne contient pas le mot « biologique ». `scripts/collecter.py` force donc `bio = True` pour ces marchés.
- Les lignes bio des grandes surfaces sont repérées par le mot « biologique » dans le libellé (`common/nettoyage.py`).
- Les comparaisons bio se font à partir de mars 2022, date de début des séries magasins bio.
- Certains libellés des magasins bio disent seulement « Import » : reconnu comme provenance importée depuis le 29/11/2026 (`common/nettoyage.py`).
- Les 4 marchés magasins bio ont chacun 240 semaines sur la période : les semaines manquantes sont celles que le site n'a pas publiées (Noël).
- Le site a retiré « (le kg) » des libellés du marché 3027 (décembre 2026) : en ajoutant de nouvelles données aux anciennes, enlever « (le kg) » des anciens libellés pour éviter les doublons.
- En grande surface, environ 4 lignes de fruits bio sur 10 sont vendues en lot (« le cdt 4 », « les 5 fruits ») : elles n'ont pas de prix au kg et ne servent pas aux comparaisons. Au total, un tiers des prix bio en grande surface n'ont pas d'équivalent conventionnel.
- Les comparaisons se font à même type de variété (tomate cerise avec tomate cerise), voir `analyses/3_bio.ipynb`.
