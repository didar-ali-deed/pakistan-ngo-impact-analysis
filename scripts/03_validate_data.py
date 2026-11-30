from pathlib import Path

from ngo_analysis.validation import validate

ROOT = Path(__file__).resolve().parents[1]
validate(ROOT / "data" / "cleaned", ROOT / "reports" / "validation")
