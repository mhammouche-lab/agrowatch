# Personne 3 : bio, lait et œufs, PDF

À lire d'abord : [les consignes pour tous](README.md).

## 1. Collecter 5 marchés

```
python -m scripts.collecter bio_magasins
python -m scripts.collecter gms_lait_oeufs
python -m scripts.verifier bio_magasins
python -m scripts.verifier gms_lait_oeufs
```

La première commande prend les 4 marchés bio (3026, 3027, 3028, 3029) et marque toutes les lignes comme bio, comme ton script. La deuxième prend le 2504.

Si tu préfères garder `scraping/bio_magasins.py` :
- ajoute `3028: "lait et œufs", 3029: "viande"` dans `MARCHES_BIO` ;
- nomme le brut `data/raw/bio_magasins_brut.csv` ;
- lance-le avec `--fin` au lundi de la dernière semaine publiée, sinon une semaine pas encore publiée est gardée avec la mauvaise page.

- [ ] Les deux affichent « TOUT EST BON »
- [ ] Les fichiers sont dans la Release

## 2. Finir le notebook bio
Il n'a pas encore été lancé avec les vraies données.

- [ ] Télécharger `gms_fruits.csv` et `gms_legumes.csv` depuis la Release, et les mettre dans `data/clean/`
- [ ] Tout relancer, sans le message « Aucun fichier propre » (il voudrait dire que les résultats ne sont pas valables)
- [ ] Les 2 graphiques sont dans `figures/` : `bio_vs_conventionnel.png` et `magasin_bio_vs_gms.png`
- [ ] Les conclusions sont remplies

## 3. Ouvrir la PR
- [ ] Depuis `personne-3`, avec les filtres, le notebook et `docs/sources.md`

## 4. PDF : présentation du site, limites et mise en page
- [ ] Le site : qui le publie, ce qu'on y trouve, les 40 marchés qu'on prend et pourquoi, une capture d'écran
- [ ] Les limites : les problèmes envoyés par tout le monde, et comment on les a réglés
- [ ] La mise en page de tout le document, propre comme pour une entreprise

## À envoyer aux autres
- [ ] À la personne 5 : 2 ou 3 conclusions sur le bio, avec un graphique
