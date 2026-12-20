"""
Base SQLite commune : data/agrowatch.db, créée à partir des fichiers propres de chacun.

Créer ou mettre à jour la base (depuis le dossier du projet) :
    python common/base.py

Lire les prix dans un notebook ou une page du dashboard :
    from common.base import lire_prix
    df = lire_prix(produits=["pomme", "poire"], stade="Détail GMS", debut="2022-01-01")

Règles :
    - la base se reconstruit toujours à partir des CSV de data/clean/ (format de common/schema.md) :
      on peut la supprimer et la recréer à tout moment, elle ne va jamais sur GitHub ;
    - relancer le script ne crée pas de doublons : une ligne de prix est identifiée par
      (date_debut, code_marche, libelle_brut) ; si elle existe déjà, elle est remplacée ;
    - un fichier absent est simplement ignoré (chacun ajoute le sien quand il est prêt).
"""

import os
import sqlite3
import sys

import pandas as pd

DOSSIER_PROJET = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, DOSSIER_PROJET)
CHEMIN_BASE = os.path.join(DOSSIER_PROJET, "data", "agrowatch.db")
DOSSIER_PROPRE = os.path.join(DOSSIER_PROJET, "data", "clean")

# Fichiers de prix au format commun (common/schema.md, partie 2) -> table "prix"
FICHIERS_PRIX = {
    "gms_fruits.csv": "Personne 1",
    "gms_legumes.csv": "Personne 2",
    "bio_magasins.csv": "Personne 3",
    "rungis.csv": "Personne 4",
    "gms_viande.csv": "Personne 1",
    "gms_lait_oeufs.csv": "Personne 3",
    "gms_poisson.csv": "Personne 5",
    "grossistes_fruits_legumes.csv": "Personne 4",
    "rungis_viande.csv": "Personne 2",
    "rungis_poisson.csv": "Personne 2",
    "grossistes_oeufs_laitiers_fleurs.csv": "Personne 1",
}
# Fichier des rappels (common/schema.md, partie 3) -> table "rappels"
FICHIER_RAPPELS = "rappels.csv"

COLONNES_PRIX = [
    "date_debut", "code_marche", "marche", "stade", "produit", "variete",
    "provenance", "origine", "bio", "conditionnement", "unite", "taxe",
    "prix_moyen", "prix_min", "prix_max", "prix_ttc_kg", "libelle_brut",
    "source", "date_recuperation",
]
COLONNES_RAPPELS = [
    "date_publication", "categorie", "sous_categorie", "produit", "marque", "motif",
    "risque", "gtin", "lien_fiche", "source", "date_recuperation",
]

SCHEMA = """
CREATE TABLE IF NOT EXISTS prix (
    date_debut        TEXT    NOT NULL,   -- AAAA-MM-JJ
    code_marche       INTEGER NOT NULL,
    marche            TEXT,
    stade             TEXT,               -- Détail GMS, Détail magasins bio, Grossistes
    produit           TEXT,
    variete           TEXT,
    provenance        TEXT,
    origine           TEXT,               -- France, Import, inconnue
    bio               INTEGER,            -- 1 = bio, 0 = conventionnel
    conditionnement   TEXT,
    unite             TEXT,
    taxe              TEXT,               -- TTC ou HT
    prix_moyen        REAL,
    prix_min          REAL,               -- vide si absent, jamais 0
    prix_max          REAL,
    prix_ttc_kg       REAL,               -- vide si l'unité n'est pas le kg
    libelle_brut      TEXT    NOT NULL,
    source            TEXT,
    date_recuperation TEXT,
    PRIMARY KEY (date_debut, code_marche, libelle_brut)
);
CREATE INDEX IF NOT EXISTS idx_prix_produit ON prix (produit, date_debut);
CREATE INDEX IF NOT EXISTS idx_prix_stade ON prix (stade, date_debut);

CREATE TABLE IF NOT EXISTS rappels (
    date_publication  TEXT,
    categorie         TEXT,
    sous_categorie    TEXT,
    produit           TEXT,
    marque            TEXT,
    motif             TEXT,
    risque            TEXT,
    gtin              TEXT,
    lien_fiche        TEXT    NOT NULL,   -- une fiche = un rappel
    source            TEXT,
    date_recuperation TEXT,
    PRIMARY KEY (lien_fiche)
);

-- Trace de chaque chargement : quel fichier, combien de lignes, quand
CREATE TABLE IF NOT EXISTS chargements (
    fichier       TEXT,
    table_cible   TEXT,
    nb_lignes     INTEGER,
    date_charge   TEXT DEFAULT (datetime('now', 'localtime'))
);
"""


