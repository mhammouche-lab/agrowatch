# Plan du rendu PDF

Rendu à déposer sur Inside avant le 25/12, dans l'espace du cours COD0811 (rangé dans le semestre 2). Le prof demande un PDF avec le lien vers notre dépôt GitHub **public**. Il a aussi mis un document pour guider le rendu sur Inside : le relire avant de finir la mise en page.

**À faire avant l'envoi :** le dépôt mhammouche-lab/agrowatch est encore privé. Il faut que son propriétaire le passe en public (Settings > General > Danger Zone > Change visibility), sinon le prof ne pourra pas l'ouvrir.

## Les parties, dans l'ordre

| # | Partie | Fichier | Qui | État |
|---|---|---|---|---|
| | Page de garde : titre, noms, lien GitHub | | Personne 3 | à faire à la fin |
| 1 | Le projet : la question, les 40 marchés | README, « Le projet en bref » | Personne 1 | prêt |
| 2 | Le site qu'on a scrapé | `docs/presentation_site.md` | Personne 3 | prêt |
| 3 | Le tableau des données | `docs/tableau_donnees.md` | Personne 1 | prêt |
| 4 | Le processus de scraping | `docs/processus_scraping.md` | Personne 2 | prêt |
| 5 | L'utilisation des données (dashboard, API, JSON) | à écrire | Personne 5 | à faire |
| 6 | Les résultats de chacun, avec un graphique | notebooks et `figures/` | Tout le monde | voir ci-dessous |
| 7 | Les limites et problèmes rencontrés | `docs/limites.md` | Personne 3 | prêt, à compléter si besoin |
| 8 | Annexes : sources et conformité | `docs/sources.md`, `docs/conformite.md` | Personnes 3 et 4 | prêt |

## Les résultats de chacun

| Qui | Graphique | Conclusions | État |
|---|---|---|---|
| Personne 1 (fruits) | `heatmap_mois_fruits.png` | notebook 1 | à envoyer |
| Personne 2 (légumes) | `evolution_10ans.png`, `volatilite.png` | notebook 2, « Ce qu'on retient » | prêt |
| Personne 3 (bio) | `bio_vs_conventionnel.png`, `magasin_bio_vs_gms.png` | notebook 3, « Ce qu'on retient » | prêt |
| Personne 4 (gros) | `ecart_gros_detail.png`, `france_vs_import.png` | notebook 4 | à envoyer |
| Personne 5 (rappels) | `rappels_motifs.png` | notebook 5 | à écrire |

## Ce que chacun envoie à la personne 3

- 2 ou 3 conclusions avec un graphique, si elles ne sont pas encore dans son notebook.
- Un problème rencontré qui manquerait dans `docs/limites.md` : le problème, ce que ça cassait, la solution.

## Mise en page

- Les mêmes mots partout : grande surface, magasin bio, grossiste, prix de gros, prix en rayon.
- Chaque graphique garde son titre et sa mention de source.
- Les chiffres arrondis, avec la période et le nombre de produits.
- Pas de code dans le PDF, sauf si une partie en a besoin pour expliquer. Le lien vers le dépôt suffit.
