# Sources des données

Les 40 marchés collectés et le fichier de chacun sont listés dans `scripts/collecter.py` (dictionnaire `FICHIERS`) et dans `docs/personnes/README.md`. Ce tableau détaille les sources de l'analyse bio et du premier périmètre.

Tenu à jour par la personne 3. Chaque fois qu'une source est ajoutée, scrapée à nouveau ou abandonnée, on met à jour ce tableau.

## Sources utilisées

| Source | Ce qu'on récupère | URL | Unité | Période | Fréquence | Qui | Fichier propre | Dernière récupération |
|---|---|---|---|---|---|---|---|---|
| FranceAgriMer, RNM, marché 2503 | Fruits, détail grande surface (GMS) | rnm.franceagrimer.fr/prix?M2503:MARCHE | € TTC / kg | 2015 à aujourd'hui | Hebdomadaire | Personne 1 | `data/clean/gms_fruits.csv` | 26/11/2026 (release `donnees-2026-11-29`) |
| FranceAgriMer, RNM, marché 2502 | Légumes, détail grande surface (GMS) | rnm.franceagrimer.fr/prix?M2502:MARCHE | € TTC / kg | 2015 à aujourd'hui | Hebdomadaire | Personne 2 | `data/clean/gms_legumes.csv` | à compléter |
| FranceAgriMer, RNM, marché 3026 | Fruits, magasins spécialisés bio | rnm.franceagrimer.fr/prix?M3026:MARCHE | € TTC / kg | mars 2022 à aujourd'hui | Hebdomadaire | Personne 3 | `data/clean/bio_magasins.csv` | à compléter |
| FranceAgriMer, RNM, marché 3027 | Légumes, magasins spécialisés bio | rnm.franceagrimer.fr/prix?M3027:MARCHE | € TTC / kg | mars 2022 à aujourd'hui | Hebdomadaire | Personne 3 | `data/clean/bio_magasins.csv` | à compléter |
| FranceAgriMer, RNM, marché 3028 | Lait et œufs, magasins spécialisés bio | rnm.franceagrimer.fr/prix?M3028:MARCHE | € TTC (litre, boîte…) | depuis la première date publiée | Hebdomadaire | Personne 3 | `data/clean/bio_magasins.csv` | à compléter |
| FranceAgriMer, RNM, marché 3029 | Viande, magasins spécialisés bio | rnm.franceagrimer.fr/prix?M3029:MARCHE | € TTC / kg | depuis la première date publiée | Hebdomadaire | Personne 3 | `data/clean/bio_magasins.csv` | à compléter |
| FranceAgriMer, RNM, marché 2504 | Lait et œufs, détail grande surface (GMS) | rnm.franceagrimer.fr/prix?M2504:MARCHE | € TTC (litre, boîte…) | 2015 à aujourd'hui | Hebdomadaire | Personne 3 | `data/clean/gms_lait_oeufs.csv` | à compléter |
| FranceAgriMer, RNM, marché 123 | MIN de Rungis, prix de gros | rnm.franceagrimer.fr/prix?M0123:MARCHE | € HT / kg (converti en TTC) | 2015 à aujourd'hui | Quotidien (1 jour / semaine retenu) | Personne 4 | `data/clean/rungis.csv` | à compléter |
| RappelConso V2 (data.gouv.fr) | Rappels de produits alimentaires | data.gouv.fr, jeu « RappelConso V2 – Rappels de produits » | | à compléter | Export CSV | Personne 5 | `data/clean/rappels.csv` | à compléter |
| Pricco, INRAE (si accord) | Prix de vente directe | pricco.sk8.inrae.fr | à compléter | 2021 à 2024 | à compléter | Personne 5 | `data/clean/pricco.csv` | en attente de l'accord |

## Conditions de réutilisation

- **RNM (FranceAgriMer)** : réutilisation autorisée avec mention de la source (mentions légales : rnm.franceagrimer.fr/rnm/infolegal.shtml). Le robots.txt n'interdit que `/catalogue?` ; les pages `/prix` sont autorisées. Vérifié le 25/11/2026, preuves dans `docs/conformite.md` (personne 4).
- Mention à afficher sur chaque graphique : « Source : FranceAgriMer - RNM, données récupérées le JJ/MM/AAAA » (fait automatiquement par `common/style.py`).
- **RappelConso** : données publiques sur data.gouv.fr, licence à préciser par la personne 5.
- **Pricco** : utilisé seulement si l'INRAE donne son accord écrit.

## Règles de collecte

- Une pause de 3 secondes entre deux requêtes, un User-Agent qui donne une adresse de contact (variable d'environnement `AGROWATCH_CONTACT`, voir README), arrêt immédiat en cas de refus (403 ou 429). Voir `common/scraper_rnm.py`.
- Les pages téléchargées sont gardées dans `data/cache_html/` pour ne jamais télécharger deux fois la même page.
- Les données ne vont pas dans le code : elles sont partagées dans les releases GitHub du dépôt (ex. `donnees-2026-11-29`), avec la date dans le nom du fichier.

## Remarques sur les données bio

- Dans les marchés 3026, 3027, 3028 et 3029, tous les produits sont bio, même si le libellé ne contient pas le mot « biologique ». `scripts/collecter.py` force donc `bio = True` pour ces marchés.
- Les lignes bio des grandes surfaces sont repérées par le mot « biologique » dans le libellé (`common/nettoyage.py`).
- Les comparaisons bio se font à partir de mars 2022, date de début des séries magasins bio.
- Certains libellés des magasins bio disent seulement « Import » : reconnu comme provenance importée depuis le 29/11/2026 (`common/nettoyage.py`).
- En grande surface, environ 4 lignes de fruits bio sur 10 sont vendues en lot (« le cdt 4 », « les 5 fruits ») : elles n'ont pas de prix au kg et ne servent pas aux comparaisons.
