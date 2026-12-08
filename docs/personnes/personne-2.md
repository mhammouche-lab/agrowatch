# Personne 2 : légumes, viande et poisson de gros, mise à jour

À lire d'abord : [les consignes pour tous](README.md).

## 1. Collecter 12 marchés de grossistes
Avec ton script :

```
python scripts/collecte_grossistes_rungis.py
python -m scripts.verifier rungis_viande
python -m scripts.verifier rungis_poisson
```

- [ ] Les deux affichent « TOUT EST BON »
- [ ] Les fichiers viande, poisson **et légumes** sont dans la Release (pour les légumes : `gms_legumes_brut.csv` et `gms_legumes.csv`)

## 2. Corriger le code commun
- [x] Nettoyage, unités, TVA des fleurs, dates mensuelles, STADES (PR 8)

## 3. La mise à jour de chaque semaine
- [ ] Dans `SOURCES` (`update_weekly.py`), enlever le 72 : Bordeaux bio n'est pas dans nos 40 marchés
- [ ] Lancer `python update_weekly.py --simulation`, puis une vraie mise à jour

## 4. Ouvrir la PR
- [ ] Depuis `personne-2-grossistes`, qui contient déjà tout `personne-2` : une seule PR suffit

## 5. PDF : le processus de scraping
En quelques lignes : la liste des dates, la requête POST (marché + date), BeautifulSoup, le nettoyage, le CSV, puis la base. Le prof doit comprendre comment marche le programme.

## À envoyer aux autres
- [ ] À la personne 3 : tes problèmes rencontrés
- [ ] À la personne 5 : 2 ou 3 conclusions sur les légumes, avec un graphique
