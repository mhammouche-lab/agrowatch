"""Construire l'historique Rungis et contrôler la couverture du mercredi."""

import argparse
from datetime import date, timedelta
from pathlib import Path
from urllib.robotparser import RobotFileParser

import pandas as pd

from common import scraper_rnm as rnm
from common.nettoyage import nettoyer

RACINE = Path(__file__).resolve().parents[1]
MARCHE = 123
CLE = ["date_debut", "code_marche", "libelle_brut"]
PRODUITS = ("tomate", "pomme de terre", "oignon", "carotte", "courgette",
            "poireau", "pomme", "poire", "clémentine", "fraise")


def dates_cibles(debut, fin, etude):
    """Étude : tous les jours ouvrés ; historique : un mercredi par semaine."""
    return [jour for n in range((fin - debut).days + 1)
            if (jour := debut + timedelta(days=n)).weekday() in (range(5) if etude else {2})]


def archives_exactes(cache):
    """Indexe une seule fois les réponses officielles du pilote par date affichée."""
    archives = {}
    for fichier in sorted(cache.glob(f"pilote_*/{MARCHE}.html")):
        texte = fichier.read_text(encoding="utf-8-sig")
        lignes = rnm.lire_page(texte, MARCHE)
        dates = {ligne["date_debut"] for ligne in lignes}
        if len(dates) == 1 and None not in dates:
            archives[date.fromisoformat(dates.pop())] = (
                texte, "archive pilote", fichier.parent.name.split("_")[1]
            )
    return archives


def lire_html(jour, cache, archives, en_ligne):
    """Réutilise le cache du socle ou la réponse officielle capturée en semaine 1."""
    cle = jour.strftime("%d-%m-%y")
    fichier_commun = cache / f"{MARCHE}_{cle}.html"
    if fichier_commun.is_file():
        recuperee = date.fromtimestamp(fichier_commun.stat().st_mtime).isoformat()
        return fichier_commun.read_text(encoding="utf-8-sig"), "cache commun (date fichier)", recuperee
    if jour in archives:
        return archives[jour]
    if en_ligne:
        return rnm.telecharger_page(MARCHE, cle), "RNM en ligne", date.today().isoformat()
    return None, "absent du cache", None


def collecter(jours, charger):
    observations, couverture = [], []
    for jour in jours:
        html, mode, recuperee = charger(jour)
        lignes = rnm.lire_page(html, MARCHE) if html else []
        dates = {ligne["date_debut"] for ligne in lignes}
        date_affichee = next(iter(dates)) if len(dates) == 1 else None
        valide = bool(lignes) and dates == {jour.isoformat()} and all(
            ligne["taxe"] == "HT" and ligne["unite_page"] == "kg"
            and "rungis" in ligne["marche"].casefold()
            for ligne in lignes
        )
        statut = ("exact" if valide else "absent" if html is None
                  else "date différente" if date_affichee and date_affichee != jour.isoformat()
                  else "page inexploitable")
        couverture.append((jour.isoformat(), date_affichee, statut, mode, len(lignes) if valide else 0))
        if valide:
            observations.extend(dict(ligne, date_demandee=jour.strftime("%d-%m-%y"),
                                     date_recuperation=recuperee)
                                for ligne in lignes)
    brut = pd.DataFrame(observations, columns=rnm.COLONNES).drop_duplicates(CLE)
    return brut, pd.DataFrame(couverture, columns=[
        "date_demandee", "date_affichee", "statut", "origine_html", "cotations",
    ])


