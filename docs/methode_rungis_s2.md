# Rungis · méthode et couverture · semaine 2

**État au 2 décembre 2026 :** pilote en ligne terminé. Le mercredi est documenté comme jour candidat ; la règle de repli et le lancement de l’historique restent à valider.

## Méthode

- Marché **123**, MIN de Rungis. Les réponses officielles sont lues avec `common/scraper_rnm.py`, dont le parseur emploie Beautiful Soup ; le nettoyage et la conversion HT → TTC passent par `common/nettoyage.py`. Aucun changement dans `common/`.
- L’étude demande tous les jours ouvrés de trois semaines, du 9 au 27 novembre 2026. Pour chaque réponse, contrôler le marché, la date affichée, l’unité et la taxe avant d’admettre les lignes. Une page de remplacement est inscrite dans le registre mais n’alimente pas l’historique sous la mauvaise date.
- Le mercredi est le jour candidat. Pour chaque semaine et libellé identique, comparer son prix à la médiane des **autres** jours observés. Exiger au moins quatre jours de marché confirmés et au moins trois autres cotations de la série. Garder les semaines sans prix du mercredi dans le dénominateur de couverture. Les semaines incomplètes ou fériées ne sont pas assimilées à des semaines représentatives.
- Périmètre provisoire : dix produits de `common/schema.md`, prix TTC/kg positifs et origine connue. Le futur rapprochement GMS se fait par semaine, produit, origine et bio, puis sur la provenance précise, la variété, le calibre et le conditionnement. Les paires non validées restent exploratoires ; aucun calcul de marge.

## Reproduire le contrôle local

~~~powershell
python -m tests.test_commun
python -m tests.test_pilote_rungis
python -m tests.test_collecte_rungis
python -m analyses.4_collecte_rungis
~~~

Au premier essai hors ligne, sur les **15 dates** ciblées, le cache ne contenait qu’une réponse exacte : **25 novembre, 248 cotations**, avec 57 séries-semaines éligibles sur le produit, l’origine et le prix au kilo, mais **0 évaluable** pour la représentativité. Les 14 dates alors non archivées étaient classées « absent du cache », ce qui ne signifie pas que le RNM ne les a pas publiées. Les preuves datées des règles d’accès et de réutilisation sont consignées dans [conformite.md](conformite.md).

Les exports tests sont nommés `rungis_etude_2026-11-09_2026-11-27.csv` dans `data/raw/` et `data/clean/`. Les tableaux de couverture et de représentativité sont dans `data/clean/`. Les dossiers des données et des archives sont ignorés par Git.

## Résultats du pilote en ligne · 2 décembre 2026

**14 dates exactes sur 15 et 3 371 cotations Rungis uniques**, au format commun. La demande du mercredi 11 novembre a renvoyé le mardi 10 : cette réponse est conservée en preuve, mais elle n'a pas été comptée une seconde fois ni attribuée au mercredi. Les exports portent les mêmes noms que ceux du contrôle local et contiennent désormais les données officielles du test complet.

| Semaine RNM | Jours exacts | Séries évaluables | Prix du mercredi disponibles parmi elles |
|---|---:|---:|---:|
| 9 novembre | 4/5 | 54 | 0/54 |
| 16 novembre | 5/5 | 56 | 56/56 |
| 23 novembre | 5/5 | 57 | 57/57 |
| Ensemble | 14/15 | 167 | 113/167 |

Sur les 113 comparaisons possibles, l'écart absolu médian du mercredi à la médiane des autres jours est de **0,32 %** ; le 90e percentile est à **5,28 %**. Quatre comparaisons dépassent 10 %, avec un maximum de **14,58 %**. Ces variations invitent à traiter certaines séries, notamment la courgette ou la tomate, avec prudence.

**Recommandation provisoire :** le mercredi est un bon point de départ lorsqu’il existe, pas une couverture garantie. Faire valider par le groupe un jour de repli dans la même semaine, en gardant la date réellement affichée, et vérifier sur d'autres périodes avant de généraliser. Aucun historique exhaustif n'a été lancé et rien de cette étape n'a été publié.

## Pour terminer la semaine 2

1. Pilote borné effectué avec `--en-ligne` après confirmation de l’adresse de contact (non enregistrée dans le dépôt) et contrôle des règles RNM. Le scraper commun garde le cache, espace les requêtes de trois secondes et s’arrête en cas de 403 ou 429. Ne pas relancer en boucle.
2. Examiner la couverture et les écarts par série, puis décider avec le groupe si le mercredi est défendable ou si certaines séries demandent plusieurs jours. Ne pas lancer le gros historique tant que ce choix et la validation pédagogique ne sont pas clarifiés.
3. Compléter l’historique convenu et contrôler les doublons, les semaines absentes et les substitutions de dates. `--historique` peut déjà assembler les mercredis du cache dans une plage donnée, sans réseau. Le module protège les fichiers canoniques `data/raw/rungis.csv` et `data/clean/rungis.csv` : il ne les produit qu’avec `--finaliser` et une couverture exacte complète sur la période du projet. Si des jours fériés imposent une substitution, documenter d’abord une règle avec le groupe.

## Point du 8 décembre 2026

Le pilote est publié sur personne-4 (commit 2d7a367). Le formulaire officiel d’historique
a été vérifié sur trois références de gros : poireau France cat. I, carotte France extra
colis 12 kg et ail blanc sec Espagne cat. I 60–80 mm. Ces contrôles portent sur 2016, 2022
et janvier 2025, sans établir la couverture complète depuis 2015. Les 17 dates sans
bornes de la série carotte conservent le prix moyen et des bornes vides.

La [discussion #6](https://github.com/mhammouche-lab/agrowatch/issues/6) propose de
privilégier la source officielle et de laisser un mercredi absent sans valeur tant
qu’une règle de repli datée n’a pas été validée. Les exports canoniques ne sont pas
générés à partir du pilote. Le notebook S3 exploite les exports officiels du pilote
en les identifiant comme tels et applique le prix TTC/kg du schéma commun.
