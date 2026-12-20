# AgroWatch · rapport de la semaine 1 · personne 4

**Vérification du 2 décembre 2026.** Pilote technique réalisé sur les pages officielles. Aucune paire strictement comparable n’a été constatée parmi les sept candidates. L’accord du professeur reste à obtenir. Rien n’a été publié à l’issue de cette revue.

## 1. Collecte, standard et résultats

| Marché RNM | Date demandée | Date affichée par le RNM | Cotations propres |
|---|---|---|---:|
| Légumes France détail GMS, 2502 | 26/11/2026 | Semaine du 23/11/2026 | 70 |
| MIN de Rungis, 123 | 25/11/2026 | Marché du 25/11/2026 | 248 |

Les deux appels ont répondu HTTP 200. Le pilote conserve la date affichée, contrôle le marché, la taxe et l’unité de page, et rejette un retour hors semaine. Le parseur `common/scraper_rnm.py` et le nettoyage `common/nettoyage.py` produisent les CSV conformément à `common/schema.md`. Aucune modification dans `common/`. Le tableau d’analyse est un export séparé.

Le premier rapprochement utilise la semaine, le produit, l’origine France/import et le statut bio. Seuls les prix TTC/kg positifs et les origines connues entrent dans la jointure. La provenance précise, la variété, le conditionnement et les libellés complets restent visibles. Une différence explicite exclut la paire. Sans identité suffisamment établie, le résultat est exploratoire. Les prix non exprimés au kilo sont exclus, sans convertir une botte en kilo par approximation.

| Produit | Paires candidates | Verdict |
|---|---:|---|
| Ail | 1 | Écartée : violet sec au gros, blanc sec au rayon. |
| Carotte | 4 | Écartées : colis de 12 kg au gros, sachets ou vrac au rayon. |
| Poireau | 2 | Exploratoires : Rungis indique « cat.I » sans forme ni emballage ; le rayon indique « entier » en vrac ou en botte de 1 kg. |

Le poireau France conventionnel à Rungis passe de **1,90 € HT/kg à 2,00 € TTC/kg** selon la conversion du groupe. Les séries GMS correspondantes affichent 2,53 € TTC/kg en botte de 1 kg et 2,61 € TTC/kg en vrac. Ces prix illustrent le rapprochement ; aucun écart strict ni aucune marge commerciale n’est conclu. Six autres cotations éligibles n’avaient pas de partenaire sur l’autre marché.

## 2. Vérifications et optimisation

- Suite de tests de `common` et huit tests dédiés au pilote : OK. Contrôles sur les exports réels : ordre des colonnes, absence de doublons sur la clé commune, unités et décompte.
- Démo Streamlit testée avec le nouvel export, le filtre des sept paires et l’ancien export non qualifié.
- Un seul parsing HTML par page au lieu de deux. Sur les deux réponses archivées, le parsing seul est passé de **185,6 ms à 85,5 ms** en médiane (cinq séries de six), pour des résultats identiques. Le réseau, les pauses et l’écriture des fichiers ne sont pas inclus dans cette mesure.

Depuis la racine du dépôt, dans l’environnement Python du projet :

~~~text
python -m tests.test_commun
python -m tests.test_pilote_rungis
python -m analyses.4_echantillon_rungis --semaine 2026-11-23
python -m streamlit run tests/demo_rungis.py
~~~

Les exports bruts et propres sont dans `data/raw/` et `data/clean/` avec le suffixe `2026-12-02_s2026-11-23`. Les réponses HTML des deux marchés sont dans `data/cache_html/pilote_2026-12-02_2026-11-23/`. Ces dossiers sont ignorés par Git.

## 3. Conformité et suites