def etudier(propre, couverture):
    """Comparer le mercredi à la médiane des autres jours, par libellé identique."""
    eligible = propre.loc[
        propre["produit"].isin(PRODUITS) & propre["prix_ttc_kg"].gt(0)
        & propre["unite"].eq("kg") & propre["origine"].isin(["France", "Import"])
    ]
    series = ["produit", "origine", "bio", "libelle_brut"]
    cles = ["semaine", *series]
    dense = eligible.assign(semaine=eligible["date_debut"].dt.to_period("W-SUN").dt.start_time)
    semaines = pd.to_datetime(couverture.loc[couverture["statut"].eq("exact"), "date_demandee"])
    jours = semaines.dt.to_period("W-SUN").dt.start_time.value_counts()
    est_mercredi = dense["date_debut"].dt.dayofweek.eq(2)
    reference = (dense.loc[~est_mercredi].groupby(cles)["prix_ttc_kg"]
                 .agg(autres_jours_cotes="size", mediane_observee="median").reset_index())
    mercredi = dense.loc[est_mercredi, cles + ["prix_ttc_kg"]]
    bilan = reference.merge(mercredi, on=cles, how="outer", validate="one_to_one")
    bilan["autres_jours_cotes"] = bilan["autres_jours_cotes"].fillna(0).astype(int)
    bilan["jours_marche_observes"] = bilan["semaine"].map(jours)
    bilan["evaluables"] = bilan["jours_marche_observes"].ge(4) & bilan["autres_jours_cotes"].ge(3)
    bilan["ecart_absolu_pct"] = (
        (bilan["prix_ttc_kg"] / bilan["mediane_observee"] - 1).abs() * 100
    ).where(bilan["evaluables"]).round(2)
    return bilan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--debut", type=date.fromisoformat, default=date(2026, 11, 9))
    parser.add_argument("--fin", type=date.fromisoformat, default=date(2026, 11, 27))
    parser.add_argument("--en-ligne", action="store_true", help="Autorise les seuls téléchargements manquants.")
    parser.add_argument("--historique", action="store_true", help="Assemble le cache pour les mercredis ciblés.")
    parser.add_argument("--finaliser", action="store_true", help="Produit rungis.csv après contrôle complet du cache.")
    args = parser.parse_args()
    dates = dates_cibles(args.debut, args.fin, not args.historique)
    if not dates or args.fin > date.today():
        parser.error("plage vide ou date dans le futur")
    if not args.historique and not (10 <= len(dates) <= 15 and dates[0].weekday() == 0
                                   and dates[-1].weekday() == 4):
        parser.error("étude : choisir deux ou trois semaines ouvrées entières (lundi à vendredi)")
    if args.en_ligne and not rnm.CONTACT:
        parser.error("renseigner AGROWATCH_CONTACT avec l’adresse approuvée par le groupe")
    if args.finaliser and (not args.historique or args.debut > date(2015, 1, 7)
                           or args.fin < date.today() - timedelta(days=14)):
        parser.error("--finaliser exige un historique depuis 2015 jusqu’aux semaines récentes")
    if args.historique and args.en_ligne:
        parser.error("historique complet en ligne réservé à une décision après l’étude de couverture")
    if args.en_ligne:
        robots = rnm.session.get("https://rnm.franceagrimer.fr/robots.txt", timeout=30)
        robots.raise_for_status()
        regles = RobotFileParser()
        regles.parse(robots.text.splitlines())
        if not robots.text.lstrip().lower().startswith("user-agent:") or not regles.can_fetch(rnm.USER_AGENT, rnm.URL_PRIX):
            parser.error("robots.txt incompatible ou non vérifiable, collecte interrompue")
        rnm.time.sleep(rnm.PAUSE_SECONDES)

    cache = RACINE / "data" / "cache_html"
    rnm.DOSSIER_CACHE = str(cache)

    archives = archives_exactes(cache)
    brut, couverture = collecter(dates, lambda jour: lire_html(jour, cache, archives, args.en_ligne))
    propre = nettoyer(brut) if not brut.empty else None
    complet = couverture["statut"].eq("exact").all()
    phase = "historique" if args.historique else "etude"
    dossier_clean, dossier_raw = RACINE / "data/clean", RACINE / "data/raw"
    for dossier in (dossier_clean, dossier_raw):
        dossier.mkdir(parents=True, exist_ok=True)
    tag = f"{phase}_{args.debut}_{args.fin}"
    couverture.to_csv(dossier_clean / f"rungis_couverture_{tag}.csv", index=False)
    if propre is not None:
        nom = "rungis" if args.finaliser and complet else f"rungis_{tag}"
        brut.to_csv(dossier_raw / f"{nom}.csv", index=False)
        propre.to_csv(dossier_clean / f"{nom}.csv", index=False)
        if not args.historique:
            bilan = etudier(propre, couverture)
            bilan.to_csv(dossier_clean / f"rungis_representativite_{tag}.csv", index=False)
            print(f"Séries-semaines évaluables : {bilan['evaluables'].sum()}/{len(bilan)}")
    exacts = couverture["statut"].eq("exact").sum()
    print(f"Dates exactes : {exacts}/{len(couverture)} | cotations brutes uniques : {len(brut)}")
    if args.finaliser and not complet:
        parser.exit(2, "Couverture incomplète : rungis.csv n’a pas été modifié.\n")


if __name__ == "__main__":
    main()
