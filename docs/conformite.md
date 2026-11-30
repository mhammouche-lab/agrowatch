# Conformité RNM et pilote Rungis — semaine 1

## Vérifications au 29 novembre 2026

| Point | Résultat | Pièce disponible |
|---|---|---|
| Règles d’accès | Le groupe indique avoir observé le 25 novembre que seul `/catalogue?` était interdit. Le 29 novembre, le navigateur a affiché une page d’erreur FranceAgriMer avec le code incident « WAF N/A ». Le contenu actuel du fichier reste à confirmer. | [Compte rendu du groupe](../README.md) · [robots.txt du RNM](https://rnm.franceagrimer.fr/robots.txt) |
| Réutilisation | Le texte officiel indexé indique que FranceAgriMer autorise la réutilisation, y compris commerciale, sous réserve de préserver l’intégrité des données et de citer précisément la source. L’ouverture directe des mentions légales a renvoyé un HTTP 403 lors de la vérification. | [Mentions légales RNM](https://rnm.franceagrimer.fr/rnm/infolegal.shtml) |
| Échantillons HTML | Les commentaires des deux extraits indiquent une récupération le 25 novembre 2026. Ces extraits permettent de reproduire la lecture des cotations hors ligne. | [Rungis, marché 123](../tests/exemple_rungis.html) · [Légumes GMS, marché 2502](../tests/exemple_gms.html) |
| Validation pédagogique | Demande préparée ci-dessous. Accord à consigner avec sa date et sa référence. | Réponse du professeur à joindre lorsqu’elle sera disponible. |

Le pilote utilise les extraits du dépôt. La collecte automatisée reste suspendue jusqu’à la vérification des règles d’accès. Quand les pages seront accessibles, archiver une copie datée du fichier robots.txt et des mentions légales avec leurs URL. Employer la mention « Source : FranceAgriMer – RNM » et conserver le marché, la date affichée et le libellé original.

## Échantillon et rapprochement

Depuis la racine du dépôt, avec les dépendances de `requirements.txt` :

```bash
python -m tests.test_commun
python -m analyses.4_echantillon_rungis
python -m streamlit run tests/demo_rungis.py
```

Le pilote en ligne crée `data/clean/rungis_echantillon_rnm_AAAA-MM-JJ.csv` au format commun et `data/clean/rungis_rapprochement_s1_rnm_AAAA-MM-JJ.csv` pour la démo. La date dans le nom correspond à la collecte. La page Streamlit lit ces exports locaux.

La cotation quotidienne de Rungis du 18 novembre et les cotations hebdomadaires GMS du 16 au 22 novembre 2026 appartiennent à la même semaine. Le premier filtre rapproche par semaine, produit, origine France/import et statut bio, sur les prix TTC au kg. En cas de rapprochement, relire les libellés pour vérifier la provenance, la variété, le calibre, la présentation et le conditionnement avant de calculer un écart.

| Produit | Gros à Rungis | Rayon GMS | Résultat |
|---|---|---|---|
| Ail | Violet sec, France, conventionnel, 7,91 €/kg TTC | Blanc sec, France, bio, 18,69 €/kg TTC | Variété et mode de production différents |
| Carotte | U.E., conventionnelle, en sac, 0,74 €/kg TTC. Une cotation France est à la botte. | France, 1,80 €/kg TTC en conventionnel et 2,34 €/kg TTC en bio | Origine différente pour la cotation au kg. La botte est exclue du rapprochement. |
| Poireau | France, conventionnel, 2,11 €/kg TTC après conversion de 2,00 €/kg HT | Aucune ligne dans l’extrait HTML GMS | Cotation GMS à rechercher sur la même semaine et caractéristiques à contrôler |

Sur ces trois produits, les extraits HTML donnent zéro paire comparable. Comme contrôle du code, l’ajout de la ligne de poireau de `data/fake.csv` fait apparaître une paire candidate qui reste à vérifier sur les libellés. Pour poursuivre, rechercher en priorité le poireau France conventionnel dans un échantillon GMS plus complet. Lors du pilote en ligne, prendre un jour de marché par semaine sur deux ou trois semaines et consigner les dates demandées et les dates renvoyées.

## Demande de validation à transmettre au professeur

> Bonjour,
>
> Pour le projet AgroWatch, je travaille sur les cotations de gros de Rungis et leur rapprochement avec les prix en grande surface. Notre premier test s’appuie sur les extraits RNM enregistrés par le groupe. Nous avons contrôlé la conversion HT vers TTC et filtré les cotations par semaine, unité, origine et mode de production.
>
> Pouvez-vous valider l’utilisation du RNM pour un pilote limité à deux ou trois semaines, après vérification et archivage du fichier robots.txt et des conditions de réutilisation ? Nous prévoyons une page Rungis par semaine, des requêtes espacées de trois secondes, un cache local et une attribution à FranceAgriMer – RNM.
>
> Merci,
> Nathan
