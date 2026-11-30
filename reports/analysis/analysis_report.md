# Pakistan NGO Impact Analysis — Findings

## Executive summary

- The source contains **125,000 registered households** and **900,000 assistance deliveries**. **99.9%** of registered households appear in at least one assistance record.
- The median recorded monthly household income is **PKR 25,600**. Coverage by income-derived poverty category ranges from **99.9%** (Ultra Poor) to **100.0%** (Vulnerable).
- **81.7%** of assistance records are marked verified; the median delivery-to-verification interval is **13 days** where both dates are present.
- **Medical** is the most frequent delivery type at **22.1%** of events. **26 of 42 programs** have recorded reach below their target.
- Donation value totals **PKR 15,540 million equivalent** under the stated conversion assumption.
- The top 10% of donating donors account for **20.0%** of modeled donation value (using the conversion assumption below).

## How to read these results

These figures describe a synthetic portfolio dataset, not real NGO performance or Pakistan population outcomes. Household coverage is based on distinct household IDs with one or more assistance events. Deliveries are not unique beneficiaries. Poverty groups are ordered by median recorded income, which is a descriptive ranking and not an independently validated poverty classification.

Donation amounts are summarized in PKR equivalent with a flat **280 PKR per USD** assumption. It is an illustrative conversion, not historical FX data. Check `tables/donations_by_currency.csv` and replace the assumption for financial reporting. Aid value and program budgets are simulated valuations and plans; comparisons do not establish audited expenditure or causal impact.

## Data quality

`tables/quality_checks.csv` lists identifier duplication, foreign-key integrity, date order, household consistency, and zero transaction amounts in the cleaned inputs. Raw checks found 251 negative donations, 1,680 negative assistance values, 2,950 verification dates before delivery, and 37 invalid donor emails. The raw checks also include zero amounts, missing/duplicate references, and other defects; the cleaner turns negative numeric amounts into missing values. Resolve `REVIEW` items before external use.

## Analysis outputs

- Household equity: `tables/households_by_poverty.csv`, `tables/households_by_district.csv`
- Delivery and verification: `tables/assistance_by_aid_type.csv`
- Fundraising: `tables/donations_by_year.csv`, `tables/donations_by_currency.csv`, `tables/top_20_donors.csv`
- Program reach and financial context: `tables/program_performance.csv`
- Charts: `charts/coverage_by_poverty.png`, `charts/assistance_by_type.png`, `charts/donations_by_year.png`, `charts/district_coverage.png`

## Recommended follow-up

1. Validate household eligibility and the poverty classification rules with program owners.
2. Review districts and poverty groups with comparatively low coverage alongside program availability and targets.
3. Investigate long verification delays and unverified deliveries, using operational context before setting targets.
4. Use dated FX rates and reconciled accounting records for donation and delivery value comparisons.
5. Keep a repeatable data-quality sign-off before publishing dashboard figures.

## Reproducibility

Run `ngo-analysis analyze --input data/cleaned --output reports/analysis --usd-to-pkr 280`. The CSV tables and charts are regenerated from the selected cleaned-data folder.
