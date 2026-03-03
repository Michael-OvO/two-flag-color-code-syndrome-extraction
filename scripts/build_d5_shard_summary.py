#!/usr/bin/env python3
"""Build a compact per-shard summary CSV from shard task definitions."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Parse shard result files and emit one compact summary CSV."
    )
    parser.add_argument("--tasks-csv", required=True, help="Shard tasks CSV path")
    parser.add_argument("--output-summary", required=True, help="Output summary CSV path")
    return parser.parse_args()


def parse_result_csv(path: Path) -> tuple[int, int, float] | None:
    """Read final row from one d5_simulate thread-0 result CSV."""
    if not path.exists():
        return None
    last_row = None
    with path.open(newline="") as f:
        reader = csv.DictReader(f, delimiter=";")
        for row in reader:
            if any(v not in (None, "") for v in row.values()):
                last_row = row
    if last_row is None:
        return None
    try:
        errors = int(float(last_row.get("num_logical_error", 0) or 0))
        samples = int(float(last_row.get("num_samples", 0) or 0))
        p_val = float(last_row.get("p", 0.0) or 0.0)
        return errors, samples, p_val
    except (TypeError, ValueError):
        return None


def main() -> int:
    args = parse_args()
    tasks_csv = Path(args.tasks_csv)
    output_summary = Path(args.output_summary)
    output_summary.parent.mkdir(parents=True, exist_ok=True)

    rows_out: list[dict] = []
    with tasks_csv.open(newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            config_index = int(row["config_index"])
            p_req = float(row["p"])
            result_prefix = row["result_path"]
            result_file = Path(result_prefix + "0.csv")
            parsed = parse_result_csv(result_file)

            if parsed is None:
                rows_out.append({
                    "config_index": config_index,
                    "p": p_req,
                    "errors": "",
                    "samples": "",
                    "p_logical": "",
                    "status": "missing_or_unparseable",
                    "result_file": str(result_file),
                })
                continue

            errors, samples, p_obs = parsed
            p_logical = (errors / samples) if samples > 0 else float("nan")
            rows_out.append({
                "config_index": config_index,
                "p": p_obs if p_obs > 0 else p_req,
                "errors": errors,
                "samples": samples,
                "p_logical": p_logical,
                "status": "ok" if samples > 0 else "zero_samples",
                "result_file": str(result_file),
            })

    with output_summary.open("w", newline="") as f:
        fieldnames = [
            "config_index",
            "p",
            "errors",
            "samples",
            "p_logical",
            "status",
            "result_file",
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows_out)

    n_ok = sum(r["status"] == "ok" for r in rows_out)
    n_bad = len(rows_out) - n_ok
    print(
        f"Shard summary written: {output_summary} "
        f"(rows={len(rows_out)}, ok={n_ok}, missing_or_bad={n_bad})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
