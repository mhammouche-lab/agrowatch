# Le site qu'on a scrapé : le RNM de FranceAgriMer

Toutes nos données de prix viennent du site rnm.franceagrimer.fr. FranceAgriMer est l'organisme public qui suit les filières agricoles et la pêche en France, et le RNM (Réseau des Nouvelles des Marchés) est le service qui relève et publie les prix des produits frais : fruits et légumes, viande, poisson, produits laitiers, œufs et même fleurs.

Ce qui nous a intéressés, c'est que le site donne les prix à plusieurs étapes de la filière, du marché de gros jusqu'au magasin. On pouvait donc suivre un même produit de Rungis jusqu'au rayon d'une grande surface ou d'un magasin bio. Les données sont gratuites et leur réutilisation est autorisée si on cite la source. C'est pour ça que chacun de nos graphiques porte la mention « Source : FranceAgriMer - RNM ».

## Comment le site est construit

Le site est organisé par « marchés ». Pour le RNM, un marché correspond à un circuit de vente pour une famille de produits, et chacun a un numéro. Par exemple, 2503 correspond aux fruits en grande surface, 3027 aux légumes dans les magasins bio et 123 aux fruits et légumes du marché de gros de Rungis.

Chaque marché a sa propre page (par exemple rnm.franceagrimer.fr/prix?M2503:MARCHE). On y trouve une date (« semaine 47 du 16-11-2026 », ou un jour précis pour les grossistes), une ligne qui indique l'unité et la taxe (« en € TTC le kg ») et un tableau avec une ligne par produit. Pour chaque produit, le site donne le prix moyen, la variation depuis le relevé précédent, ainsi que le prix minimum et maximum.

Le libellé du produit regroupe beaucoup d'informations dans une seule phrase, par exemple « POMME Golden France cat. I (le kg) » : le produit, la variété, la provenance, la catégorie et l'unité. Pour le bio, le mot « biologique » est ajouté dans le libellé. Une bonne partie du nettoyage a consisté à découper ces libellés.

## Comment on a récupéré l'historique

C'est la première difficulté qu'on a rencontrée : le site n'a pas d'API, et la page d'un marché n'affiche que la dernière date publiée. Il n'y a aucun lien vers les semaines précédentes.

En regardant ce qui se passe quand on choisit une date sur le site, on s'est rendu compte que le navigateur envoie un formulaire (une requête POST) avec deux informations : le numéro du marché et la date. Le site renvoie alors la page de cette date. Il peut aussi renvoyer la liste de toutes les dates publiées pour un marché. Notre script fait donc la même chose qu'un navigateur : il récupère la liste des dates, envoie le formulaire pour chaque semaine et lit le tableau avec Beautiful Soup. Le détail est dans la partie sur le processus de scraping.

On a choisi de travailler par marché plutôt que par produit, parce qu'une seule page contient tous les produits d'une semaine. Pour 11 ans de fruits en grande surface, cela représente environ 620 pages. Produit par produit, il aurait fallu en télécharger des dizaines de milliers.

## Les marchés qu'on a gardés

Le RNM publie beaucoup de marchés, dont une grande partie concerne des prix professionnels (production, expédition, import), souvent au colis et en HT. Comme notre projet est pensé pour le consommateur, on a gardé 40 marchés : les magasins, pour connaître le prix payé en caisse, et les grossistes, pour connaître le prix de gros.

| Produits | Grandes surfaces | Magasins bio | Grossistes |
|---|---|---|---|
| Fruits et légumes | 2503, 2502 | 3026, 3027 | Rungis (123), 10 marchés dans 9 autres villes, 4 marchés bio |
| Viande | 2501 | 3029 | 7 marchés à Rungis |
| Poisson | 2500 | | 5 marchés à Rungis |
| Produits laitiers et œufs | 2504 | 3028 | 155, 1458, 3017 |
| Fleurs | | | 122 (Rungis) |

On a gardé une date par semaine depuis janvier 2015 (une par mois pour les marchés 155 et 3017, qui ne sont publiés que mensuellement). Les magasins bio ne sont suivis que depuis mars 2022, donc toute la partie bio commence à cette date.

## Les règles qu'on a respectées

Avant de lancer la collecte, on a vérifié le fichier robots.txt du site le 25/11/2026 : seules les pages /catalogue? sont interdites, alors que les pages /prix qu'on utilise sont autorisées (les preuves sont dans docs/conformite.md). On a aussi respecté quelques règles pour ne pas surcharger le site :

- une pause entre chaque page (3 secondes au début, puis 1 seconde) ;
- un User-Agent qui indique notre projet (« AgroWatch - projet étudiant Eugenia School ») ;
- un arrêt automatique si le site refuse nos requêtes (erreurs 403 ou 429) ;
- ne jamais redemander une page déjà récupérée : le script enregistre les prix au fur et à mesure (toutes les 50 pages) et, si on le relance, il repart du fichier déjà commencé en sautant les dates déjà faites.

Pour donner un ordre de grandeur, la partie bio représente à elle seule 4 marchés, 240 semaines par marché et un peu plus de 20 000 prix. Les fruits en grande surface représentent 586 semaines et environ 27 000 prix.
