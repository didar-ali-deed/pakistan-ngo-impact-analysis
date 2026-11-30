from pathlib import Path

from ngo_analysis.profiling import profile

ROOT = Path(__file__).resolve().parents[1]
profile(ROOT / "data" / "raw", ROOT / "reports" / "profile")
