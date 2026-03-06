#!/usr/bin/env python3
"""Report the discrete D5 error-rate classes from a completed summary CSV.

For the completed D5 coarse run, every configuration was simulated with the same
number of samples (`100000`). That makes the plotted logical error rate

    p_logical = errors / 100000

so every distinct plateau on the chart is exactly one integer `errors` class.
This script computes those classes, prints a readable table, and can optionally
write the table to CSV.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from build_d5_class_shortlist import (
    DEFAULT_SUMMARY,
    EXPECTED_SAMPLES,
    build_class_table,
    load_summary,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Analyze the discrete logical-error-rate classes in a completed D5 "
            "Monte Carlo summary."
        )
    )
    parser.add_argument(
        "--summary-csv",
        default=str(DEFAULT_SUMMARY),
        help="Summary CSV from the completed coarse run.",
    )
    parser.add_argument(
        "--output-csv",
        default="",
        help="Optional CSV path for the computed class table.",
    )
    return parser.parse_args()


def find_missing_classes(class_table: pd.DataFrame) -> list[int]:
    if class_table.empty:
        return []
    upper = int(class_table["errors"].max())
    present = set(class_table["errors"].astype(int))
    return [err_class for err_class in range(upper + 1) if err_class not in present]


def print_report(class_table: pd.DataFrame, total_rows: int) -> None:
    num_classes = len(class_table)
    min_class = int(class_table["errors"].min()) if num_classes else 0
    max_class = int(class_table["errors"].max()) if num_classes else 0
    missing = find_missing_classes(class_table)

    print("Class definition:")
    print("  Same chart plateau = same logical error rate = same integer errors count")
    print(f"  because all rows use samples={EXPECTED_SAMPLES} in the coarse run.")
    print("")
    print(f"Configs analyzed: {total_rows}")
    print(f"Classes found: {num_classes}")
    print(f"Error range: {min_class}..{max_class}")
    if missing:
        print(f"Missing intermediate classes: {missing}")
    else:
        print("Missing intermediate classes: none")
    print("")
    print("Class table:")
    print(class_table.to_string(index=False))


def main() -> int:
    args = parse_args()
    summary = load_summary(Path(args.summary_csv))
    class_table = build_class_table(summary)

    print_report(class_table, total_rows=len(summary))

    if args.output_csv:
        output_csv = Path(args.output_csv)
        output_csv.parent.mkdir(parents=True, exist_ok=True)
        class_table.to_csv(output_csv, index=False)
        print("")
        print(f"Wrote class table: {output_csv}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
