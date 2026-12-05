# Nutrition Data Pipeline

A reproducible, standard-library Python and SQLite ETL prototype for mass-based dietary intake records. It demonstrates food composition joins, unit normalisation, nutrient scaling, row-level validation, relational storage, quality logging and reproducible exports.

**Synthetic data only.** The food nutrient values and intake records are fictional, not validated composition data or actual dietary observations. Do not use this prototype for individual counselling, clinical decisions or nutritional adequacy assessment.

## Quick start

Python 3.11+; no third-party packages needed. From the repository root:

```bash
python generate_data.py
python -m unittest discover -s tests -v
python pipeline.py --foods data/foods.csv --intakes data/intakes.csv --out reports
```

Open `reports/index.html`. The generated database is `reports/nutrition.sqlite`. Choose a fresh output directory for subsequent runs; the pipeline refuses to overwrite an existing database. The included `docs/index.html` is a static demonstration (enable GitHub Pages from `main` → `/docs`).

## Pipeline architecture

```mermaid
flowchart LR
 A[Food composition CSV] --> C[Validate reference table]
 B[Intake CSV] --> D[Validate intake rows]
 C --> D
 D --> E[Convert mass to grams]
 D --> F[Rejection log]
 E --> G[Calculate nutrients]
 G --> H[SQLite tables and views]
 H --> I[Daily and food group CSV reports]
 H --> J[HTML and JSON quality report]
 F --> J
```

## Input schema

`data/foods.csv`: `food_id`, `food_name`, `food_group`, `energy_kcal`, `protein_g`, `fiber_g`, `iron_mg`, `calcium_mg`. Nutrients per 100 g edible portion, as described by the fictional record. Unique food IDs, nonempty labels, finite nonnegative values required. Invalid composition tables fail the run.

`data/intakes.csv`: `record_id`, `person_id`, `date` (YYYY-MM-DD), `meal` (Breakfast/Lunch/Dinner/Snack), `food_id`, `amount`, `unit` (g/kg/mg). Grams must be positive and at most 10,000 per record; this is a configurable-in-code demonstration safeguard, not a clinical limit. Volume units are deliberately rejected rather than guessed. First accepted record for an ID wins; rejected rows do not reserve IDs. One primary rejection reason is stored per excluded row, with data-row number, not raw values.

For each nutrient, amount = grams × composition per 100 g / 100. Example: a fictional food with 8 g protein per 100 g contributes 12 g for 150 g. Values are aggregated in SQLite by observed person-day and food group, with six decimal places for export stability. Not all person-days need represent complete intake. Rejected records are not included in totals; missing values are not imputed.

## Demo results

| Indicator | Count |
|---|---:|
| Fictional food composition records | 10 |
| Fictional persons | 100 |
| Input intake records | 1,805 |
| Accepted | 1,800 |
| Rejected | 5 |
| Observed person-days | 300 |

The five deliberate failures are duplicate ID, unknown food, invalid amount, unsupported unit and invalid date. No findings are representative of actual diets. The fixed-seed generator reproduces the input CSVs.

## Outputs and tests

- `nutrition.sqlite`: normalised food and intake tables, foreign key constraints, daily and food group views.
- `daily_totals.csv`, `food_groups.csv`: sums over accepted records only.
- `rejects.csv`: source data-row numbers and rejection reasons.
- `summary.json`: row counts, reason counts and SHA-256 input fingerprints.
- `index.html`: standalone summary with links to CSV and JSON outputs.

Twelve unit tests cover conversion, nutrient scaling, rejection rules, uniqueness, input validation, reconciliation, database integrity and reproducible exports. CI is configured for Python 3.11–3.13; remote status is pending until workflows run.

## Limitations and responsible use

This is a batch prototype, not a production ETL system. No external API, food matching, recipe/yield or retention factors, density conversions, usual-intake modelling, dietary requirements or clinical interpretation. Food nutrient data are fictional, not sourced from a real database. Real data require consent, governance, validated food composition tables, unit verification, secure storage and independent review. Do not publish real input data, databases or person-day reports. AI coding assistance was used; review and understand the implementation before extending it. License: MIT if added at repository creation.
