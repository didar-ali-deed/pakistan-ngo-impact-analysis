# Pakistan NGO Impact Analysis

A reproducible Python project for profiling, cleaning, and exploring the synthetic Pakistan NGO datasets. The records are generated for educational use and do not describe real beneficiaries, donors, or NGO outcomes.

## Requirements

- Python 3.10 or newer
- The packages listed in `pyproject.toml`

From the project root, create/activate a virtual environment if desired, then install the project:

```powershell
python -m pip install -e .
```

## Data

The five raw CSV files belong in `data/raw/`: `households.csv`, `donors.csv`, `programs.csv`, `donations.csv`, and `assistance.csv`. Raw data is not modified by any command. The included cleaned CSVs in `data/cleaned/` can be regenerated at any time.

## Run the workflow

Run commands from the project root:

```powershell
# Inspect row counts, duplicate keys, missing values, and column profiles
ngo-analysis profile

# Create cleaned CSVs under data/cleaned
ngo-analysis clean

# Create EDA chart PNGs and summaries under reports/eda
ngo-analysis eda

# Create decision-ready analysis tables, four charts, and a findings report
ngo-analysis analyze

# Run the complete workflow from raw CSVs in one command
ngo-analysis all
```

Use `ngo-analysis <command> --help` to change input/output folders. For example:

```powershell
ngo-analysis clean --input data/raw --output data/cleaned --usd-to-pkr 280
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
sql/                PostgreSQL schema and example analysis queries
docs/               Data dictionary and KPI definitions
```

`analyze` generates separate CSV tables for data quality, household coverage by poverty category and district, delivery type and verification, donation trends and currency, program reach, and largest donors. Its Markdown report summarizes the results and documents the conversion assumption and interpretation limits. Raw source checks include negative and zero values, invalid emails, and duplicate donation references.

The SQL files provide an optional PostgreSQL layer. Create tables with `sql/schema.sql`, load the cleaned CSVs in dimension-first order, then run selected queries from `sql/analysis_queries.sql`. The Python workflow remains complete and does not require a database. See [docs/data_dictionary.md](docs/data_dictionary.md) for table grains, KPI definitions, cleaning rules, and limitations.

To run without installing a console command, use `python -m pip install -e .` first, then `ngo-analysis` as above.

## Data caveats

- Every person and transaction is synthetic. CNIC-like values are placeholders, not identity numbers.
- Assistance records are deliveries; one household can receive multiple deliveries.
- Donation amounts may be in PKR or USD. Convert with a date-appropriate FX rate before financial comparisons.
- Program budgets and targets are modeled values and may not reconcile with transaction totals.
