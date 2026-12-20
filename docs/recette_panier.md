# Recette AgroWatch du 14 décembre 2026

Lancer depuis la racine : `streamlit run dashboard/app.py --server.address 127.0.0.1 --server.runOnSave true`.
Utiliser les fichiers de la Release dans `data/clean/` ; aucun fichier de données ne doit entrer dans un commit.

## Rejouer les cas principaux

1. Dans Mon panier, sélectionner Rungis, 08/12/2026, puis rechercher « pomme ». Les résultats apparaissent pour ce marché et cette date, sauf élargissement explicite.
2. Ajouter trois références, saisir 1,5, 2 et 2,5 kg, puis actualiser l'URL courante. Vérifier les lignes, les quantités, le total et les filtres.
3. Élargir la recherche et ajouter le Belchard/Chantecler 136/200 g depuis Bordeaux-Brienne en plus de Rungis. Les deux lignes gardent leur provenance.
4. Essayer 0, 0,05, puis 100 kg. Vérifier l'erreur française. Cliquer sur Augmenter de 0,5 kg et comparer le champ, la ligne, le total, le badge et le tableau.
5. Retirer un article puis annuler dans les dix secondes. Vérifier que la quantité est retrouvée et que la page ne revient pas en haut.
6. Rechercher « zzzzqq ». Aucune offre de création de produit : message en français et suggestions d'aliments.
7. À 375 px : tester les six pages, le menu, la touche Tab et le comparatif rempli. Sur Rappels, vérifier la date, le motif complet et le lien officiel.

Tests hors navigateur : `python -m tests.test_commun`, `python -m tests.test_collecte_rungis`,
`python -m tests.test_pilote_rungis`, `python -m tests.test_panier_etat`.

## Limites de l'aperçu

- La restauration dépend de l'URL de panier et des fichiers locaux ignorés par Git (`.panier-etats/`). Ne pas partager le lien personnalisé. Un hébergement sur plusieurs instances aura besoin d'un stockage partagé avant de pouvoir promettre la persistance.
- La comparaison ne remplace ni une offre commerciale ni un prix de magasin. Les cotations sont affichées TTC et aucun supplément de TVA, frais ou remise n'est calculé.
- Le badge, les prix et les comparaisons se recalculent dans le même rendu, sans fragment séparé pour le panier. Les chargements utilisent le cache et des messages français. La vérification à 375 px et au clavier ne vaut pas audit complet WCAG.
- Les changements sont sauvegardés sur la branche de travail. Aucune fusion n'est réalisée ici.
