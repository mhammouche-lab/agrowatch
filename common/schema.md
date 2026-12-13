# Format commun des données

Tout le monde produit des fichiers avec exactement ces colonnes, dans cet ordre.
On ne change rien sans prévenir le groupe.

## 1. CSV brut (sortie du scraper)

Fichier : `data/raw/<nom>.csv`, produit par `recuperer_historique()`.

| Colonne | Exemple | D'où ça vient |
|---|---|---|
| date_debut | 2026-11-16 | Date **affichée** dans la page (début de semaine ou jour du marché) |
| code_marche | 2502 | Code envoyé dans le formulaire |
| marche | Légumes France DETAIL GMS | Titre de la page |
| stade | Détail GMS | Selon le code du marché |
| taxe | TTC | En-tête du tableau (TTC ou HT) |
| unite_page | kg | En-tête du tableau : kg, « 100 pièces » (œufs Rungis), « 10 tiges » (fleurs)… |
| libelle_brut | CAROTTE France lavée vrac | Première cellule de la ligne |
| prix_moyen | 1.80 | Cellule « Prix moyen » |
| variation | -0.07 | Cellule « varia. » (texte, peut valoir « = ») |
| prix_min | 1.49 | Cellule « mini » (vide si absent) |
| prix_max | 2.29 | Cellule « maxi » (vide si absent) |
| date_demandee | 19-11-26 | Date envoyée au site (pour vérifier) |
| date_recuperation | 2026-11-25 | Jour où on a scrapé |

## 2. Table propre (sortie du nettoyage)

Fichier : `data/clean/<nom>.csv`, produit par `nettoyer()`. Exemple complet : `data/fake.csv`.

| Colonne | Exemple | Règle |
|---|---|---|
| date_debut | 2026-11-16 | Date au format AAAA-MM-JJ |
| code_marche | 2502 | |
| marche | Légumes France DETAIL GMS | |
| stade | Détail GMS | Une de : Détail GMS, Détail magasins bio, Grossistes |
| produit | carotte | En minuscules, au singulier, avec accents (« clémentine », « pomme de terre ») |
| variete | longue verte | Ce qui est entre le produit et la provenance, sinon vide |
| provenance | hors Fr. | Pays écrit dans le libellé |
| origine | France | Une de : France, Import, inconnue (la Corse compte comme France) |
| bio | True | True si « biologique » est dans le libellé |
| conditionnement | vrac | vrac, sachet, filet, colis, sac, barquette, botte, cdt ou vide |
| unite | kg | L'unité de l'en-tête du tableau (kg le plus souvent), sinon ce qui est écrit dans la parenthèse finale : pièce, botte, filet, barquette, bouquet, « lot de 4 » (pour « le cdt 4 »), « 5 fruits »… |
| taxe | TTC | TTC ou HT |
| prix_moyen | 1.80 | Prix tel qu'affiché |
| prix_min / prix_max | 1.49 / 2.29 | Vide si absent, **jamais 0** |
| prix_ttc_kg | 1.80 | Prix TTC au kg (HT × 1,055 ; HT × 1,10 pour les fleurs). **Vide si l'unité n'est pas le kg** |
| libelle_brut | CAROTTE France lavée vrac | On le garde toujours pour vérifier |
| source | FranceAgriMer - RNM | |
| date_recuperation | 2026-11-25 | |

**Pour comparer des prix, on utilise toujours `prix_ttc_kg`.**

Pages mensuelles (Rungis beurre-fromage 155, restauration collective 3017) : `date_debut` est le 1er du mois.
Les lignes d'indice (« PORC I.M.R.2003 (indice) ») ne sont pas des prix : `nettoyer()` les retire.

## 3. Table des rappels

Fichier : `data/clean/rappels.csv`.

| Colonne | Exemple |
|---|---|
| date_publication | 2026-10-03 |
| categorie | Alimentation |
| sous_categorie | Fruits et légumes |
| produit | Salade en sachet |
| marque | (marque du produit) |
| motif | Présence de Listeria |
| risque | Listeria monocytogenes |
| gtin | 3000000000000 |
| lien_fiche | https://rappel.conso.gouv.fr/... |
| source | RappelConso V2 |
| date_recuperation | 2026-11-25 |

La personne 5 adapte les noms exacts aux colonnes du fichier officiel, puis met à jour ce tableau.

## 4. Les 10 produits suivis

tomate, pomme de terre, oignon, carotte, courgette, poireau, pomme, poire, clémentine, fraise
(jusqu'à 15 si les séries sont complètes).

## 5. Base SQLite commune (`data/agrowatch.db`)

Créée par `common/base.py` à partir des fichiers de `data/clean/` (on ne la modifie jamais à la main, on la recrée) :

```
python common/base.py
```

| Table | Contenu | Clé (une ligne unique) |
|---|---|---|
| `prix` | Toutes les lignes des tables propres (partie 2) : `gms_fruits.csv`, `gms_legumes.csv`, `bio_magasins.csv`, `rungis.csv`… (liste complète : `FICHIERS_PRIX` dans `common/base.py`) | `date_debut` + `code_marche` + `libelle_brut` |
| `rappels` | `rappels.csv` (partie 3) | `lien_fiche` |
| `chargements` | Quel fichier a été chargé, combien de lignes, quand | |

- Mêmes colonnes que les CSV. `bio` est stocké en 0/1, les dates en texte `AAAA-MM-JJ`, une case vide reste vide (NULL).
- Relancer le script ne crée pas de doublons : une ligne déjà présente est remplacée.
- Un fichier absent est ignoré : chacun ajoute le sien dans `data/clean/` quand il est prêt, puis relance le script.
- Pour lire les données : `from common.base import lire_prix` puis `lire_prix(produits=["pomme"], stade="Détail GMS", debut="2022-01-01", au_kg=True)`.
