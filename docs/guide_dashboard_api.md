# Personne 5 : full dashboard + API, step by step

This folder adds two things to the team repo `agrowatch`:

1. **The full dashboard** (Streamlit): every page in one app, plus a new page **"Les 3 réponses"** that answers the three project questions.
2. **The API** (FastAPI): the same data and the same calculations, as JSON, at addresses like `http://127.0.0.1:8000/ecart`.

Both use the **same calculation file** (`api/calculs.py`), so the numbers in the dashboard, the API and the slides are always identical.

Sources to cite: **FranceAgriMer - RNM** (rnm.franceagrimer.fr) for prices, **RappelConso V2, DGCCRF** (Licence Ouverte 2.0) for recalls.

---

## What is in this folder, and where it goes in the repo

Copy each file to the **same path** inside your `agrowatch` folder.

| File | New or changed | What it does |
|---|---|---|
| `api/__init__.py` | new | Tells Python that `api/` is a package (one comment line) |
| `api/calculs.py` | new | All the calculations: gap wholesale → shelf, best months, "buy now?", recalls |
| `api/main.py` | new | The API: 12 addresses that return JSON |
| `dashboard/app.py` | changed | Assembles all pages with a menu on the left |
| `dashboard/page_reponses.py` | new | Page "Les 3 réponses" |
| `dashboard/page_rappels.py` | changed | Recalls page, now in the team style (`dashboard/theme.py`) with a search box |
| `scripts/api_rappels.py` | changed | Now writes the columns of `common/schema.md` (part 3), so `common/base.py` can load the recalls |
| `tests/test_api.py` | new | Checks the API with fake data (no internet needed) |
| `requirements.txt` | changed | Adds `fastapi`, `uvicorn`, `httpx` |

`scripts/import_rappels.py` and `scripts/scraper_rappels.py` are the older versions; you don't need them any more (`api_rappels.py` is the one to use).

The team rule "everyone only edits their own files" is respected: these are all files of Personne 5. Nothing in `common/` was changed.

---

## Step 1: install the libraries (once)

Open **Terminal**, go into the project folder and install:

```
cd path/to/agrowatch
python3 -m pip install -r requirements.txt
```

(`cd` = "go into this folder". You can type `cd ` then drag the `agrowatch` folder onto the Terminal window.)

## Step 2: check that everything works (30 seconds, no internet)

```
python3 tests/test_commun.py
python3 tests/test_api.py
```

You should see `Tous les tests passent.` and `Tous les tests de l'API passent.`
The second test builds fake prices in a temporary folder: it never touches your real data.

## Step 3: get the data

```
python3 scripts/api_rappels.py
python3 common/base.py
```

1. The first command downloads the recalls (fruits and vegetables) from the official API into `data/clean/rappels.csv`.
2. The second one puts **every** clean CSV that is in `data/clean/` into the shared database `data/agrowatch.db`: the teammates' `gms_fruits.csv`, `gms_legumes.csv`, `bio_magasins.csv`, `rungis.csv`, and your `rappels.csv`. Ask your teammates for their CSV files (shared school folder), put them in `data/clean/`, and run `python3 common/base.py` again each time a new file arrives.

What each question needs:

| Question | Files needed in `data/clean/` |
|---|---|
| 1. Gap wholesale → shelf | `rungis.csv` (Personne 4) **and** `gms_fruits.csv` / `gms_legumes.csv` |
| 2. When to buy | `gms_fruits.csv` / `gms_legumes.csv`, with at least 3 full years |
| 3. Official recalls | `rappels.csv` (you) |

If a file is missing, the page says so politely instead of crashing.

## Step 4: open the dashboard

```
streamlit run dashboard/app.py
```

Your browser opens. The menu on the left:

- **Accueil**: what the project is, and a table of which data is loaded.
- **Les 3 réponses**: the answers. (1) How many times more expensive on the shelf than at Rungis, per product, and a chart over time. (2) A buying calendar (green = cheaper month) and "should I buy now?" for one product. (3) The 5 latest recalls with the link to the official sheet.
- **Prix des fruits**: Personne 1's page (already in the repo).
- **Prix des légumes**, **Mon panier**: Personne 2's and 4's pages. They show "à venir" until the files `dashboard/page_prix_legumes.py` and `dashboard/page_panier.py` exist; then they appear **by themselves**, nothing to change.
- **Rappels**: your page, with year filter and search.

Press `Ctrl+C` in Terminal to stop it.

## Step 5: start the API

In a **second** Terminal window (the dashboard can keep running in the first one), from the `agrowatch` folder:

```
uvicorn api.main:app --reload
```

