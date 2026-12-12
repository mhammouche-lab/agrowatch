# Consignes : à lire par tout le monde

Chacun a sa fiche, avec ses étapes dans l'ordre :

[Personne 1](personne-1.md) · [Personne 2](personne-2.md) · [Personne 3](personne-3.md) · [Personne 4](personne-4.md) · [Personne 5](personne-5.md)

## Avant de commencer

Dans le dossier du projet, sur sa branche :

```
git fetch
git merge origin/main
pip install -r requirements.txt
python -m tests.test_commun
```

Il doit s'afficher « Tous les tests passent. »

## Collecter et vérifier

Un script fait la collecte avec la même méthode pour tout le monde. Il suffit de donner le nom du fichier :

```
python -m scripts.collecter gms_poisson --test
python -m scripts.collecter gms_poisson
python -m scripts.verifier gms_poisson
```

1. Avec `--test` : 3 dates seulement, pour vérifier que ça marche.
2. Sans `--test` : tout l'historique. Si ça coupe, on relance, les pages déjà téléchargées sont gardées.
3. `verifier` doit afficher « **TOUT EST BON** ». Sinon, il dit quoi corriger.

Ceux qui ont déjà leur script de collecte peuvent le garder, mais `verifier` doit passer.

## Les noms de fichiers

| Nom | Marchés | Qui |
|---|---|---|
| `gms_fruits` | 2503 | Personne 1 |
| `gms_viande` | 2501 | Personne 1 |
| `grossistes_oeufs_laitiers_fleurs` | 1458, 122, 155, 3017 | Personne 1 |
| `gms_legumes` | 2502 | Personne 2 |
| `rungis_viande` | 153, 156, 157, 158, 159, 162, 168 | Personne 2 |
| `rungis_poisson` | 121, 502, 503, 504, 505 | Personne 2 |
| `bio_magasins` | 3026, 3027, 3028, 3029 | Personne 3 |
| `gms_lait_oeufs` | 2504 | Personne 3 |
| `rungis` | 123 | Personne 4 |
| `grossistes_fruits_legumes` | 95, 97, 108, 30, 71, 52, 110, 31, 27, 66, 3002, 201, 513, 26 | Personne 4 |
| `gms_poisson` | 2500 | Personne 5 |

Chaque nom donne deux fichiers : `data/raw/<nom>_brut.csv` et `data/clean/<nom>.csv`.

## Partager ses données

Jamais dans un commit. On met **les deux CSV** (brut et propre) dans la [Release](https://github.com/mhammouche-lab/agrowatch/releases/tag/donnees-2026-11-29) : crayon « Edit », glisser les fichiers, « Update release ». Ne pas supprimer les fichiers des autres.

## Qui modifie quels fichiers

Deux personnes qui changent la même ligne, c'est un conflit. Donc chacun reste dans ses fichiers, et on prévient le groupe avant de toucher à ceux d'un autre.

| Qui | Ses fichiers |
|---|---|
| Personne 1 | `common/base.py`, `scripts/` (sauf ceux des autres), `analyses/1_*`, `dashboard/page_prix_fruits.py` |
| Personne 2 | `common/scraper_rnm.py`, `common/nettoyage.py`, `update_weekly.py`, `scripts/collecte_gms_legumes.py`, `scripts/collecte_grossistes_rungis.py`, `analyses/2_*`, `analyses/calculs_legumes.py`, `dashboard/page_prix_legumes.py` |
| Personne 3 | `scraping/`, `analyses/3_*`, `dashboard/filtres.py`, `docs/sources.md` |
| Personne 4 | `analyses/4_*`, `dashboard/page_panier.py`, `docs/conformite.md`, `docs/methode_rungis_s2.md` |
| Personne 5 | `dashboard/app.py`, `dashboard/theme.py`, `dashboard/motifs.py`, les pages Réponses, Rappels et nouveaux produits, `api/`, `scripts/api_rappels.py`, `analyses/5_*` |

## Avant d'ouvrir sa PR

- [ ] J'ai récupéré `main` (`git fetch` puis `git merge origin/main`)
- [ ] `python -m tests.test_commun` passe, et mes propres tests aussi
- [ ] Mon notebook est relancé en entier (« Restart and run all »), sans erreur et avec les résultats visibles
- [ ] Mes conclusions sont écrites avec de vrais chiffres
- [ ] Mes graphiques ont un titre, des unités et la source
- [ ] Pas de CSV, de base de données ni d'adresse mail dans le commit (`git status` pour vérifier)

Puis on ouvre la PR vers `main`.

## Ordre des PR

Dès que son travail est prêt, sans attendre les autres. **La personne 5 termine en dernier**, parce que le dashboard assemble toutes les pages.

## Ce que le prof demande

| Demande | Qui |
|---|---|
| PDF : présentation du site | Personne 3 |
| PDF : tableau des données (nom en anglais, format, exemple) | Personne 1 |
| PDF : processus de scraping, en quelques lignes | Personne 2 |
| PDF : limites rencontrées | Personne 3 |
| PDF : utilisation des données (statistiques, observations, conclusions) | Personne 5 |
| PDF : mise en page soignée | Personne 3 |
| JSON avec toutes les données | Personne 1 |
| Un site pour filtrer les données (notre dashboard) | Personne 5 |
| Tout le code sur GitHub | Tout le monde |

À envoyer sur Inside, jusqu'à Noël environ (date à confirmer).
