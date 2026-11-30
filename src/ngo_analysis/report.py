"""Decision focused tables and narrative report for the NGO analysis."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from .common import load_datasets, parse_dates

PRIMARY_KEYS = {
    "assistance": "assistance_id", "donations": "donation_id", "donors": "donor_id",
    "households": "household_id", "programs": "program_id",
}


def _quality_checks(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    a, dn, dr, h, p = (d[k] for k in ("assistance", "donations", "donors", "households", "programs"))
    checks = {
        "duplicate_assistance_ids": a["assistance_id"].duplicated(),
        "duplicate_donation_ids": dn["donation_id"].duplicated(),
        "duplicate_donor_ids": dr["donor_id"].duplicated(),
        "duplicate_household_ids": h["household_id"].duplicated(),
        "duplicate_program_ids": p["program_id"].duplicated(),
        "assistance_household_orphans": ~a["household_id"].isin(h["household_id"]),
        "assistance_program_orphans": ~a["program_id"].isin(p["program_id"]),
        "donation_donor_orphans": ~dn["donor_id"].isin(dr["donor_id"]),
        "donation_program_orphans": dn["program_id"].notna() & ~dn["program_id"].isin(p["program_id"]),
        "verification_before_delivery": a["verified_date"].lt(a["given_date"]),
        "program_end_before_start": p["end_date"].lt(p["start_date"]),
        "children_ge_family_size": h["children_count"].ge(h["family_size"]),
        "zero_assistance_value": a["value"].eq(0),
        "zero_donation_amount": dn["amount"].eq(0),
    }
    return pd.DataFrame([{"check": name, "violations": int(mask.fillna(False).sum()), "status": "PASS" if not mask.fillna(False).any() else "REVIEW"}
                         for name, mask in checks.items()])


def analyze(input_dir: Path, output_dir: Path, usd_to_pkr: float = 280.0) -> Path:
    """Generate CSV analysis tables, PNG charts, and a Markdown findings report."""
    if usd_to_pkr <= 0:
        raise ValueError("usd_to_pkr must be greater than zero")
    d = load_datasets(input_dir)
    parse_dates(d)
    a, dn, dr, h, p = (d[k] for k in ("assistance", "donations", "donors", "households", "programs"))
    output_dir.mkdir(parents=True, exist_ok=True)
    tables_dir = output_dir / "tables"
    charts_dir = output_dir / "charts"
    tables_dir.mkdir(exist_ok=True)
    charts_dir.mkdir(exist_ok=True)

    # Convert only with a declared flat illustrative rate; retain original currency columns.
    dn["amount_pkr_analysis"] = dn["amount"] * np.where(dn["currency"].astype(str).str.upper().eq("USD"), usd_to_pkr, 1.0)
    reached_ids = set(a["household_id"].dropna())
    h = h.copy()
    h["received_aid"] = h["household_id"].isin(reached_ids)
    h["income_per_person"] = h["monthly_income"] / h["family_size"].replace(0, np.nan)
    a = a.copy()
    h_lookup = h.drop_duplicates("household_id").set_index("household_id")
    a["poverty_category"] = a["household_id"].map(h_lookup["poverty_category"])
    a["district"] = a["household_id"].map(h_lookup["district"])
    a["verification_lag_days"] = (a["verified_date"] - a["given_date"]).dt.days

    overview = pd.DataFrame([{"dataset": name, "rows": len(frame), "columns": len(frame.columns),
                              "missing_cells": int(frame.isna().to_numpy().sum()),
                              "duplicate_rows": int(frame.duplicated().sum())} for name, frame in d.items()])
    checks = _quality_checks(d)
    poverty = (h.groupby("poverty_category", dropna=False)
               .agg(households=("household_id", "nunique"), median_income_pkr=("monthly_income", "median"),
                    coverage_pct=("received_aid", lambda s: s.mean() * 100),
                    mean_family_size=("family_size", "mean"), disability_rate_pct=("has_disability", lambda s: s.mean() * 100))
               .sort_values("median_income_pkr"))
    district = (h.groupby("district", dropna=False)
                .agg(households=("household_id", "nunique"), assisted_households=("received_aid", "sum"),
                     coverage_pct=("received_aid", lambda s: s.mean() * 100), median_income_pkr=("monthly_income", "median"))
                .sort_values("households", ascending=False))
    aid_type = a.groupby("aid_type", dropna=False).agg(events=("assistance_id", "count"),
                 unique_households=("household_id", "nunique"), total_value_pkr=("value", "sum"),
                 mean_value_pkr=("value", "mean"), verified_pct=("is_verified", lambda s: pd.to_numeric(s, errors="coerce").mean() * 100),
                 median_verification_lag_days=("verification_lag_days", "median")).sort_values("events", ascending=False)
    dn["year"] = dn["donation_date"].dt.year
    donations_year = dn.groupby("year", dropna=False).agg(donations=("donation_id", "count"),
                         donors=("donor_id", "nunique"), total_pkr_equivalent=("amount_pkr_analysis", "sum"),
                         median_gift_pkr_equivalent=("amount_pkr_analysis", "median"))
    currency = dn.groupby("currency", dropna=False).agg(donations=("donation_id", "count"),
                      original_amount=("amount", "sum"), median_amount=("amount", "median"))
    program_reach = a.groupby("program_id")["household_id"].nunique().rename("reached_households").to_frame()
    program_metrics = p.drop_duplicates("program_id").set_index("program_id").join(program_reach)
    program_metrics["reached_households"] = program_metrics["reached_households"].fillna(0)
    program_metrics["reach_pct"] = program_metrics["reached_households"] / program_metrics["target_households"].replace(0, np.nan) * 100
    program_metrics["aid_value_pkr"] = a.groupby("program_id")["value"].sum()
    program_metrics["donations_pkr_equivalent"] = dn.groupby("program_id")["amount_pkr_analysis"].sum()
    program_metrics[["aid_value_pkr", "donations_pkr_equivalent"]] = program_metrics[["aid_value_pkr", "donations_pkr_equivalent"]].fillna(0)
    donor_totals = dn.groupby("donor_id")["amount_pkr_analysis"].sum().sort_values(ascending=False)
    top10_share = float(donor_totals.head(max(1, int(np.ceil(len(donor_totals) * .10)))).sum() / donor_totals.sum()) if donor_totals.sum() else np.nan
    leading_aid = aid_type.iloc[0]
    leading_aid_name = str(aid_type.index[0])
    leading_aid_share = leading_aid["events"] / max(1, len(a))
    programs_below_target = int(program_metrics["reach_pct"].lt(100).sum())
    total_donations_pkr = dn["amount_pkr_analysis"].sum()
    raw_quality_path = output_dir.parent / "profile" / "raw_quality_checks.csv"
    raw_quality_note = "Run `ngo-analysis profile` on the raw CSVs for the original-source checks."
    if raw_quality_path.exists():
        raw_quality = pd.read_csv(raw_quality_path).set_index("check")["violations"]
        raw_quality_note = (
            f"Raw checks found {int(raw_quality.get('negative_donation_amount', 0)):,} negative donations, "
            f"{int(raw_quality.get('negative_assistance_value', 0)):,} negative assistance values, "
            f"{int(raw_quality.get('verification_before_delivery', 0)):,} verification dates before delivery, "
            f"and {int(raw_quality.get('invalid_donor_email', 0)):,} invalid donor emails."
        )

    tables = {"dataset_overview": overview, "quality_checks": checks,
              "households_by_poverty": poverty, "households_by_district": district,
              "assistance_by_aid_type": aid_type, "donations_by_year": donations_year,
              "donations_by_currency": currency, "program_performance": program_metrics,
              "top_20_donors": donor_totals.head(20).rename("total_pkr_equivalent").to_frame()}
    for filename, frame in tables.items():
        frame.to_csv(tables_dir / f"{filename}.csv", index=True, index_label="id" if frame.index.name is None else frame.index.name)

    sns.set_theme(style="whitegrid", palette="crest")
    if not poverty.empty:
        fig, ax = plt.subplots(figsize=(9, 5))
        poverty["coverage_pct"].plot(kind="bar", ax=ax, color=sns.color_palette("crest", len(poverty)))
        ax.set(title="Registered household coverage by poverty category", xlabel="Poverty category", ylabel="Households receiving aid (%)")
        ax.tick_params(axis="x", rotation=25); fig.tight_layout(); fig.savefig(charts_dir / "coverage_by_poverty.png", dpi=160); plt.close(fig)
    if not aid_type.empty:
        fig, ax = plt.subplots(figsize=(9, 5))
        aid_type["events"].sort_values().plot(kind="barh", ax=ax)
        ax.set(title="Assistance deliveries by aid type", xlabel="Deliveries", ylabel="Aid type")
        fig.tight_layout(); fig.savefig(charts_dir / "assistance_by_type.png", dpi=160); plt.close(fig)
    if not donations_year.empty:
        fig, ax = plt.subplots(figsize=(9, 5))
        donations_year["total_pkr_equivalent"].dropna().plot(kind="bar", ax=ax, color="#2d7f75")
        ax.set(title="Annual donations (PKR equivalent)", xlabel="Year", ylabel="PKR equivalent")
        fig.tight_layout(); fig.savefig(charts_dir / "donations_by_year.png", dpi=160); plt.close(fig)
    if not district.empty:
        plot_district = district.head(15).sort_values("coverage_pct")
        fig, ax = plt.subplots(figsize=(9, 6))
        plot_district["coverage_pct"].plot(kind="barh", ax=ax, color="#dd9855")
        ax.set(title="Aid coverage in the 15 largest districts", xlabel="Households receiving aid (%)", ylabel="District")
        fig.tight_layout(); fig.savefig(charts_dir / "district_coverage.png", dpi=160); plt.close(fig)

    total_households = h["household_id"].nunique()
    coverage = h["received_aid"].mean()
    total_events = len(a)
    verified = pd.to_numeric(a["is_verified"], errors="coerce").mean()
    median_lag = a["verification_lag_days"].median()
    richest_data = h.dropna(subset=["monthly_income"])
    median_income = richest_data["monthly_income"].median()
    poorest = poverty.index[0] if len(poverty) else "Unavailable"
    least = poverty.index[-1] if len(poverty) else "Unavailable"
    report = f"""# Pakistan NGO Impact Analysis — Findings

