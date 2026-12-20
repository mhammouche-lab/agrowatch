# Le processus de scraping

*Partie du rendu rédigée par la personne 2. Elle explique comment le programme passe d'une page du site
à un prix dans notre base.*

## Vue d'ensemble

```
liste des dates  →  requête POST (marché + date)  →  page HTML
      →  BeautifulSoup (lecture du tableau)  →  CSV brut  →  nettoyage  →  CSV propre  →  base SQLite
```

Le site du RNM (rnm.franceagrimer.fr) n'a pas d'API : les prix ne sont disponibles que dans des pages web.
Notre programme fait donc ce que ferait une personne, page par page : il choisit un marché et une date,
demande la page, puis recopie le tableau des prix.

## 1. La liste des dates

On veut **une page par semaine, de janvier 2015 à aujourd'hui**, soit environ 620 semaines par marché.

- Pour chaque marché, le script commun (`python -m scripts.collecter <nom>`) demande d'abord au site
  la liste de toutes les dates qu'il a publiées (le lien « toutes les dates du marché »).
- Il en garde **une par semaine** : celle qui est la plus proche du mercredi, depuis janvier 2015.
- Les données de Rungis viande et poisson (personne 2) ont été collectées avant ce script commun, avec
  **un lundi par semaine** : le site renvoie alors le dernier jour publié avant ce lundi (souvent le jeudi,
  le vendredi ou le samedi). C'est aussi une page par semaine, mais pas toujours le même jour que le script commun.
  Pour ne pas mélanger les deux méthodes, ces fichiers ne doivent pas être recollectés en partie avec le script commun.
- Deux marchés sont publiés **une fois par mois** (155 et 3017) : on garde alors une page par mois.
- Un marché de viande (153, produits tripiers) n'est publié **que tous les 15 jours** : certaines semaines n'ont donc pas de page.

## 2. La requête POST

Chaque page est demandée avec **une requête POST** vers `https://rnm.franceagrimer.fr/prix`, avec deux informations :

| Champ | Exemple | Sens |
|---|---|---|
| `MARCHE` | `2502` | le code du marché (ici : légumes en grande surface) |
| `DATE` | `07-12-26` | la date voulue (jour-mois-année) |

Nous avons trouvé ce format en observant le site (*reverse engineering*) : en choisissant un marché et une date
dans le navigateur, on voit le formulaire envoyé et ses champs.

**Le piège du site :** si aucune page n'existe à la date demandée, le site ne renvoie pas d'erreur.
Il renvoie **la dernière page publiée avant cette date**, sans prévenir. Le programme vérifie donc la date
écrite sur la page : elle doit tomber dans la même semaine que la date demandée (le même mois pour les
marchés mensuels). Sinon, la page est écartée, ce qui évite de compter deux fois les mêmes prix.

**Respect du site :**
- une pause entre deux requêtes : **3 secondes** pour les premières collectes, **1 seconde** maintenant ;
- un *User-Agent* qui dit qui nous sommes (« AgroWatch - projet étudiant ») ;
- arrêt immédiat si le site refuse (erreurs 403 ou 429) ;
- les pages déjà lues ne sont pas redemandées : si le programme s'arrête, on le relance et il reprend là où il en était.

Exemple : les 12 marchés de viande et de poisson de Rungis demandent environ 7 400 pages,
soit **environ 6 h 30** de collecte avec la pause de 3 secondes utilisée à ce moment-là.

## 3. La lecture de la page avec BeautifulSoup

La page HTML est lue avec la bibliothèque **BeautifulSoup**, qui permet de chercher des éléments dans la page :

- **la date** de la page : le texte « semaine … du 07-12-2026 » (ou « mois : novembre 2026 » pour les marchés mensuels) ;
- **la taxe et l'unité**, dans l'en-tête du tableau : « en € TTC le kg », « en € HT les 100 pièces », « les 10 tiges » ;
- **les lignes de prix** : chaque ligne du tableau dont la première cellule a la classe `tdcotl`.
  On y prend le libellé du produit, le prix moyen, la variation, le prix minimum et le prix maximum.

Le résultat est un **CSV brut** (`data/raw/<nom>_brut.csv`) : une ligne par prix, avec le texte du site tel quel.

## 4. Le nettoyage

Le libellé du site mélange plusieurs informations, par exemple :

> `CHICORÉE frisée France (la pièce)`

Le nettoyage (`common/nettoyage.py`, le même pour tout le groupe) le découpe en colonnes :
**produit** (chicorée), variété (frisée), **provenance** (France), conditionnement, **unité** (la pièce), bio ou non. Il fait aussi :

- le calcul du **prix TTC au kilo** (`prix_ttc_kg`) : les prix de gros sont HT, on ajoute la TVA
  (5,5 % pour l'alimentaire, 10 % pour les fleurs). Un prix à la pièce ou en lot n'a pas de prix au kilo ;
- la suppression des lignes qui ne sont pas des prix (les « indices ») ;
- la vérification qu'il n'y a pas de doublon (une ligne = une date, un marché, un libellé).

Le résultat est un **CSV propre** (`data/clean/<nom>.csv`), au même format pour tout le monde (`common/schema.md`).
Le script `scripts/verifier.py` contrôle chaque fichier avant de le partager.

## 5. La base de données

Les CSV propres de tout le groupe sont réunis dans **une base SQLite** (`data/agrowatch.db`, créée par `common/base.py`).
Le tableau de bord et les analyses lisent les prix dans cette base. Relancer le chargement ne crée pas de doublon.
Les données ne vont jamais dans le code sur GitHub : les CSV sont partagés dans une *Release* GitHub,
et l'export final se fait en JSON (`scripts/export_json.py`).

## 6. La mise à jour chaque semaine

Le script `update_weekly.py` regarde, pour chaque marché, la dernière semaine déjà collectée,
et ne demande que les semaines suivantes. Une semaine n'est publiée qu'une fois terminée :
on lance donc la mise à jour **le jeudi**. Détails dans `docs/mise_a_jour.md`.

## En chiffres (personne 2)

| Fichier | Marchés | Prix | Période |
|---|---|---|---|
| `gms_legumes` | 2502 | 37 950 | janvier 2015 → novembre 2026 |
| `rungis_viande` | 153, 156, 157, 158, 159, 162, 168 | 123 604 | janvier 2015 → décembre 2026 |
| `rungis_poisson` | 121, 502, 503, 504, 505 | 160 909 | décembre 2014 → décembre 2026 |
