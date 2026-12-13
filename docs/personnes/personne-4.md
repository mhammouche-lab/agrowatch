# Personne 4 : tous les grossistes de fruits et légumes, Mon panier

À lire d'abord : [les consignes pour tous](README.md).

## 1. Adapter le script à toutes les villes
Ton script accepte seulement le marché 123 et le mercredi, mais les villes ne publient pas toutes ce jour-là. Pour t'aider, `scripts/collecter.py` demande au site la liste des dates de chaque marché et en garde une par semaine, la plus proche du mercredi. Tu peux l'utiliser directement ou t'en servir comme modèle.

## 2. Collecter 15 marchés

```
python -m scripts.collecter rungis
python -m scripts.collecter grossistes_fruits_legumes
python -m scripts.verifier rungis
python -m scripts.verifier grossistes_fruits_legumes
```

C'est long (environ 8 600 pages, 10 à 15 h) : à lancer la nuit, avec le PC allumé. Commence par `rungis`.

- [ ] Les deux affichent « TOUT EST BON »
- [ ] Les fichiers sont dans la Release

## 3. Finir l'analyse et Mon panier
- [ ] Relancer `analyses/4_gros_vs_rayon.ipynb` avec l'historique complet, et refaire les 2 graphiques (pour l'instant, c'est le pilote)
- [ ] `dashboard/page_panier.py` : vérifier que le mode pilote disparaît avec `rungis.csv`, et utiliser le thème commun (`appliquer_theme` et `en_tete`, comme les autres pages)
- [ ] Ne jamais appeler l'écart « marge » ou « bénéfice »

## 4. Ouvrir la PR
- [ ] Depuis `personne-4`

## À envoyer aux autres
- [ ] À la personne 3 : tes problèmes rencontrés
- [ ] À la personne 5 : 2 ou 3 conclusions sur Rungis et les magasins, avec un graphique
