from pathlib import Path

from ngo_analysis.cleaning import clean_to_csv

ROOT = Path(__file__).resolve().parents[1]
clean_to_csv(ROOT / "data" / "raw", ROOT / "data" / "cleaned")