def connecter(chemin=CHEMIN_BASE):
    """Ouvre la base (la crée si besoin) avec toutes les tables."""
    dossier = os.path.dirname(chemin)
    if dossier:
        os.makedirs(dossier, exist_ok=True)
    con = sqlite3.connect(chemin)
    con.executescript(SCHEMA)
    return con


def _verifier_colonnes(df, attendues, nom):
    manquantes = [c for c in attendues if c not in df.columns]
    if manquantes:
        raise ValueError(f"{nom} : colonnes manquantes {manquantes} (voir common/schema.md)")
    return df[attendues]


def charger_prix(con, chemin_csv):
    """Ajoute (ou remplace) les lignes d'un CSV propre dans la table prix. Renvoie le nombre de lignes."""
    df = pd.read_csv(chemin_csv, low_memory=False)
    df = _verifier_colonnes(df, COLONNES_PRIX, os.path.basename(chemin_csv)).copy()

    df["date_debut"] = pd.to_datetime(df["date_debut"]).dt.strftime("%Y-%m-%d")
    # bio peut arriver en booléen ou en texte ("True"/"False") selon l'outil qui a écrit le CSV
    df["bio"] = df["bio"].astype(str).str.lower().isin(["true", "1", "vrai"]).astype(int)
    # Un CSV peut contenir deux fois la même ligne : on n'en garde qu'une
    df = df.drop_duplicates(subset=["date_debut", "code_marche", "libelle_brut"], keep="last")
    # Les cases vides restent vides (NULL), jamais 0
    df = df.astype(object).where(df.notna(), None)

    trous = ", ".join("?" * len(COLONNES_PRIX))
    with con:
        con.executemany(f"INSERT OR REPLACE INTO prix ({', '.join(COLONNES_PRIX)}) VALUES ({trous})",
                        df.itertuples(index=False, name=None))
        con.execute("INSERT INTO chargements (fichier, table_cible, nb_lignes) VALUES (?, 'prix', ?)",
                    (os.path.basename(chemin_csv), len(df)))
    return len(df)


def charger_rappels(con, chemin_csv):
    """Ajoute (ou remplace) les rappels d'un CSV propre. Renvoie le nombre de lignes."""
    df = pd.read_csv(chemin_csv, dtype={"gtin": str})
    df = _verifier_colonnes(df, COLONNES_RAPPELS, os.path.basename(chemin_csv)).copy()
    df = df.dropna(subset=["lien_fiche"]).drop_duplicates(subset=["lien_fiche"], keep="last")
    df = df.astype(object).where(df.notna(), None)

    trous = ", ".join("?" * len(COLONNES_RAPPELS))
    with con:
        con.executemany(f"INSERT OR REPLACE INTO rappels ({', '.join(COLONNES_RAPPELS)}) VALUES ({trous})",
                        df.itertuples(index=False, name=None))
        con.execute("INSERT INTO chargements (fichier, table_cible, nb_lignes) VALUES (?, 'rappels', ?)",
                    (os.path.basename(chemin_csv), len(df)))
    return len(df)


def construire_base(chemin=CHEMIN_BASE, dossier=DOSSIER_PROPRE):
    """Charge tous les fichiers propres disponibles dans la base. Renvoie un petit bilan (DataFrame)."""
    con = connecter(chemin)
    bilan = []
    for fichier, qui in FICHIERS_PRIX.items():
        chemin_csv = os.path.join(dossier, fichier)
        if os.path.exists(chemin_csv):
            bilan.append((fichier, qui, "prix", charger_prix(con, chemin_csv)))
        else:
            bilan.append((fichier, qui, "prix", "absent"))
    chemin_rappels = os.path.join(dossier, FICHIER_RAPPELS)
    if os.path.exists(chemin_rappels):
        bilan.append((FICHIER_RAPPELS, "Personne 5", "rappels", charger_rappels(con, chemin_rappels)))
    else:
        bilan.append((FICHIER_RAPPELS, "Personne 5", "rappels", "absent"))
    bilan.append(("(résumé)", "dashboard", "semaines", construire_semaines(con)))
    con.close()
    return pd.DataFrame(bilan, columns=["fichier", "qui", "table", "lignes chargées"])


