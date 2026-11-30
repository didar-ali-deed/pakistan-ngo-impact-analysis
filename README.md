# Pakistan NGO Impact Analysis

A reproducible Python project for profiling, cleaning, and exploring synthetic Pakistan NGO datasets. It includes a read-only FastAPI service for the generated reports. The records are educational simulations, not real beneficiaries, donors, or NGO outcomes.

## Requirements

- Python 3.10 or newer
- The packages listed in `pyproject.toml`

From the project root, create and activate a virtual environment, then install the requirements. The requirements file also installs this project in editable mode, which makes the `ngo_analysis` package importable:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

```powershell
python -m pip install -r requirements.txt
```

## Data

The five raw CSV files belong in `data/raw/`: `households.csv`, `donors.csv`, `programs.csv`, `donations.csv`, and `assistance.csv`. Raw data is not modified by any command. The included cleaned CSVs in `data/cleaned/` can be regenerated at any time.

## Run the workflow

Run commands from the project root:

```powershell
# 1. Inspect raw rows, missing values, duplicates, and source defects
python scripts/01_profile_data.py

# 2. Clean the raw CSVs into data/cleaned (raw files remain unchanged)
python scripts/02_clean_data.py

# 3. Validate IDs, relationships, dates, and business rules
python scripts/03_validate_data.py

# 4. Create exploratory charts and summaries
python scripts/04_exploratory_analysis.py

# 5. Create final analysis tables, charts, and findings report
python scripts/05_generate_report.py

# Run the complete workflow from raw CSVs in one command
ngo-analysis all
```

Run scripts 01 through 05 in order when working step by step. Script 02 preserves raw CSVs; script 03 reports problems as `REVIEW` without stopping the workflow. The optional `--strict` flag on `ngo-analysis validate` returns an error exit status when any check needs review.

Use `ngo-analysis <command> --help` to change input/output folders. For example:

```powershell
ngo-analysis clean --input data/raw --output data/cleaned --usd-to-pkr 280
ngo-analysis validate --input data/cleaned
ngo-analysis eda --input data/cleaned --output reports/eda
ngo-analysis analyze --input data/cleaned --output reports/analysis --usd-to-pkr 280
ngo-analysis all --raw-input data/raw --cleaned-output data/cleaned --output reports --usd-to-pkr 280
```

The USD conversion rate is an illustrative parameter, not a historical FX lookup. Set it to a rate suitable for your analysis or avoid aggregating across currencies. The cleaner preserves missing values, flags invalid negative transaction values as missing, normalizes selected text fields, and parses dates. It does not claim the cleaned data is production-ready.

## Project layout

```text
src/ngo_analysis/   Reusable Python package and command-line interface
data/raw/           Original synthetic CSV inputs (unchanged)
data/cleaned/       Cleaned CSV outputs (`*_cleaned.csv`)
reports/profile/    Data quality CSV reports
reports/eda/        Full exploratory analysis charts
reports/analysis/   Analysis tables, charts, and generated findings report
reports/validation/ Validation results for the cleaned data
scripts/            Numbered scripts for each workflow stage
render.yaml         Render FastAPI deployment configuration
sql/                PostgreSQL schema and example analysis queries
docs/               Data dictionary and KPI definitions
```

`analyze` generates separate CSV tables for data quality, household coverage by poverty category and district, delivery type and verification, donation trends and currency, program reach, and largest donors. Its Markdown report summarizes the results and documents the conversion assumption and interpretation limits. Raw source checks include negative and zero values, invalid emails, and duplicate donation references.

The SQL files provide an optional PostgreSQL layer. Create tables with `sql/schema.sql`, load the cleaned CSVs in dimension-first order, then run selected queries from `sql/analysis_queries.sql`. The Python workflow remains complete and does not require a database. See [docs/data_dictionary.md](docs/data_dictionary.md) for table grains, KPI definitions, cleaning rules, and limitations.

The numbered scripts work from the project root after the requirements installation. The equivalent package commands are available through `ngo-analysis` or `python -m ngo_analysis.cli`.

## Deploy the FastAPI service on Render

The API serves the generated report and aggregate tables committed under `reports/analysis/`; it does not need the large raw CSVs at runtime and does not rerun the analysis on each request. GitHub Pages cannot run the Python API; use a web service host such as Render.

1. Push the project to GitHub and connect your GitHub account to Render, granting access to this repository.
2. In Render, choose **New → Blueprint**, select this repository and the `main` branch, then apply the settings from `render.yaml`.
3. Wait for the deploy to finish and open the service URL shown in Render.
4. Check `/health`, `/docs`, `/api/summary`, and `/api/tables` on that URL.

The deployment descriptor uses Render's free web service plan. Free services can spin down when idle and take time to wake on the next request. The service URL is public; the API returns aggregate tables and generated charts, not raw record rows. Render can deploy a private GitHub repository after you connect and authorize it. See [Render's FastAPI deployment guide](https://render.com/docs/deploy-fastapi) and [Render Blueprints](https://render.com/docs/blueprint-spec).

## Data caveats

- Every person and transaction is synthetic. CNIC-like values are placeholders, not identity numbers.
- Assistance records are deliveries; one household can receive multiple deliveries.
- Donation amounts may be in PKR or USD. Convert with a date-appropriate FX rate before financial comparisons.
- Program budgets and targets are modeled values and may not reconcile with transaction totals.
# cfpb-consumer-complaint-analysis
