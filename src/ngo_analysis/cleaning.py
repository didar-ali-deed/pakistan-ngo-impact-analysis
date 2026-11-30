from pathlib import Path

import numpy as np
import pandas as pd

from .common import DATASETS, load_datasets, parse_dates

DISTRICT_ALIASES = {
    "Chitral Upper": "Upper Chitral", "Upper-Chitral": "Upper Chitral",
    "D.G. Khan": "Dera Ghazi Khan", "Dg Khan": "Dera Ghazi Khan", "Ict": "Islamabad",
    "Karachi (East)": "Karachi East", "Karachi-East": "Karachi East", "Khi East": "Karachi East",
    "Karachi-West": "Karachi West", "Khi West": "Karachi West", "Lhr": "Lahore",
    "Muzaffar Abad": "Muzaffarabad", "Peshawer": "Peshawar", "Rwp": "Rawalpindi",
    "Thar Parkar": "Tharparkar", "Tharparker": "Tharparkar",
}


def _title(series: pd.Series) -> pd.Series:
    return series.astype("string").str.replace(r"\s+", " ", regex=True).str.strip().str.title()


def _phone(series: pd.Series) -> pd.Series:
    text = series.astype("string").str.replace(r"\.0$", "", regex=True)
    result = text.str.replace(r"\D", "", regex=True)
    return result.str.replace(r"^92", "0", regex=True).replace("", pd.NA)


def clean(datasets: dict[str, pd.DataFrame], usd_to_pkr: float = 280.0) -> dict[str, pd.DataFrame]:
    """Clean copies of source tables while retaining the original raw CSV files."""
    data = {name: frame.copy() for name, frame in datasets.items()}

    a = data["assistance"]
    for col in ("aid_type", "item_description", "remarks"):
        a[col] = _title(a[col])
    a["delivered_by"] = _title(a["delivered_by"]).str.replace(r"Ngo", "NGO", regex=True)
    a["value"] = pd.to_numeric(a["value"], errors="coerce")
    a.loc[a["value"] < 0, "value"] = np.nan

    d = data["donations"]
    d["amount"] = pd.to_numeric(d["amount"], errors="coerce")
    d.loc[d["amount"] < 0, "amount"] = np.nan
    d["currency"] = d["currency"].astype("string").str.strip().str.upper()
    d["amount_pkr"] = d["amount"] * np.where(d["currency"].eq("USD"), usd_to_pkr, 1.0)
    d["method"] = _title(d["method"]).replace({"Bank": "Bank Transfer", "Mobile_Wallet": "Mobile Wallet"})
    d["reference_no"] = d["reference_no"].astype("string").str.strip().replace("", pd.NA)
    d["remarks"] = _title(d["remarks"])

    donors = data["donors"]
    donors["name"] = _title(donors["name"])
    donors["email"] = donors["email"].astype("string").str.strip().str.lower().replace({"not_an_email": pd.NA, "": pd.NA})
    donors["phone"] = _phone(donors["phone"])
    for col in ("donor_type", "city"):
        donors[col] = _title(donors[col])
    donors["notes"] = _title(donors["notes"]).str.replace(r"Csr", "CSR", regex=True)

    h = data["households"]
    h["gender"] = h["gender"].replace({"M": "Male", "F": "Female", "O": "Others"})
    h["district"] = _title(h["district"]).replace(DISTRICT_ALIASES)
    for col in ("village", "housing_type"):
        h[col] = _title(h[col])
    h["poverty_category"] = _title(h["poverty_category"]).replace({"Ultra_Poor": "Ultra Poor"})
    h["phone"] = _phone(h["phone"])
    for col in ("family_size", "children_count"):
        h[col] = pd.to_numeric(h[col], errors="coerce").astype("Int64")
    h["monthly_income"] = pd.to_numeric(h["monthly_income"], errors="coerce")
    invalid_children = h["children_count"].ge(h["family_size"]).fillna(False)
    h.loc[invalid_children, "children_count"] = pd.NA
    # Keep genuine missingness; do not impute unknown income or children as zero.

    p = data["programs"]
    p["sector"] = p["sector"].astype("string").str.replace(r"\s+", "", regex=True).str.strip().str.title()
    p["budget"] = pd.to_numeric(p["budget"], errors="coerce")
    p["target_households"] = pd.to_numeric(p["target_households"], errors="coerce").astype("Int64")

    parse_dates(data)
    return data


def clean_to_csv(input_dir: Path, output_dir: Path, usd_to_pkr: float = 280.0) -> None:
    datasets = clean(load_datasets(input_dir), usd_to_pkr=usd_to_pkr)
    output_dir.mkdir(parents=True, exist_ok=True)
    for name in DATASETS:
        target = output_dir / f"{name}_cleaned.csv"
        datasets[name].to_csv(target, index=False, date_format="%Y-%m-%d %H:%M:%S")
        print(f"Wrote {target}")
    print(f"\nCleaned datasets written to {output_dir.resolve()}")
