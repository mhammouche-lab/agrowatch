# Les limites rencontrées

*Partie du rendu rédigée par la personne 3, à partir des problèmes rencontrés par chaque personne.*

Pour chaque limite : le problème, ce que ça cassait, et ce qu'on a fait.

## 1. Les pièges du site

**Le site renvoie une autre date sans prévenir.**
- Problème : si on demande une date sans page (semaine pas encore publiée, dimanche, jour férié), le site ne renvoie pas d'erreur. Il envoie la dernière page publiée avant, avec un statut 200, comme si tout allait bien.
- Ce que ça cassait : le programme gardait une vieille page en pensant qu'elle était nouvelle, et comptait deux fois les mêmes prix. On l'a vu le 01/12 : la demande du 30/11 a renvoyé la semaine du 23/11. À Rungis, la demande du mercredi 11/11 a renvoyé le mardi 10/11.
- Solution : le programme compare la date affichée sur la page à la date demandée. Si elles ne tombent pas dans la même semaine (le même mois pour les marchés mensuels), la page est écartée. Depuis, on demande d'abord au site la liste des dates qu'il a vraiment publiées.

**Des trous dans l'historique.**
- Problème : aucun relevé de mars à septembre 2020 (Covid, 28 semaines), pas de prix la semaine de Noël, et certains marchés ne sont publiés que tous les 15 jours (viande, marché 153) ou une fois par mois (155, 3017).
- Solution : on ne remplit jamais un trou (pas de 0, pas de prix inventé). Pour comparer des années entre elles, on ne garde que les années complètes, avec au moins 45 semaines : 2020 et 2026 sont exclues de ces comparaisons.

**Le site change ses libellés.**
- Problème : en décembre 2026, le site a retiré « (le kg) » des libellés du marché 3027 (légumes bio).
- Ce que ça cassait : en ajoutant les nouvelles semaines aux anciennes, un même produit aurait eu deux noms, donc des doublons.
- Solution : on se base sur le nom du produit découpé par le nettoyage, qui ne change pas, et on retire « (le kg) » des anciens libellés avant de fusionner.

**Pas d'API, et un site parfois lent.**
- Problème : il faut une page par marché et par date, soit environ 620 pages par marché pour 11 ans. Pendant les collectes, des pages ont mis plus de 30 secondes à répondre, et des coupures de connexion ont interrompu certaines collectes.
- Solution : une pause entre chaque page pour ne pas surcharger le site, un cache pour ne jamais retélécharger une page, et une collecte qui reprend là où elle s'est arrêtée. Les dates en erreur sont notées « à relancer » et ne sont jamais enregistrées vides.

## 2. Des prix qui ne se comparent pas directement

**Des unités différentes.**
- Problème : certains produits sont vendus au kg, d'autres à la pièce (laitue, concombre, avocat), à la botte ou en barquette. Les œufs de gros sont en prix pour 100 pièces, les fleurs pour 10 tiges.
- Solution : on lit l'unité dans l'en-tête du tableau et dans le libellé. On ne compare que des prix dans la même unité, et le prix au kilo n'est calculé que pour les prix au kg. Conséquence : 7 légumes sur 21 ne peuvent pas être classés dans l'analyse des légumes.

**HT et TTC.**
- Problème : les prix de gros sont HT, ceux des magasins TTC.
- Solution : on ajoute la TVA aux prix de gros (5,5 % pour l'alimentaire, 10 % pour les fleurs) avant de comparer.

**Les variétés et les provenances.**
- Problème : un même produit a plusieurs variétés et provenances, et elles changent avec les saisons. En hiver, ce sont plus souvent des fruits importés.
- Ce que ça cassait : en comparant le bio et le conventionnel sans regarder la variété, on comparait des tomates cerises bio à des tomates rondes conventionnelles. La tomate bio ressortait à +125 % au lieu de +76 %.
- Solution : on compare à même semaine, même produit, même type de variété et même origine, et on prend la médiane quand il reste plusieurs prix.

**Le bio vendu en lot.**
- Problème : en grande surface, environ 4 prix de fruits bio sur 10 sont des lots (« le cdt 4 », « les 5 fruits »), sans équivalent en conventionnel.
- Conséquence : un tiers des prix bio n'ont pas de prix conventionnel comparable, et ne servent pas aux comparaisons. Les données bio sont donc plus minces qu'il n'y paraît.

**Une période bio plus courte.**
- Les magasins bio ne sont suivis que depuis mars 2022 : toutes les comparaisons bio portent sur 4 ans et demi, pas sur 11 ans.

## 3. Les limites de nos résultats

- **Des prix moyens observés**, pas les prix de toutes les enseignes : le RNM donne une moyenne relevée, pas le prix d'un magasin précis.
- **Pas de volumes de vente** : on sait combien coûte un produit, pas combien on en vend.
- **L'écart entre prix de gros et prix en rayon n'est pas la marge du magasin** : il comprend aussi le transport, les pertes, le stockage et les salaires.
- **Rungis, un jour par semaine** : on garde le jour le plus proche du mercredi. Sur le pilote de 3 semaines, il s'écarte en médiane de 0,32 % des autres jours, mais jusqu'à 14,6 % pour certaines séries (courgette, tomate).
- **Une médiane mélange ce qui est en rayon cette semaine-là** : une baisse de prix peut venir d'un changement de variété ou de provenance, pas seulement de la saison.
- **Un écart de prix ne dit rien de la qualité** des produits.

## 4. Ce qu'on n'a pas pu faire

- **Les prix de vente directe (Pricco, INRAE)** : on n'a pas eu l'accord écrit de l'INRAE pour réutiliser ces données, donc on ne les a pas utilisées.
- **La mise à jour automatique** : `update_weekly.py` récupère les nouvelles semaines, mais une semaine qui échoue (coupure réseau) alors que les suivantes réussissent n'est pas redemandée automatiquement. Il faut relancer la collecte du marché.
