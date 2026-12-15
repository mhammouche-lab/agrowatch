# Mise à jour automatique chaque semaine (personne 2)

Le script `update_weekly.py` ajoute aux fichiers de `data/clean/` les semaines publiées par le RNM
depuis la dernière collecte, puis reconstruit la base `data/agrowatch.db`.

## Avant la première mise à jour

1. Chacun a lancé sa **collecte complète** une fois (le script ne fait jamais l'historique, il le complète) :
   - `python -m scripts.collecter gms_fruits` → `data/clean/gms_fruits.csv` (personne 1)
   - `python scripts/collecte_gms_legumes.py` → `data/clean/gms_legumes.csv` (personne 2)
   - `python scraping/bio_magasins.py` → `data/clean/bio_magasins.csv` (personne 3)
   - la collecte Rungis → `data/clean/rungis.csv` (personne 4)
   - depuis les nouvelles consignes (08/12/2026), les autres fichiers de `SOURCES` dans `update_weekly.py` :
     viande, poisson, lait-œufs en grande surface, bio, grossistes des autres villes, Rungis viande
     et poisson (`python scripts/collecte_grossistes_rungis.py`, personne 2), œufs, produits laitiers et fleurs.
     Si votre fichier a un autre nom, corrigez-le dans `SOURCES`.
2. Les fichiers sont réunis sur **un seul ordinateur**, celui qui fera tourner la mise à jour.
   Un fichier absent est simplement ignoré.

Cas particuliers gérés par le script : les marchés mensuels (155, 3017), dont une page est bonne si elle
est du mois demandé, et les marchés publiés tous les 15 jours (produits tripiers 153), dont la page en double
est ignorée.

## Lancer à la main

```bash
python update_weekly.py --simulation   # ce qui serait téléchargé, sans rien télécharger
python update_weekly.py                # la vraie mise à jour
```

Chaque lancement écrit dans `data/update_weekly.log` : semaines demandées, lignes ajoutées, erreurs.
Le brut de chaque mise à jour est gardé dans `data/raw/maj_<date>_<fichier>.csv`.

## Ce que fait le script, étape par étape

1. Pour chaque fichier et chaque marché, il lit la **dernière semaine déjà collectée**.
2. Il demande au site une page par semaine depuis, avec le scraper commun (pause de 3 s, arrêt si le site refuse).
3. **Semaine pas encore publiée :** le site renvoie alors la semaine d'avant sans prévenir. Le script le repère
   (la date affichée ne correspond pas à la date demandée), retire cette page du cache et la redemandera
   la semaine suivante.
4. Il nettoie les nouvelles lignes avec `nettoyer()`, les ajoute au fichier **sans doublons**
   (clé : `date_debut` + `code_marche` + `libelle_brut`) et écrit le fichier d'un coup : si le script est coupé,
   l'ancien fichier reste intact.
5. S'il y a eu des nouvelles lignes, il relance `common/base.py`.

Le script peut être relancé autant de fois qu'on veut : une semaine déjà présente n'est jamais ajoutée deux fois.

## Le lancer tout seul chaque semaine

Une semaine (du lundi au dimanche) n'est publiée qu'une fois finie : le dimanche 06/12/2026, la semaine du 30/11
n'était pas encore là, alors que le mardi 01/12 la semaine du 23/11 l'était déjà. On lance donc le **jeudi matin** :
la semaine qui vient de finir a eu le temps d'être publiée. Si elle n'est toujours pas là, elle sera prise la fois suivante.
Le script trouve tout seul le dossier du projet, il n'y a rien à changer dans les commandes à part les chemins.

### Windows (Planificateur de tâches)

Dans PowerShell, une seule fois (remplacer les deux chemins) :

```powershell
setx AGROWATCH_CONTACT "adresse.du.groupe@ecole.fr"
schtasks /Create /TN "AgroWatch mise a jour" /SC WEEKLY /D THU /ST 09:00 `
  /TR "C:\chemin\vers\python.exe C:\chemin\vers\agrowatch\update_weekly.py"
```

- Vérifier : `schtasks /Query /TN "AgroWatch mise a jour"`
- Lancer tout de suite pour tester : `schtasks /Run /TN "AgroWatch mise a jour"`
- Supprimer : `schtasks /Delete /TN "AgroWatch mise a jour" /F`

### Mac ou Linux (cron)

`crontab -e`, puis ajouter cette ligne (remplacer les chemins) :

```
0 9 * * 4  AGROWATCH_CONTACT="adresse.du.groupe@ecole.fr" /chemin/vers/agrowatch/.venv/bin/python /chemin/vers/agrowatch/update_weekly.py
```

L'ordinateur doit être allumé le jeudi à 9 h. S'il ne l'était pas, rien n'est perdu : la mise à jour suivante
récupère toutes les semaines manquées.

## Si quelque chose ne va pas

| Message dans le journal | Que faire |
|---|---|
| `absent, ignoré` | La collecte complète de ce fichier n'a pas encore été faite. |
| `pas encore publiée` | Normal : la semaine sera redemandée la prochaine fois. |
| `Le site a refusé la requête (code 403 ou 429)` | Le script s'est arrêté tout seul. Ne pas relancer en boucle : attendre un jour, et prévenir le groupe. |
| `erreur, à relancer` | Coupure réseau ponctuelle : relancer `python update_weekly.py`. |
| `erreur inattendue` | Le détail est dans le journal. Souvent un fichier de `data/clean/` modifié à la main : le recréer avec la collecte. |

Limite connue : si une semaine échoue (coupure réseau) alors que les suivantes réussissent, elle n'est pas
redemandée automatiquement. La relancer avec `recuperer_historique(code, date, date)` ou refaire la collecte
complète, qui relit le cache et ne retélécharge que les pages manquantes.
