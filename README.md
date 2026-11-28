# AgroWatch : de la ferme au rayon

Projet de web scraping et d'analyse de données, M1 Data & IA, Eugenia School.
On scrape les prix des fruits et légumes sur le site du RNM (FranceAgriMer) pour répondre à une question :
**de combien augmente le prix entre le marché de gros et le rayon, quand faut-il acheter, et où trouver les rappels officiels ?**

Source principale : FranceAgriMer - RNM (rnm.franceagrimer.fr), réutilisation autorisée avec mention de la source.

---

## Démarrer (tout le monde, le premier jour)

```bash
git clone <adresse du dépôt>
cd agrowatch
pip install -r requirements.txt
python tests/test_commun.py      # doit afficher "Tous les tests passent."
```

Puis chacun crée sa branche : `git checkout -b personne-1` (ou 2, 3, 4, 5).

## Ce qui est déjà prêt (le socle commun)

| Fichier | À quoi ça sert |
|---|---|
| `common/scraper_rnm.py` | La fonction de scraping que tout le monde utilise. On change seulement le code du marché. |
| `common/nettoyage.py` | Le découpage des libellés et le calcul du prix TTC au kg, identiques pour tous. |
| `common/schema.md` | Le format des données : les colonnes, dans l'ordre, avec leurs règles. |
| `common/style.py` | Les couleurs et le style des graphiques, et la mention obligatoire de la source. |
| `data/fake.csv` | 10 vraies lignes au bon format, pour commencer les analyses et le dashboard sans attendre. |
| `tests/` | Deux vraies pages du RNM enregistrées et des tests qui vérifient que tout marche. |

Vérifications faites le 25/11/2026 : le robots.txt du RNM n'interdit que `/catalogue?`, les pages `/prix` sont autorisées, et les mentions légales autorisent la réutilisation avec citation de la source.

### Exemple : récupérer ses données

```python
from common.scraper_rnm import recuperer_historique
from common.nettoyage import nettoyer

brut = recuperer_historique(2502, "2015-01-05", "2026-11-23")   # légumes en grande surface
brut.to_csv("data/raw/gms_legumes.csv", index=False)

propre = nettoyer(brut)
propre.to_csv("data/clean/gms_legumes.csv", index=False)
```

Avant de lancer l'historique complet, testez sur 2 ou 3 semaines, et mettez l'adresse mail du groupe dans `USER_AGENT` (en haut de `scraper_rnm.py`).

---

## Qui fait quoi

### Personne 1 : fruits en grande surface
**Source :** RNM, Fruits France DETAIL GMS, marché **2503** (rnm.franceagrimer.fr/prix?M2503:MARCHE), € TTC/kg, chaque semaine depuis 2015.

**Ce qu'elle fait :**
- Scrape l'historique des fruits en supermarché et le nettoie
- Trouve les mois les moins chers pour chaque fruit
- Construit la page « Prix » des fruits dans le dashboard
- Crée la base SQLite commune à partir des fichiers propres de chacun

**Ce qu'elle livre :**
- `data/clean/gms_fruits.csv`
- `analyses/1_saisonnalite_fruits.ipynb` + `figures/heatmap_mois_fruits.png`
- `dashboard/page_prix_fruits.py`
- `data/agrowatch.db` et le script `common/base.py` qui la crée

### Personne 2 : légumes en grande surface
**Source :** RNM, Légumes France DETAIL GMS, marché **2502** (rnm.franceagrimer.fr/prix?M2502:MARCHE), € TTC/kg, chaque semaine depuis 2015.

**Ce qu'elle fait :**
- Scrape l'historique des légumes en supermarché et le nettoie
- Analyse l'évolution des prix sur 10 ans et les produits les plus volatils
- Construit la page « Prix » des légumes dans le dashboard
- Met en place la mise à jour automatique chaque semaine

**Ce qu'elle livre :**
- `data/clean/gms_legumes.csv`
- `analyses/2_evolution_volatilite.ipynb` + `figures/evolution_10ans.png`, `figures/volatilite.png`
- `dashboard/page_prix_legumes.py`
- `update_weekly.py`

### Personne 3 : le bio
**Sources :** RNM, magasins spécialisés bio, fruits marché **3026** (rnm.franceagrimer.fr/prix?M3026:MARCHE) et légumes marché **3027** (rnm.franceagrimer.fr/prix?M3027:MARCHE), depuis mars 2022 ; plus les lignes « biologique » des fichiers GMS des personnes 1 et 2.

**Ce qu'elle fait :**
- Scrape les prix des magasins bio et les nettoie
- Compare le bio et le conventionnel, puis les magasins bio et les supermarchés
- Crée les filtres bio et origine du dashboard
- Tient à jour ce README et la liste des sources

**Ce qu'elle livre :**
- `data/clean/bio_magasins.csv`, produit par `scraping/bio_magasins.py`
- `analyses/3_bio.ipynb` + `figures/bio_vs_conventionnel.png`, `figures/magasin_bio_vs_gms.png`
- `dashboard/filtres.py`
- `README.md` et `docs/sources.md`

**Utiliser les filtres bio et origine dans une page du dashboard :**
```python
from dashboard.filtres import afficher_filtres
df_filtre = afficher_filtres(df)   # affiche les filtres dans la barre latérale et renvoie le DataFrame filtré
```

