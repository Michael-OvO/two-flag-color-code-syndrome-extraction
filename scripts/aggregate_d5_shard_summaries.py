#!/usr/bin/env python3
"""Aggregate compact shard summaries into one ranked summary CSV."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Aggregate per-shard summary CSV files for fast final ranking."
    )
    parser.add_argument("--summaries-dir", required=True, help="Directory of shard summary CSVs")
    parser.add_argument("-o", "--output", required=True, help="Output summary CSV path")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    summaries_dir = Path(args.summaries_dir)
    output = Path(args.output)
    files = sorted(summaries_dir.glob("shard_*.summary.csv"))
    if not files:
        print(f"No shard summary CSV files found in {summaries_dir}")
        return 1

    by_config: dict[int, dict] = {}
    total_rows = 0
    skipped_rows = 0

    for fpath in files:
        with fpath.open(newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                total_rows += 1
                if row.get("status") != "ok":
                    skipped_rows += 1
                    continue
                try:
                    cfg = int(row["config_index"])
                    p = float(row["p"])
                    errors = int(float(row["errors"]))
                    samples = int(float(row["samples"]))
                except (TypeError, ValueError):
                    skipped_rows += 1
                    continue
                if samples <= 0:
                    skipped_rows += 1
                    continue
                prev = by_config.get(cfg)
                # Keep the strongest measurement if duplicates exist.
                if prev is None or samples > prev["samples"]:
                    by_config[cfg] = {
                        "config_index": cfg,
                        "config": f"d5_cfg{cfg}_p{p}",
                        "p": p,
                        "errors": errors,
                        "samples": samples,
                        "p_logical": errors / samples,
                    }

    rows = list(by_config.values())
    rows.sort(key=lambda r: (r["p_logical"], r["errors"], -r["samples"], r["config"]))

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=["config_index", "config", "p", "errors", "samples", "p_logical"]
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"Read {len(files)} shard summaries")
    print(f"Input rows: {total_rows}")
    print(f"Skipped rows: {skipped_rows}")
    print(f"Unique configs aggregated: {len(rows)}")
    print(f"Summary written: {output}")
    print("Top 10:")
    for i, row in enumerate(rows[:10], 1):
        print(
            f"  {i}. {row['config']}: P_L={row['p_logical']:.3e} "
            f"({row['errors']}/{row['samples']})"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
