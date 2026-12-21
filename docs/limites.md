# Les limites et problèmes rencontrés

On a regroupé ici les problèmes rencontrés par chacun pendant le projet. Pour chacun, on explique le problème, ce qu'il cassait et la solution qu'on a trouvée.

## Le site renvoie une autre semaine sans prévenir

C'est le problème le plus surprenant. Quand on demande une semaine qui n'est pas encore publiée, le site ne renvoie pas d'erreur. Il envoie simplement la dernière semaine disponible, avec un statut 200, comme si tout s'était bien passé.

Notre script gardait donc une ancienne page en pensant qu'elle était nouvelle, et certains prix étaient comptés deux fois. On l'a remarqué en testant le 01/12 : la demande pour le 30/11 renvoyait la semaine du 23/11. Le même problème est arrivé à Rungis, où la demande du mercredi 11/11 a renvoyé les prix du mardi 10/11.

Pour corriger ça, le script compare maintenant la date affichée sur la page à la date demandée. Si elles ne correspondent pas à la même semaine (ou au même mois pour les marchés mensuels), la page est ignorée. On demande aussi au site la liste des dates réellement publiées avant de lancer la collecte.

## Des trous dans l'historique

Il n'y a aucun relevé entre mars et septembre 2020 (28 semaines, pendant le Covid), ni pour la semaine de Noël. Certains marchés ne sont également publiés que toutes les deux semaines ou une fois par mois.

On a choisi de ne jamais remplir ces trous : pas de 0 et pas de prix inventé. Pour comparer les années entre elles, on ne garde que les années complètes, avec au moins 45 semaines de relevés. 2020 et 2026 sont donc exclues de ces comparaisons.

## Des prix qui ne se comparent pas

Certains produits sont vendus au kg, d'autres à la pièce (laitue, concombre, avocat), à la botte ou en barquette. Chez les grossistes, les œufs sont même vendus par 100 et les fleurs par 10 tiges. Les prix de gros sont aussi en HT, alors que ceux des magasins sont en TTC.

On ne compare donc que des prix exprimés dans la même unité, et on ajoute la TVA aux prix de gros (5,5 % pour l'alimentaire et 10 % pour les fleurs). Le problème, c'est que certains produits ne peuvent plus être comparés : dans l'analyse des légumes, 7 légumes sur 21 n'ont pas pu être classés pour cette raison.

## Les variétés faussaient la comparaison bio

Pour un même produit, il existe plusieurs variétés et provenances, et elles changent selon les saisons. Au départ, on comparait le bio et le conventionnel seulement par produit. La tomate bio ressortait alors à +125 % par rapport à la tomate conventionnelle.

En regardant les libellés, on s'est rendu compte que la moitié des tomates bio relevées étaient des tomates cerises, alors qu'en conventionnel, il s'agissait surtout de tomates rondes, beaucoup moins chères. On comparait donc deux produits différents. On compare maintenant à variété égale (tomate cerise avec tomate cerise), et le surcoût de la tomate bio passe à +76 %.

## Le bio vendu en lot

En grande surface, environ 4 prix de fruits bio sur 10 correspondent à des lots (« le cdt 4 », « les 5 fruits »), alors que ce format n'existe presque pas en conventionnel. Ces prix ne peuvent pas être comparés.

Au final, environ un tiers des prix bio relevés en grande surface n'ont pas d'équivalent conventionnel. Les données bio sont donc moins nombreuses qu'on ne le pensait au départ. En plus, les magasins bio ne sont suivis que depuis mars 2022 : la comparaison porte donc sur 4 ans et demi, et non sur 11 ans.

## Le site change ses libellés

En décembre 2026, le site a retiré « (le kg) » des libellés du marché 3027 (légumes bio). En ajoutant les nouvelles semaines aux anciennes, un même produit se retrouvait avec deux noms différents, ce qui créait des doublons. On s'appuie donc sur le nom du produit obtenu après nettoyage, qui reste stable, et on retire « (le kg) » des anciens libellés avant de fusionner les données.

## Récupérer beaucoup de pages sans surcharger le site

Comme il faut environ 620 pages par marché pour 11 ans d'historique, on a ajouté une pause entre chaque page. Pendant la collecte, on a quand même eu des coupures de connexion et des pages qui mettaient plus de 30 secondes à répondre. Le script réessaie alors 3 fois, en attendant 30 secondes entre chaque essai. Si la page ne vient toujours pas, il n'enregistre rien pour cette date et la signale à la fin dans la liste des problèmes. Comme il enregistre les prix toutes les 50 pages, il suffit de le relancer : il repart du fichier déjà commencé et ne redemande que les dates manquantes. Le script de mise à jour hebdomadaire, lui, ne redemande pas automatiquement une semaine qui a échoué entre deux semaines réussies, donc il faut parfois relancer la collecte d'un marché à la main.

## Ce que nos résultats ne disent pas

- Le RNM donne des prix moyens relevés, pas le prix exact d'une enseigne.
- On connaît les prix, mais pas les quantités vendues.
- L'écart entre le prix de gros et le prix en rayon ne correspond pas à la marge du magasin. Il faut aussi prendre en compte le transport, les pertes, le stockage et les salaires.
- Pour Rungis, on ne garde qu'un jour par semaine (le mercredi quand c'est possible). Sur nos trois semaines de test, ce jour s'écarte en médiane de 0,3 % des autres jours, mais jusqu'à 15 % pour certains produits comme la courgette ou la tomate.
- Une médiane mélange les produits présents en rayon une semaine donnée. Une baisse de prix peut donc venir d'un changement de variété ou de provenance, et pas seulement de la saison.
- Un écart de prix ne dit rien sur la qualité des produits.

## Ce qu'on n'a pas pu faire

On voulait aussi comparer avec les prix de la vente directe grâce aux données Pricco de l'INRAE, mais on n'a pas obtenu leur accord écrit pour les utiliser. On a donc laissé cette partie de côté.
