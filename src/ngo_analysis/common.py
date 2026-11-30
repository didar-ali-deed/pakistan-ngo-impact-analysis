from pathlib import Path

import pandas as pd

DATASETS = ("assistance", "donations", "donors", "households", "programs")
DATE_COLUMNS = {
    "assistance": ("given_date", "verified_date", "created_at"),
    "donations": ("donation_date", "created_at"),
    "donors": ("joined_date", "created_at"),
    "households": ("registered_date", "created_at"),
    "programs": ("start_date", "end_date", "created_at"),
}


def load_datasets(directory: Path) -> dict[str, pd.DataFrame]:
    """Read the five dataset CSVs from a raw or cleaned data directory."""
    result = {}
    missing = []
    for name in DATASETS:
        path = directory / f"{name}.csv"
        if not path.is_file() and (directory / f"{name}_cleaned.csv").is_file():
            path = directory / f"{name}_cleaned.csv"
        if not path.is_file():
            missing.append(str(path))
            continue
        result[name] = pd.read_csv(path, low_memory=False)
    if missing:
        raise FileNotFoundError("Missing dataset CSV file(s):\n" + "\n".join(missing))
    return result


def parse_dates(datasets: dict[str, pd.DataFrame]) -> None:
    for name, columns in DATE_COLUMNS.items():
        for column in columns:
            if column in datasets[name]:
                datasets[name][column] = pd.to_datetime(datasets[name][column], errors="coerce")
