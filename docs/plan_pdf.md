# Plan du rendu PDF

*Mise en page : personne 3. Rendu sur Inside le 25 décembre 2026, après une relecture à cinq.*

Chaque partie est écrite dans un fichier Markdown du dépôt. La personne 3 les assemble dans cet ordre, avec la même mise en page partout : titres numérotés, un graphique par conclusion avec sa source, et les mêmes noms de marchés.

| # | Partie | Fichier | Qui | État |
|---|---|---|---|---|
| 1 | Le projet en bref : la question, les 40 marchés, la méthode | README, « Le projet en bref » | Personne 1 | prêt |
| 2 | Le site qu'on scrape | `docs/presentation_site.md` | Personne 3 | prêt |
| 3 | Le tableau des données | `docs/tableau_donnees.md` | Personne 1 | prêt |
| 4 | Le processus de scraping | `docs/processus_scraping.md` | Personne 2 | prêt |
| 5 | L'utilisation des données : dashboard, API, JSON | à créer | Personne 5 | à faire |
| 6 | Les résultats : 2 ou 3 conclusions avec un graphique par personne | notebooks 1 à 5 et `figures/` | Tout le monde | voir ci-dessous |
| 7 | Les limites rencontrées | `docs/limites.md` | Personne 3 | prêt, à compléter avec vos retours |
| 8 | Annexes : sources, conformité, qui a fait quoi | `docs/sources.md`, `docs/conformite.md`, README | Personnes 3 et 4 | prêt |

## Partie 6 : les conclusions de chacun

| Qui | Graphique | Conclusions | État |
|---|---|---|---|
| Personne 1 (fruits) | `figures/heatmap_mois_fruits.png` | notebook 1 | à envoyer |
| Personne 2 (légumes) | `figures/evolution_10ans.png`, `figures/volatilite.png` | notebook 2, « Ce qu'on retient » | prêt |
| Personne 3 (bio) | `figures/bio_vs_conventionnel.png`, `figures/magasin_bio_vs_gms.png` | notebook 3, « Conclusions » | prêt |
| Personne 4 (gros) | `figures/ecart_gros_detail.png`, `figures/france_vs_import.png` | notebook 4 | à envoyer |
| Personne 5 (rappels) | `figures/rappels_motifs.png` | notebook 5 (« à écrire ») | à faire |

Les conclusions de la personne 3, à reprendre telles quelles :
- En grande surface, le bio coûte en médiane environ **50 % de plus** que le conventionnel, à variété égale (29 produits, mars 2022 à novembre 2026). Le lait bio est l'exception, à +19 %.
- Pour un produit bio, **le magasin spécialisé n'est pas plus cher que la grande surface** (-3 % en médiane sur 25 produits). Il est même nettement moins cher pour le raisin (-33 %), le poireau (-22 %), l'orange (-20 %) et la tomate (-16 %). En revanche, le poulet (+22 %), les œufs (+17 %) et la carotte (+25 %) bio coûtent plus cher en magasin bio.

## Ce que chacun doit envoyer à la personne 3

1. **Ses problèmes rencontrés** s'ils ne sont pas déjà dans `docs/limites.md` : le problème, ce que ça cassait, la solution (2 ou 3 lignes).
2. **2 ou 3 conclusions avec un graphique**, s'ils ne sont pas déjà dans le tableau de la partie 6.

## Règles de mise en page

- Un titre par partie, numéroté comme ci-dessus.
- Chaque graphique a un titre qui dit ce qu'il montre et la mention « Source : FranceAgriMer - RNM, données récupérées le JJ/MM/AAAA ».
- Les chiffres arrondis à l'unité (« +51 % », pas « +50,9 % »), avec la période et le nombre de produits.
- Les mêmes mots partout : « grande surface » (pas GMS dans le texte), « magasin bio », « grossiste », « prix de gros », « prix en rayon ».
- Pas de code dans le PDF, sauf un court extrait si une partie l'explique (la requête POST, par exemple). Les liens vers le dépôt GitHub suffisent.
