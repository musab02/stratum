"""CLI: python -m stratum profile|clean|demo"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from stratum.models import CleansingOptions, ExportFormat
from stratum.pipeline import run_pipeline
from stratum.profiler import profile_dataframe
from stratum.connectors.files import load_dataset


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="stratum", description="Stratum data cleansing CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_profile = sub.add_parser("profile", help="Profile a dataset without cleansing")
    p_profile.add_argument("source", type=Path)
    p_profile.add_argument("--json", action="store_true", help="Print JSON profile")

    p_clean = sub.add_parser("clean", help="Profile, cleanse, and export a dataset")
    p_clean.add_argument("source", type=Path)
    p_clean.add_argument("-o", "--output", type=Path, required=True)
    p_clean.add_argument("--no-dedupe", action="store_true")

    sub.add_parser("demo", help="Run demo pipeline on sample messy CRM export")

    args = parser.parse_args(argv)

    if args.command == "profile":
        df = load_dataset(args.source)
        profile = profile_dataframe(df, source_path=str(args.source))
        if args.json:
            print(json.dumps(profile.model_dump(), indent=2))
        else:
            _print_profile(profile)
        return 0

    if args.command == "clean":
        options = CleansingOptions(dedupe=not args.no_dedupe)
        result = run_pipeline(args.source, args.output, options=options)
        if result.status.value == "failed":
            print(f"Pipeline failed: {result.error}", file=sys.stderr)
            return 1
        print(json.dumps(result.model_dump(mode="json"), indent=2))
        return 0

    if args.command == "demo":
        demo_source = Path(__file__).resolve().parent.parent / "demo" / "messy_crm_export.csv"
        out = Path("stratum_demo_output")
        result = run_pipeline(demo_source, out)
        print(f"Demo complete. Quality: {result.profile.overall_quality_score if result.profile else 'n/a'}")
        print(json.dumps(result.model_dump(mode="json"), indent=2))
        return 0 if result.status.value == "complete" else 1

    return 1


def _print_profile(profile) -> None:
    print(f"Source: {profile.source_path}")
    print(f"Rows: {profile.row_count:,}  Columns: {profile.column_count}")
    print(f"Quality score: {profile.overall_quality_score}/100")
    print(f"Duplicate rate: {profile.duplicate_row_rate:.1%}")
    print("\nRecommendations:")
    for rec in profile.recommendations:
        print(f"  • {rec}")
    print("\nColumns:")
    for col in profile.columns:
        issues = f" [{', '.join(col.issues)}]" if col.issues else ""
        print(f"  - {col.name}: {col.inferred_type}, null={col.null_rate:.1%}{issues}")


if __name__ == "__main__":
    raise SystemExit(main())
