from pathlib import Path

import pandas as pd

from .common import DATASETS, load_datasets


def profile(input_dir: Path, output_dir: Path) -> None:
    """Write table-level and column-level data quality reports as CSV files."""
    datasets = load_datasets(input_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    overview, columns = [], []
    for name in DATASETS:
        df = datasets[name]
        key = f"{name[:-1] if name.endswith('s') else name}_id"
        # Assistance is plural but its key follows the singular table name.
        key = {"assistance": "assistance_id", "donations": "donation_id", "donors": "donor_id",
               "households": "household_id", "programs": "program_id"}[name]
        overview.append({
            "dataset": name, "rows": len(df), "columns": len(df.columns),
            "duplicate_rows": int(df.duplicated().sum()),
            "duplicate_primary_keys": int(df[key].duplicated().sum()) if key in df else None,
            "missing_cells": int(df.isna().to_numpy().sum()),
            "missing_cells_pct": round(float(df.isna().to_numpy().mean() * 100), 3),
            "memory_mb": round(df.memory_usage(deep=True).sum() / 1_000_000, 2),
        })
        for col in df:
            series = df[col]
            columns.append({
                "dataset": name, "column": col, "dtype": str(series.dtype),
                "missing": int(series.isna().sum()),
                "missing_pct": round(float(series.isna().mean() * 100), 3),
                "distinct": int(series.nunique(dropna=True)),
                "example_values": " | ".join(map(str, series.dropna().head(3).tolist())),
            })
    a, dn, h = datasets["assistance"], datasets["donations"], datasets["households"]
    ddates = pd.to_datetime(dn["donation_date"], errors="coerce")
    adates = pd.to_datetime(a["given_date"], errors="coerce")
    vdates = pd.to_datetime(a["verified_date"], errors="coerce")
    children = pd.to_numeric(h["children_count"], errors="coerce")
    family = pd.to_numeric(h["family_size"], errors="coerce")
    amount = pd.to_numeric(dn["amount"], errors="coerce")
    aid_value = pd.to_numeric(a["value"], errors="coerce")
    quality = [
        ("negative_donation_amount", amount.lt(0)),
        ("zero_donation_amount", amount.eq(0)),
        ("negative_assistance_value", aid_value.lt(0)),
        ("zero_assistance_value", aid_value.eq(0)),
        ("children_count_ge_family_size", children.ge(family)),
        ("verification_before_delivery", vdates.lt(adates)),
        ("missing_donation_reference", dn["reference_no"].isna() | dn["reference_no"].astype("string").str.strip().eq("")),
        ("duplicate_nonempty_donation_reference", dn.loc[dn["reference_no"].notna(), "reference_no"].duplicated()),
        ("invalid_donor_email", datasets["donors"]["email"].notna() & ~datasets["donors"]["email"].astype("string").str.match(r"^[^\s@]+@[^\s@]+\.[^\s@]+$", na=False)),
    ]
    quality_rows = [{"check": label, "violations": int(mask.fillna(False).sum()),
                     "status": "PASS" if not mask.fillna(False).any() else "REVIEW"}
                    for label, mask in quality]
    pd.DataFrame(overview).to_csv(output_dir / "dataset_overview.csv", index=False)
    pd.DataFrame(columns).to_csv(output_dir / "column_profile.csv", index=False)
    pd.DataFrame(quality_rows).to_csv(output_dir / "raw_quality_checks.csv", index=False)
    print(pd.DataFrame(overview).to_string(index=False))
    print(f"\nProfile reports written to {output_dir.resolve()}")
