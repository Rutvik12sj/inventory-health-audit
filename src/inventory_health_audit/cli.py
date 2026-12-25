"""Command line interface for inventory-health-audit."""

import argparse
import sys

from .audit import audit_csv, report_to_json, report_to_markdown


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="inventory-health-audit",
        description="Audit inventory health from a CSV of SKUs.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    audit = sub.add_parser("audit", help="Audit a CSV file")
    audit.add_argument("csv_file", help="Path to the CSV file")
    audit.add_argument(
        "--target-days",
        type=float,
        default=60,
        help="Target days of supply for excess calculation (default 60)",
    )
    audit.add_argument(
        "--format",
        choices=["markdown", "json"],
        default="markdown",
        help="Report format (default markdown)",
    )
    audit.add_argument(
        "--output",
        help="Write the report to this file instead of printing it",
    )
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "audit":
        try:
            with open(args.csv_file, newline="", encoding="utf-8") as handle:
                report = audit_csv(handle, target_days=args.target_days)
        except (OSError, ValueError) as error:
            print(f"error: {error}", file=sys.stderr)
            return 1
        text = (
            report_to_json(report)
            if args.format == "json"
            else report_to_markdown(report)
        )
        if args.output:
            with open(args.output, "w", encoding="utf-8") as handle:
                handle.write(text)
                if not text.endswith("\n"):
                    handle.write("\n")
        else:
            print(text)
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
