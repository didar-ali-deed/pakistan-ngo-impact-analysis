from pathlib import Path

from ngo_analysis.eda import run_eda

ROOT = Path(__file__).resolve().parents[1]
run_eda(ROOT / "data" / "cleaned", ROOT / "reports" / "eda")