Then open **http://127.0.0.1:8000/docs** in your browser. This page lists every address. To try one: click it, click **Try it out**, fill in a field if you want (e.g. `produits` = `tomate,carotte`), click **Execute**. The answer appears below.

| Address | Answers |
|---|---|
| `/` | Presentation and sources |
| `/etat` | Which data is loaded |
| `/produits` | List of products and where they have prices (shelf, wholesale, organic) |
| `/prix` | Raw prices per kg, with filters (product, stage, dates, organic, origin) |
| `/prix/hebdo` | One price per week (median), for charts |
| `/prix/derniers` | Latest known price of each product |
| `/ecart` | **Question 1**: wholesale vs shelf price, week by week |
| `/ecart/resume` | **Question 1**: average gap per product (€, %, coefficient) |
| `/saisonnalite` | **Question 2**: price index per month + cheapest months |
| `/quand-acheter/tomate` | **Question 2**: current price vs usual, verdict, best months |
| `/rappels?texte=salade` | **Question 3**: recalls list with search and official link |
| `/rappels/stats` | **Question 3**: totals, per month, top reasons and risks |

You can also open an address directly, for example http://127.0.0.1:8000/quand-acheter/fraise. `Ctrl+C` stops the API.

---

## New features (December 6)

What was added, and where it lives:

| Feature | Where | File |
|---|---|---|
| 7 clean risk types (`type_risque`) and product families (`famille`) | everywhere | `api/categories.py` |
| Week 2 deliverable: write these columns into `data/clean/rappels.csv` | terminal | `scripts/normaliser_rappels.py` |
| "Ce que disent les rappels": key numbers computed from the data | Accueil | `api/calculs.py` (`faits_rappels`) |
| "Par où commencer ?" cards linking to each question and the simulator | Accueil | `dashboard/app.py` |
| "Les bons plans du mois" (only once price data is loaded) | Accueil | `dashboard/app.py` |
| Period slider (two handles), trend chart with a smoothing slider (count or %) | Rappels | `dashboard/page_rappels.py` |
| Clickable bar charts (risk type, product family) that filter the recall list | Rappels | `dashboard/page_rappels.py` |
| Compare two periods (which risks grew or shrank, in percentage points) | Rappels | `dashboard/page_rappels.py` |
| Shopping-list check, recall cards with official photo, CSV download | Rappels | `dashboard/page_rappels.py`, `dashboard/composants.py` |
| Simulator: wholesale price and markup sliders, waterfall, real weeks scatter, cost by month | Simulateur | `dashboard/page_simulateur.py` |
| Modern look: neutral background, white cards with soft shadows, slim sidebar, top bar with search, motif banner with an info card, underlined tabs, pastel pills (CSS layer on top of the team theme) | all pages | `dashboard/habillage.py` |
| API: `/rappels/faits`, `type_risque` filter on `/rappels`, types and families in `/rappels/stats` | API | `api/main.py` |

Run, from the project folder:

```bash
.venv/bin/python scripts/normaliser_rappels.py   # adds type_risque + famille to the CSV
.venv/bin/python tests/test_categories.py        # should print "Tous les tests des catégories passent."
.venv/bin/streamlit run dashboard/app.py
```

The categories are keyword rules, so a few products land in the wrong family. To fix one, add a
keyword to the right list in `api/categories.py` and run the normalise script again.
`dashboard/theme.py`, `.streamlit/config.toml` and `common/` were not modified.

## How the numbers are calculated (for the slides)

- **Gap wholesale → shelf**: for each product and each week, the median price at Rungis (converted from HT to TTC × 1.055 by `nettoyer()`) is compared with the median shelf price in supermarkets. Conventional only, prices per kg only. Rungis is daily and supermarkets weekly, so both are matched on the **Monday of the week**. "Coefficient × 2.0" = twice as expensive on the shelf. **Always say: this gap is not the shop's margin** (transport, losses, wages).
- **Best months**: same method as Personne 1's notebook: each weekly price ÷ that year's average × 100, averaged per month over full years (≥ 45 weeks), and a month counts only if it has data in at least 3 years.
- **"Buy now?"**: latest price vs median price at the same period (± 2 weeks) over the 3 previous years. ≥ 5 % cheaper = good time, ≥ 5 % more expensive = wait.

## Things to settle with the team

- `scripts/api_rappels.py` now writes the column names of `common/schema.md` part 3 (`risque` instead of `risques`, plus `categorie`, `gtin`, `source`, `date_recuperation`). Run it again once so your `rappels.csv` has the new columns, otherwise `common/base.py` refuses it.
- When you merge into `main` (together, in class, per the README), add `fastapi`, `uvicorn` and `httpx` to the team `requirements.txt`.
- Pricco (INRAE) is still not used: waiting for INRAE's answer.
