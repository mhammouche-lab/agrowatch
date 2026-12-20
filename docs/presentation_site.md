# Le site qu'on scrape : le RNM de FranceAgriMer

*Partie du rendu rédigée par la personne 3.*

## Qui publie ces prix

**FranceAgriMer** est l'établissement public qui suit les filières agricoles et de la pêche en France. Son service **RNM** (Réseau des Nouvelles des Marchés) relève et publie les prix des produits frais : fruits, légumes, viande, poisson, produits laitiers et œufs, fleurs.

Le site **rnm.franceagrimer.fr** donne ces prix gratuitement, à tous les stades de la filière : production, expédition, import, marchés de gros et magasins de détail. La réutilisation est autorisée, à condition de citer la source (mentions légales : rnm.franceagrimer.fr/rnm/infolegal.shtml). Chaque graphique du projet porte donc la mention « Source : FranceAgriMer - RNM ».

## Comment le site est organisé

Le site est rangé par **marché**. Au sens du RNM, un marché est un circuit de vente pour une famille de produits, avec un numéro :

| Exemple | Numéro | Ce qu'il donne |
|---|---|---|
| Fruits en grande surface | 2503 | le prix payé par le client, en € TTC le kg, chaque semaine |
| Légumes en magasins spécialisés bio | 3027 | le prix en magasin bio, en € TTC le kg, chaque semaine |
| Fruits et légumes au MIN de Rungis | 123 | le prix de gros, en € HT le kg, chaque jour de marché |

Chaque marché a sa page, par exemple **rnm.franceagrimer.fr/prix?M2503:MARCHE**. Cette page contient :
- **une date** : « semaine 47 du 16-11-2026 », un jour de marché pour les grossistes, ou un mois pour les marchés mensuels ;
- **l'en-tête du tableau**, qui donne la taxe et l'unité : « en € TTC le kg », « en € HT les 100 pièces », « les 10 tiges » ;
- **un tableau de prix**, avec une ligne par produit : le libellé (par exemple « POMME Golden France cat. I (le kg) »), le prix moyen, la variation depuis le relevé précédent, le prix minimum et le prix maximum.

Le libellé mélange plusieurs informations : le produit, la variété, la provenance, la catégorie, le conditionnement et l'unité. Le mot « biologique » indique un produit bio.

## Comment on accède à l'historique

Le site **n'a pas d'API** et n'affiche que **la dernière date publiée** : aucun lien ne mène aux semaines passées.

L'historique passe par **un formulaire** : quand on choisit une date sur le site, le navigateur envoie une requête POST avec le numéro du marché et la date. Le serveur renvoie alors la page de ce marché pour cette date. Le site donne aussi la liste de toutes les dates publiées pour chaque marché.

Notre programme fait la même chose que le navigateur : il demande la liste des dates, envoie le formulaire pour chaque date retenue, puis lit le tableau (le détail est dans la partie « Le processus de scraping »).

On travaille **par marché** plutôt que par produit : une seule page donne tous les produits d'une semaine. Il suffit d'environ 620 pages pour 11 ans de tous les fruits en grande surface, là où un historique produit par produit demanderait des dizaines de milliers de pages.

## Ce qu'on a pris sur le site

Le RNM publie de nombreux marchés. On en garde **40**, ceux qui répondent à nos questions de consommateur : les **magasins** (le prix payé par le client) et les **grossistes** (le prix de gros).

| Produits | Grandes surfaces | Magasins bio | Grossistes |
|---|---|---|---|
| Fruits et légumes | 2503, 2502 | 3026, 3027 | Rungis 123, 10 autres marchés dans 9 villes françaises, plus 4 marchés bio |
| Viande | 2501 | 3029 | Rungis (7 marchés) |
| Poisson | 2500 | | Rungis (5 marchés) |
| Produits laitiers et œufs | 2504 | 3028 | 155, 1458, 3017 |
| Fleurs | | | Rungis 122 |

**Ce qu'on laisse de côté :** les stades production, expédition et import, qui donnent des prix professionnels (souvent au colis, en HT) que le client ne paie pas. On laisse aussi les marchés hors de France (Berlin, Munich) et les marchés arrêtés (gibier 165, Bordeaux bio 72).

**La période :** une date par semaine depuis janvier 2015 (une par mois pour les marchés 155 et 3017). Les magasins bio ne sont suivis par le RNM que depuis **mars 2022**.

## Les règles d'accès qu'on respecte

- Le fichier **robots.txt** du site n'interdit que les pages `/catalogue?`. Les pages `/prix`, qu'on utilise, sont autorisées. Vérifié le 25/11/2026 (preuves datées dans `docs/conformite.md`).
- **Une pause** entre deux pages (3 secondes pour les premières collectes, 1 seconde ensuite), et **un User-Agent honnête** qui dit qui nous sommes : « AgroWatch - projet étudiant Eugenia School », avec une adresse de contact.
- **Arrêt immédiat** si le site refuse (erreurs 403 ou 429).
- **Chaque page n'est téléchargée qu'une fois** : elle est gardée en cache, et une collecte interrompue reprend là où elle s'était arrêtée.

## En chiffres

| | |
|---|---|
| Marchés collectés | 40 |
| Période | janvier 2015 à décembre 2026 (mars 2022 pour les magasins bio) |
| Exemple, magasins bio (personne 3) | 4 marchés, 240 semaines chacun, 20 251 prix |
| Exemple, fruits en grande surface (personne 1) | 586 semaines, 26 838 prix |
| Sources complémentaires | API publique RappelConso (rappels de produits, 526 fiches) |
