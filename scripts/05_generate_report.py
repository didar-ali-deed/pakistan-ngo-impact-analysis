from pathlib import Path

from ngo_analysis.report import analyze

ROOT = Path(__file__).resolve().parents[1]
analyze(ROOT / "data" / "cleaned", ROOT / "reports" / "analysis")
