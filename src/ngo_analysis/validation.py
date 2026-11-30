"""Relational and business-rule checks for cleaned NGO data."""
from pathlib import Path

import pandas as pd

from .common import load_datasets, parse_dates


def validate(input_dir: Path, output_dir: Path) -> pd.DataFrame:
    """Write validation checks and return them; REVIEW rows are reported, not hidden."""
    data = load_datasets(input_dir)
    parse_dates(data)
    a, dn, dr, h, p = (data[k] for k in ("assistance", "donations", "donors", "households", "programs"))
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
        "children_count_ge_family_size": pd.to_numeric(h["children_count"], errors="coerce").ge(
            pd.to_numeric(h["family_size"], errors="coerce")),
        "zero_assistance_value": pd.to_numeric(a["value"], errors="coerce").eq(0),
        "zero_donation_amount": pd.to_numeric(dn["amount"], errors="coerce").eq(0),
    }
    result = pd.DataFrame([
        {"check": name, "violations": int(mask.fillna(False).sum()),
         "status": "PASS" if not mask.fillna(False).any() else "REVIEW"}
        for name, mask in checks.items()
    ])
    output_dir.mkdir(parents=True, exist_ok=True)
    result.to_csv(output_dir / "validation_checks.csv", index=False)
    print(result.to_string(index=False))
    print(f"\nValidation results written to {(output_dir / 'validation_checks.csv').resolve()}")
    return result
