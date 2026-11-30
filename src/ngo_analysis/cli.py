import argparse
from pathlib import Path

from .cleaning import clean_to_csv
from .eda import run_eda
from .profiling import profile
from .report import analyze
from .validation import validate


def main() -> None:
    project_dir = Path.cwd()
    parser = argparse.ArgumentParser(prog="ngo-analysis", description="Pakistan NGO data analysis tools")
    subparsers = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (
        ("profile", "Profile raw CSV data and write quality reports"),
        ("clean", "Clean raw CSV data and write cleaned CSV files"),
        ("eda", "Run exploratory analysis and save tables and charts"),
        ("analyze", "Create decision focused tables, charts, and findings report"),
        ("validate", "Check cleaned data relationships and business rules"),
    ):
        sub = subparsers.add_parser(name, help=help_text)
        sub.add_argument("--input", type=Path, default=project_dir / "data" / ("cleaned" if name in {"eda", "analyze", "validate"} else "raw"))
        sub.add_argument("--output", type=Path, default=project_dir / "reports" / name)
        if name in {"clean", "analyze"}:
            sub.add_argument("--usd-to-pkr", type=float, default=280.0,
                             help="Illustrative conversion rate used for USD donations (default: 280)")
        if name == "validate":
            sub.add_argument("--strict", action="store_true", help="Exit with status 1 if any check needs review")
    all_parser = subparsers.add_parser("all", help="Run raw profiling, cleaning, and full report generation")
    all_parser.add_argument("--raw-input", type=Path, default=project_dir / "data" / "raw")
    all_parser.add_argument("--cleaned-output", type=Path, default=project_dir / "data" / "cleaned")
    all_parser.add_argument("--output", type=Path, default=project_dir / "reports")
    all_parser.add_argument("--usd-to-pkr", type=float, default=280.0)
    args = parser.parse_args()
    if args.command == "profile":
        profile(args.input, args.output)
    elif args.command == "clean":
        clean_to_csv(args.input, args.output, args.usd_to_pkr)
    elif args.command == "all":
        profile(args.raw_input, args.output / "profile")
        clean_to_csv(args.raw_input, args.cleaned_output, args.usd_to_pkr)
        validate(args.cleaned_output, args.output / "validation")
        run_eda(args.cleaned_output, args.output / "eda")
        analyze(args.cleaned_output, args.output / "analysis", args.usd_to_pkr)
    elif args.command == "validate":
        results = validate(args.input, args.output)
        if getattr(args, "strict", False) and results["status"].eq("REVIEW").any():
            raise SystemExit(1)
    elif args.command == "eda":
        run_eda(args.input, args.output)
    else:
        analyze(args.input, args.output, args.usd_to_pkr)


if __name__ == "__main__":
    main()