- [robots.txt](https://rnm.franceagrimer.fr/robots.txt) : HTTP 200 le 2 décembre 2026, 20:34 UTC. La règle observée concernait `/catalogue?*`, pas `/prix`.
- [Mentions légales FranceAgriMer – RNM](https://rnm.franceagrimer.fr/rnm/infolegal.shtml) : HTTP 200 à la même date. Les conditions publiées autorisent la réutilisation avec mention précise de la source et respect de l’intégrité des informations.
- Copies locales datées et manifeste (URL, statut HTTP, heure UTC, empreinte SHA-256) : `data/cache_html/conformite_2026-12-02/`. Les captures HTML de `tests/` servent aux tests hors ligne, pas aux résultats du pilote.
- Le pilote utilise le User-Agent du groupe, espace les requêtes de trois secondes et interrompt l’exécution sur une erreur HTTP. La collecte historique et sa fréquence restent hors périmètre de la semaine 1.

### Brouillon à transmettre au professeur, non envoyé

> Bonjour,
>
> J’ai terminé le pilote AgroWatch sur l’ail, la carotte et le poireau, à partir de deux pages officielles du RNM. Nous avons vérifié les dates, les unités et la conversion HT vers TTC. Sur sept paires candidates, cinq présentent une différence explicite et deux, pour le poireau, restent exploratoires.
>
> Pouvez-vous valider l’usage du RNM pour la suite du projet, et nous dire si ces rapprochements exploratoires peuvent figurer dans le tableau de bord lorsqu’ils sont signalés clairement ? Nous avons archivé les règles d’accès et les mentions légales. Pour la suite, nous prévoyons des requêtes espacées, un cache local et une attribution à FranceAgriMer – RNM.
>
> Merci,
> Nathan

## Point du 8 décembre 2026

Le pilote S1 et son rapport ont été publiés sur personne-4 (1977645), sans
données brutes ni archives. Le résultat S2 est décrit dans
[methode_rungis_s2.md](methode_rungis_s2.md). L’accord pédagogique n’est pas confirmé
dans cette copie du projet. Les preuves datées déjà archivées restent locales.
Aucune collecte exhaustive n’est déclarée réalisée. Un écart entre cotations
gros et détail ne représente pas la marge d’un magasin.

## Validation de la branche personne-4 — 9 décembre 2026

Intégration de `main` (`1536041`). Vérifications effectuées sous Python 3.11.9, pandas 3.1.2, Streamlit 1.68.0 et Matplotlib 3.11.2.

| Contrôle | Résultat |
| --- | --- |
| `python -m tests.test_commun` | Toutes les assertions passent. |
| `python -m tests.test_collecte_rungis` | 4 tests sur 4. |
| `python -m tests.test_pilote_rungis` | 8 tests sur 8. |
| Page « Mon panier » avec Streamlit AppTest | Chargement du pilote, sélection d'un produit, total après modification de la quantité, gestion d'un marché sans données et priorité de `rungis.csv` sur le pilote (fichier de test). Le thème commun est appliqué. |
| `analyses/4_gros_vs_rayon.ipynb` sur les CSV pilotes | Toutes les cellules de code ont été exécutées dans l'ordre et les deux PNG régénérés : 0 paire gros-rayon strictement comparable sur 7 candidates et 182 comparaisons France-import jour-référence. |
| `python -m scripts.verifier rungis` | TOUT EST BON : 108 266 cotations pour 623 dates retenues du 2 janvier 2015 au 8 décembre 2026, aucune date écartée. |

Après transfert de l'archive Rungis et vérification de son empreinte, le contrôle du groupe est repassé sur les deux CSV. AppTest a ensuite confirmé, sur les 108 266 cotations réelles, que le mode pilote disparaît et que la modification de la quantité recalcule le total.

Le test court a couvert les 15 marchés (45 relevés, 4 914 cotations, sans doublon). Pour quatre marchés hebdomadaires, le RNM affiche le lundi de la semaine. L'échantillonnage hebdomadaire ne couvre pas les variations quotidiennes.

À cette étape, l'historique des 14 autres marchés était encore en cours de collecte. Le contrôle final figure ci-dessous. La comparaison gros-rayon sur l'historique complet nécessite les exports GMS fruits et légumes. Aucun historique partiel ni CSV n'est ajouté à ce commit ; les exports validés sont destinés à la Release du groupe.

## Historique RNM : couverture et contrôles (9 décembre 2026)

Extraction des 8 et 9 décembre 2026 par le collecteur commun : un relevé par semaine ISO, dans les dates publiées, au plus près du mercredi. La date de cotation est celle affichée par le RNM. Pour les relevés hebdomadaires, elle peut être le lundi ; le 29 décembre 2014 ouvre la semaine ISO 2015-W01. Ces données ne constituent pas une série quotidienne.

Source : [Réseau des nouvelles des marchés (RNM), FranceAgriMer](https://rnm.franceagrimer.fr/), mercuriales de gros fruits et légumes. [Mentions légales du RNM](https://rnm.franceagrimer.fr/rnm/infolegal.shtml) ; [Licence Ouverte 2.0](https://github.com/etalab/licence-ouverte/blob/master/LO.md). Les bornes ci-dessous sont des dates de cotation, pas des dates de mise à jour des sources.

| Code | Marché ou série | Cotations | Dates distinctes | Première date | Dernière date |
| --- | --- | ---: | ---: | --- | --- |
| 123 | Rungis | 108 266 | 623 | 2015-01-02 | 2026-12-08 |
| 108 | Lille-Euralimentaire | 56 447 | 566 | 2015-01-06 | 2026-12-02 |
| 110 | Nantes | 109 812 | 623 | 2015-01-02 | 2026-12-09 |
| 201 | Rungis bio | 61 336 | 618 | 2014-12-29 | 2026-11-30 |
| 26 | Strasbourg bio | 8 916 | 316 | 2020-10-14 | 2026-12-07 |
| 27 | Strasbourg | 92 448 | 614 | 2015-01-07 | 2026-12-09 |
| 30 | Avignon-Cavaillon | 63 308 | 600 | 2015-01-06 | 2026-12-03 |
| 3002 | France bio, grossistes | 67 850 | 615 | 2014-12-29 | 2026-11-30 |
| 31 | Nice | 35 242 | 320 | 2020-01-13 | 2026-12-07 |
| 513 | Nantes bio | 52 039 | 619 | 2014-12-29 | 2026-11-30 |
| 52 | Marseille | 59 919 | 604 | 2015-01-06 | 2026-12-08 |
| 66 | Toulouse | 45 686 | 614 | 2015-01-07 | 2026-12-09 |
| 71 | Bordeaux-Brienne | 68 966 | 592 | 2015-01-06 | 2026-12-08 |
| 95 | Lyon-Corbas, légumes | 56 180 | 623 | 2015-01-02 | 2026-12-09 |
| 97 | Lyon-Corbas, fruits | 49 968 | 623 | 2015-01-02 | 2026-12-09 |

Le vérificateur de groupe répond « TOUT EST BON » pour `rungis` et `grossistes_fruits_legumes`. Les lots réunissent **936 383 cotations**. Pour les 14 autres séries, les CSV brut et propre comptent chacun 828 117 lignes, avec les mêmes volumes et bornes par série. Le dernier passage n'a écarté aucune date pour une erreur réseau.

Six mercuriales RNM archivées correspondent au jour ou à la semaine demandée mais ne contiennent aucune ligne de cotation : Avignon-Cavaillon (24 mars, 14 et 21 avril 2020, 17 août 2023) ; Nice (semaines du 24 janvier 2022 et du 14 août 2023). Aucune valeur n'a été ajoutée pour combler ces absences.

Les quatre CSV destinés à la [release de données du groupe](https://github.com/mhammouche-lab/agrowatch/releases/tag/donnees-2026-11-29) ne sont pas versionnés dans la branche. Les comparaisons historiques gros-rayon restent conditionnées aux exports GMS fruits et légumes.
