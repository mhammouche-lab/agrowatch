# Personne 1 : fruits, viande, JSON

À lire d'abord : [les consignes pour tous](README.md).

## 1. Le tableau des données
- [x] [docs/tableau_donnees.md](../tableau_donnees.md)

## 2. Collecter 5 marchés

```
python -m scripts.collecter gms_viande
python -m scripts.collecter grossistes_oeufs_laitiers_fleurs
python -m scripts.verifier gms_viande
python -m scripts.verifier grossistes_oeufs_laitiers_fleurs
```

- [ ] Les deux affichent « TOUT EST BON »
- [ ] Les fichiers sont dans la Release

## 3. Réunir tous les JSON
Quand tout le monde a partagé ses données, mettre tous les CSV bruts dans `data/raw/`, puis :

```
python -m scripts.export_json data/raw/*_brut.csv
```

- [ ] `data/clean/agrowatch.json` contient les 40 marchés
- [ ] La base se recrée sans erreur avec tous les fichiers (`python common/base.py`)

## 4. PDF : le tableau des données
- [ ] Une page claire, à partir de `docs/tableau_donnees.md`

## À envoyer aux autres
- [ ] À la personne 3 : mes problèmes rencontrés
- [ ] À la personne 5 : 2 ou 3 conclusions sur les fruits, avec un graphique
