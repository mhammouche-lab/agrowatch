# Nouvelles consignes et répartition (8 décembre 2026)

Décidées après le point avec le prof. En cas de différence avec le README, c'est cette page qui compte.

## Ce qui change

- **Plus de produits :** on ajoute la viande, le poisson, les produits laitiers et œufs, et les fleurs, seulement en **détail** et **grossistes**.
- **Plus de villes :** pour les grossistes de fruits et légumes, on prend toutes les villes françaises, pas seulement Rungis.
- **Une date par semaine** pour les grossistes, au lieu d'une par jour.
- **Au total :** 40 marchés au lieu de 5.

## Le rendu final (PDF + lien GitHub, sur Inside)

Délai : jusqu'à Noël environ, peut-être un peu avant (date à confirmer). Le PDF contient :

1. La présentation du site
2. Le tableau des données : nom en anglais, format, exemple (voir [tableau_donnees.md](tableau_donnees.md))
3. Le processus de scraping, en quelques lignes
4. Les limites rencontrées
5. L'utilisation des données : statistiques, observations, conclusions, et le dashboard

Le PDF doit être **soigné**, comme pour le montrer à une entreprise. On l'écrit nous-mêmes : un document fait vite avec l'IA aura moins que la moyenne.

Les données sont aussi rendues en **JSON** : nom, prix, variation, min, max, bio ou pas, stade, etc.

## Règles pour la collecte

- Une date par semaine (une par mois pour 155 et 3017), depuis 2015 ou depuis la première date disponible.
- Utiliser le scraper commun (`common/scraper_rnm.py`), sans enlever la pause de 3 secondes. Si le site refuse (403 ou 429), on arrête.
- **Pas de CSV dans le code (pas de commit).** On les partage dans les [Releases](https://github.com/mhammouche-lab/agrowatch/releases/tag/donnees-2026-11-29).
- Récupérer `main` avant de commencer, et ouvrir une PR dès que son code est prêt.

## Qui fait quoi

### Personne 1 (fruits)
1. Faire le tableau des données
2. Collecter 5 marchés : viande en grande surface (2501), grossistes œufs (1458), fleurs (122) et produits laitiers (155 et 3017)
3. Réunir les données de tout le monde dans un seul JSON
4. PDF : le tableau des données

### Personne 2 (légumes)
1. Collecter 12 marchés de grossistes : viande (153, 156, 157, 158, 159, 162, 168) et poisson (121, 502, 503, 504, 505)
2. Corriger le code commun : nettoyage, unités, TVA des fleurs, dates mensuelles, STADES (**fait**)
3. Ajouter les nouveaux marchés à la mise à jour de chaque semaine
4. PDF : le processus de scraping

### Personne 3 (bio)
1. Collecter 5 marchés : fruits bio (3026), légumes bio (3027), lait et œufs bio (3028), viande bio (3029), lait et œufs en grande surface (2504)
2. Finir le notebook bio
3. PDF : la présentation du site, les limites et la mise en page

### Personne 4 (grossistes)
1. Adapter le script Rungis pour toutes les villes
2. Collecter 15 marchés de fruits et légumes :
   - Rungis 123, Lyon 95 et 97, Lille 108, Avignon 30, Bordeaux 71, Marseille 52, Nantes 110, Nice 31, Strasbourg 27, Toulouse 66
   - bio : France 3002, Rungis 201, Nantes 513, Strasbourg 26
3. Finir la page Mon panier

### Personne 5 (dashboard)
1. Collecter 1 marché : poisson en grande surface (2500)
2. Réunir toutes les pages dans le dashboard
3. Ajouter une page pour les nouveaux produits et un filtre par ville pour les grossistes
4. Finir l'analyse des rappels
5. PDF : l'utilisation des données

## Noms des fichiers

À respecter, car la base et la mise à jour les cherchent sous ces noms dans `data/clean/`. Pour le CSV brut dans `data/raw/`, ajouter `_brut` à la fin du nom.

| Fichier | Personne |
|---|---|
| `gms_fruits.csv`, `gms_viande.csv`, `grossistes_oeufs_laitiers_fleurs.csv` | 1 |
| `gms_legumes.csv`, `rungis_viande.csv`, `rungis_poisson.csv` | 2 |
| `bio_magasins.csv`, `gms_lait_oeufs.csv` | 3 |
| `rungis.csv`, `grossistes_fruits_legumes.csv` | 4 |
| `gms_poisson.csv`, `rappels.csv` | 5 |

## Dans quel ordre

1. Chacun fait sa collecte.
2. Les personnes 2 à 5 mettent leur CSV brut dans les Releases pour la personne 1.
3. La personne 1 fait le JSON, et la personne 5 finit le dashboard.
4. Chacun envoie ses problèmes rencontrés à la personne 3, et 2 ou 3 conclusions avec un graphique à la personne 5.
5. Chacun écrit sa partie du PDF, puis on relit tous ensemble avant de l'envoyer.