### Personne 4 : le prix de gros
**Source :** RNM, MIN de Rungis, marché **123** (rnm.franceagrimer.fr/prix?M0123:MARCHE), € HT/kg, chaque jour depuis 2015 (un jour par semaine suffit) ; robots.txt (rnm.franceagrimer.fr/robots.txt) et mentions légales (rnm.franceagrimer.fr/rnm/infolegal.shtml).

**Ce qu'elle fait :**
- Scrape les prix de Rungis ; `nettoyer()` les convertit automatiquement en TTC
- Calcule l'écart entre prix de gros et prix en rayon, et compare France et import
- Construit la page « Mon panier » du dashboard
- Garde les preuves de conformité (captures datées) et obtient l'accord du prof

**Ce qu'elle livre :**
- `data/clean/rungis.csv`
- `analyses/4_gros_vs_rayon.ipynb` + `figures/ecart_gros_detail.png`, `figures/france_vs_import.png`
- `dashboard/page_panier.py`
- `docs/conformite.md` (captures du robots.txt et des mentions légales, réponse du prof)

### Personne 5 : rappels et vente directe
**Sources :** RappelConso, export CSV officiel sur data.gouv.fr (jeu « RappelConso V2 – Rappels de produits »), filtré sur l'alimentation ; Pricco de l'INRAE (pricco.sk8.inrae.fr, 2021-2024), seulement si l'INRAE donne son accord.

**Ce qu'elle fait :**
- Importe les rappels alimentaires et, si c'est autorisé, les prix de vente directe
- Analyse les types et motifs de rappels, et compare vente directe et supermarché
- Construit la page « Rappels » et assemble toutes les pages du dashboard
- Prépare les slides et la démonstration

**Ce qu'elle livre :**
- `data/clean/rappels.csv` (+ `data/clean/pricco.csv` si autorisé)
- `analyses/5_rappels_vente_directe.ipynb` + `figures/rappels_motifs.png`, `figures/vente_directe_vs_gms.png`
- `dashboard/page_rappels.py` et `dashboard/app.py` (qui assemble toutes les pages)
- Les slides de la présentation

---

## Calendrier de travail sur un mois

| Étape | Période prévue |
|---|---|
| Socle et architecture | Semaine 1 |
| Scraping des historiques | Semaines 1 et 2 |
| Nettoyage et normalisation | Mi-semaine 1 à fin de semaine 2 |
| Base de données SQLite | Début de semaine 1 à fin de semaine 2 |
| Analyses statistiques | Début de semaine 2 à fin de semaine 3 |
| Dashboard | Début de semaine 1 à début de semaine 4 |
| Automatisation | Mi-semaine 2 à première moitié de semaine 4 |
| Tests d’intégration | Début de semaine 3 à fin de semaine 4 |
| Présentation et soutenance | Semaine 4 |

| Échéance | Livrable attendu |
|---|---|
| Fin de semaine 1 | Scrapers testés, schéma SQLite, dashboard initial et échantillons propres |
| Fin de semaine 2 | Historiques collectés et données normalisées |
| Fin de semaine 3 | Analyses statistiques, visualisations et fonctionnalités intégrées |
| Fin de semaine 4 | Automatisation, tests, corrections et soutenance |

Une démonstration collective en fin de chaque semaine permet de repérer rapidement les incompatibilités entre les contributions.

---

## Règles pour travailler ensemble

- **Chacun ne modifie que ses propres fichiers.** Les fichiers de `common/` ne changent qu'après accord du groupe.
- **Le format des données ne change pas** sans prévenir tout le monde (voir `common/schema.md`).
- **Un libellé mal découpé ?** On corrige dans `common/nettoyage.py`, puis on relance `python tests/test_commun.py`.
- **Chaque graphique** utilise `common/style.py` et affiche la source.
- **Les données ne vont pas sur GitHub** (voir `.gitignore`) : on les partage dans le dossier de l'école, avec la date dans le nom du fichier.
- **Une branche par personne**, et on fusionne dans `main` ensemble, pendant les jours en classe.
- **Binômes :** personnes 1 + 2 (grande surface), personnes 3 + 4 (bio et gros). La personne 5 assemble le dashboard.

## Pièges connus du site RNM

- Si on demande une date trop ancienne ou un dimanche, le site renvoie une autre date sans prévenir. Le scraper garde toujours la date **affichée** et supprime les doublons.
- Les prix de gros (Rungis) sont **HT**, ceux du détail sont **TTC**. On compare toujours `prix_ttc_kg`.
- Les prix « à la pièce », « la botte » ou « la barquette » n'ont pas de `prix_ttc_kg` : on ne les compare pas aux prix au kg.
- L'écart entre prix de gros et prix en rayon n'est pas la marge du magasin (transport, pertes, salaires).
- Dans les magasins spécialisés bio (marchés 3026 et 3027), tous les produits sont bio, même si le libellé ne dit pas « biologique ». `scraping/bio_magasins.py` met `bio = True` pour ces lignes.
- Les séries magasins bio commencent en mars 2022 : toutes les comparaisons bio partent de là.

La liste complète des sources et leurs conditions de réutilisation est dans `docs/sources.md`.