def construire_semaines(con):
    from common.marches import categorie, ville
    df = pd.read_sql_query(
        "SELECT date_debut, code_marche, stade, produit, bio, unite, taxe, prix_moyen, prix_ttc_kg FROM prix "
        "WHERE prix_moyen IS NOT NULL OR prix_ttc_kg IS NOT NULL", con)
    au_kg = df["prix_ttc_kg"].notna()
    df["prix"] = df["prix_ttc_kg"].where(au_kg, df["prix_moyen"])
    df["unite"] = ("€ " + df["taxe"].fillna("HT") + " / " + df["unite"].fillna("pièce")).where(~au_kg, "€ TTC / kg")
    dates = pd.to_datetime(df["date_debut"])
    df["semaine"] = (dates - pd.to_timedelta(dates.dt.weekday, unit="D")).dt.strftime("%Y-%m-%d")
    df["categorie"] = df["code_marche"].map(categorie)
    df["ville"] = df["code_marche"].map(ville)
    df["circuit"] = df["stade"].map({"Grossistes": "Gros", "Détail GMS": "Supermarché",
                                     "Détail magasins bio": "Magasin bio"})
    semaines = (df.groupby(["semaine", "categorie", "circuit", "ville", "code_marche", "produit", "bio", "unite"],
                           as_index=False)["prix"].median())
    semaines["prix"] = semaines["prix"].round(3)
    with con:
        con.execute("DROP TABLE IF EXISTS semaines")
        semaines.to_sql("semaines", con, index=False)
        con.execute("CREATE INDEX idx_semaines ON semaines (categorie, circuit, produit)")
    return len(semaines)


def lire_prix(produits=None, stade=None, code_marche=None, debut=None, fin=None,
              au_kg=False, chemin=CHEMIN_BASE):
    """Lit la table prix avec quelques filtres simples. Renvoie un DataFrame au format commun.

    produits    : liste de produits, ex. ["pomme", "poire"] (None = tous)
    stade       : "Détail GMS", "Détail magasins bio" ou "Grossistes"
    code_marche : ex. 2503
    debut / fin : "AAAA-MM-JJ" (inclus)
    au_kg       : True pour ne garder que les lignes qui ont un prix_ttc_kg
    """
    if not os.path.exists(chemin):
        raise FileNotFoundError(f"{chemin} n'existe pas : lancez d'abord  python common/base.py")
    conditions, valeurs = [], []
    if produits:
        conditions.append(f"produit IN ({', '.join('?' * len(produits))})")
        valeurs += list(produits)
    if stade:
        conditions.append("stade = ?")
        valeurs.append(stade)
    if code_marche is not None:
        conditions.append("code_marche = ?")
        valeurs.append(int(code_marche))
    if debut:
        conditions.append("date_debut >= ?")
        valeurs.append(debut)
    if fin:
        conditions.append("date_debut <= ?")
        valeurs.append(fin)
    if au_kg:
        conditions.append("prix_ttc_kg IS NOT NULL")
    requete = "SELECT * FROM prix"
    if conditions:
        requete += " WHERE " + " AND ".join(conditions)
    requete += " ORDER BY date_debut, code_marche, libelle_brut"

    con = sqlite3.connect(chemin)
    df = pd.read_sql_query(requete, con, params=valeurs)
    con.close()
    df["date_debut"] = pd.to_datetime(df["date_debut"])
    df["bio"] = df["bio"].astype(bool)
    return df


if __name__ == "__main__":
    print(f"Base : {CHEMIN_BASE}\n")
    print(construire_base().to_string(index=False))
    con = sqlite3.connect(CHEMIN_BASE)
    resume = pd.read_sql_query(
        "SELECT stade, code_marche, COUNT(*) AS lignes, COUNT(DISTINCT date_debut) AS dates, "
        "MIN(date_debut) AS du, MAX(date_debut) AS au FROM prix GROUP BY stade, code_marche", con)
    con.close()
    print("\nContenu de la table prix :")
    print(resume.to_string(index=False) if len(resume) else "(vide)")