## Executive summary

- The source contains **{total_households:,} registered households** and **{total_events:,} assistance deliveries**. **{coverage:.1%}** of registered households appear in at least one assistance record.
- The median recorded monthly household income is **PKR {median_income:,.0f}**. Coverage by income-derived poverty category ranges from **{poverty['coverage_pct'].min():.1f}%** ({poorest}) to **{poverty['coverage_pct'].max():.1f}%** ({least}).
- **{verified:.1%}** of assistance records are marked verified; the median delivery-to-verification interval is **{median_lag:.0f} days** where both dates are present.
- **{leading_aid_name}** is the most frequent delivery type at **{leading_aid_share:.1%}** of events. **{programs_below_target} of {program_metrics['reach_pct'].notna().sum()} programs** have recorded reach below their target.
- Donation value totals **PKR {total_donations_pkr / 1e6:,.0f} million equivalent** under the stated conversion assumption.
- The top 10% of donating donors account for **{top10_share:.1%}** of modeled donation value (using the conversion assumption below).

## How to read these results

These figures describe a synthetic portfolio dataset, not real NGO performance or Pakistan population outcomes. Household coverage is based on distinct household IDs with one or more assistance events. Deliveries are not unique beneficiaries. Poverty groups are ordered by median recorded income, which is a descriptive ranking and not an independently validated poverty classification.

Donation amounts are summarized in PKR equivalent with a flat **{usd_to_pkr:g} PKR per USD** assumption. It is an illustrative conversion, not historical FX data. Check `tables/donations_by_currency.csv` and replace the assumption for financial reporting. Aid value and program budgets are simulated valuations and plans; comparisons do not establish audited expenditure or causal impact.

## Data quality

`tables/quality_checks.csv` lists identifier duplication, foreign-key integrity, date order, household consistency, and zero transaction amounts in the cleaned inputs. {raw_quality_note} The raw checks also include zero amounts, missing/duplicate references, and other defects; the cleaner turns negative numeric amounts into missing values. Resolve `REVIEW` items before external use.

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

Run `ngo-analysis analyze --input data/cleaned --output reports/analysis --usd-to-pkr {usd_to_pkr:g}`. The CSV tables and charts are regenerated from the selected cleaned-data folder.
"""
    report_path = output_dir / "analysis_report.md"
    report_path.write_text(report, encoding="utf-8")
    print(f"Analysis report written to {report_path.resolve()}")
    print(f"Tables and charts written under {output_dir.resolve()}")
    return report_path
