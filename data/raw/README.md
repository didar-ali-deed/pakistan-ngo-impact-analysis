# Pakistan NGO Data Analysis — Raw Synthetic Dataset

**1,208,042 generated rows in 5 relational CSV files** with deliberately imperfect records for a realistic end-to-end data analytics portfolio.

## Contents

| File | Rows | Grain |
|---|---:|---|
| `households.csv` | 125,000 | One beneficiary household registration |
| `donors.csv` | 8,000 | One donor profile |
| `programs.csv` | 42 | One NGO program |
| `donations.csv` | 175,000 | One donation transaction |
| `assistance.csv` | 900,000 | One assistance delivery transaction |

The Python package and CLI are in `src/ngo_analysis/`. Optional PostgreSQL schema and analysis queries are in `sql/`; setup and commands are documented in the root `README.md`.

## Relationships

- `donations.donor_id` → `donors.donor_id`
- `donations.program_id` → `programs.program_id`
- `assistance.household_id` → `households.household_id`
- `assistance.program_id` → `programs.program_id`

Primary keys are intentionally preserved to allow reliable joins despite other defects. `donations` and `assistance` are different event types; do not directly join both fact tables at transaction grain without preaggregating, or you will multiply rows.

## Business context

Hypothetical multi-sector NGO operations across 2021–2026, covering districts in Punjab, Sindh, Khyber Pakhtunkhwa, Balochistan, Islamabad, Gilgit-Baltistan and Azad Jammu & Kashmir. The generated behavior has district, household income/poverty, sector and aid-type relationships. Program budgets, dates, and targets support performance analyses. Donation amounts are denominated in **PKR or USD**; aid values and budgets are in **PKR**. Aggregate financial performance requires converting USD with an external date-specific FX rate, not simply summing both currency values.

## Intentional quality issues

- Spelling, case, whitespace and abbreviations for district names
- Some missing income, ID, phone and donor email fields
- Inconsistent phone presentation and invalid email/phone values
- Rare children counts exceeding family sizes
- Rare negative/zero donation and assistance amounts and zero quantities
- Missing/duplicated-looking donation receipt reference numbers
- Variation in payment method and delivery team text
- Missing, premature or contradictory verification timestamps

Blank CSV cells mean missing, not a numeric zero; retain the original raw CSVs unchanged.

## Important realism notes

**All people, donors, names and transactions are synthetic.** National coverage, program names, budgets, locations and trends are *plausible simulations*, not authentic NGO facts. Household CNIC-like placeholders start with `00000` and must never be treated as genuine government identity numbers. Use only for practice and illustrative dashboards, not impact reporting or population inference. Transactions are modeled to be broadly plausible, not calibrated to published administrative totals. Budgets and targets represent program plans, not guaranteed reconciled funding/disbursement totals.

## Suggested end-to-end workflow

1. Create a data profiling report: duplicates, nulls, invalid formats and distributions by table.
2. Import CSVs into **raw staging tables**, with flexible string columns; keep raw history intact.
3. Normalize districts using a lookup table; standardize contacts, payment methods, currencies, and date fields.
4. Establish data-quality policies for unusual income, child counts, negative amounts, and verification conflicts.
5. Load cleaned data into the `schema.sql` tables after passing relevant checks.
6. Analyze households by region and poverty category; estimate household-level reach and aid frequency.
7. Analyze donors by retention, recency, contributions, and sector. Analyze donation seasonality.
8. Measure budgets versus disbursement, assistance verification lag, reach against targets, and district coverage.
9. Build Power BI dashboards with 5 dimensions/transaction tables, documented measures and caveats.
10. Publish a project report documenting assumptions, cleansing rules, uncertainty, limitations and recommendations.

## Key caveats

Program-target districts include `All Pakistan` for national programs. Households that receive assistance may have multiple deliveries across years; `COUNT(*)` is **deliveries**, not distinct beneficiaries. No household-member-level table exists, so `family_size` is an estimate of people in assisted households, not a deduplicated verified headcount. This file intentionally has a strict `schema.sql` target that cannot import some of the raw defects as-is.

## Reproduce

The CSV inputs are included with the project. For profiling, cleaning, and repeatable analysis, install from the project root with `python -m pip install -e .` and run `ngo-analysis all`. That workflow preserves this raw folder and writes cleaned files and reports to the configured output paths. The original source generator is not included in this repository.
