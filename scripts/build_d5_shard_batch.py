#!/usr/bin/env python3
"""Build one shard-local D5 batch JSON and task CSV."""

from __future__ import annotations

import argparse
import ast
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from stim_analysis.monte_carlo.schema_generator import (
    generate_batch_schema,
    write_batch_schema,
)


def _parse_list_field(raw: str) -> list[int]:
    value = ast.literal_eval(raw)
    if not isinstance(value, (list, tuple)):
        raise ValueError(f"Expected list/tuple field, got: {raw!r}")
    return [int(x) for x in value]


def _parse_twist_gap(raw: str) -> int | None:
    text = (raw or "").strip()
    if text == "" or text.lower() == "nan":
        return None
    return int(float(text))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create a batch JSON and tasks CSV for one shard."
    )
    parser.add_argument("--input-csv", required=True)
    parser.add_argument("--start", type=int, default=None, help="0-based data-row index")
    parser.add_argument("--count", type=int, default=None, help="number of data rows")
    parser.add_argument(
        "--job-index",
        type=int,
        default=None,
        help="Shard job index for strided partitioning",
    )
    parser.add_argument(
        "--total-jobs",
        type=int,
        default=None,
        help="Total shard jobs for strided partitioning",
    )
    parser.add_argument("--p", type=float, required=True)
    parser.add_argument("--output-json", required=True)
    parser.add_argument("--output-tasks", required=True)
    parser.add_argument("--results-dir", required=True)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    input_csv = Path(args.input_csv)
    output_json = Path(args.output_json)
    output_tasks = Path(args.output_tasks)
    results_dir = Path(args.results_dir)
    results_dir.mkdir(parents=True, exist_ok=True)
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_tasks.parent.mkdir(parents=True, exist_ok=True)

    has_strided_args = args.job_index is not None or args.total_jobs is not None
    has_range_args = args.start is not None or args.count is not None
    if has_strided_args and has_range_args:
        raise ValueError("Use either range args (--start/--count) or strided args, not both")

    use_strided = has_strided_args
    if use_strided:
        if args.job_index is None or args.total_jobs is None:
            raise ValueError("--job-index and --total-jobs must be provided together")
        if args.job_index < 0 or args.total_jobs <= 0 or args.job_index >= args.total_jobs:
            raise ValueError("Invalid strided shard parameters")
    else:
        if args.start is None or args.count is None:
            raise ValueError("Either (--start and --count) or strided args are required")
        if args.start < 0 or args.count < 0:
            raise ValueError("--start and --count must be non-negative")
        start = args.start
        end_exclusive = args.start + args.count

    configs: list[dict] = []
    selected_rows: list[int] = []
    with input_csv.open(newline="") as f:
        reader = csv.DictReader(f)
        for global_row_idx, row in enumerate(reader):
            if use_strided:
                if (global_row_idx % args.total_jobs) != args.job_index:
                    continue
            else:
                if global_row_idx < start:
                    continue
                if global_row_idx >= end_exclusive:
                    break
            config_index = int(row["config_index"]) if row.get("config_index") else global_row_idx
            configs.append({
                "config_index": config_index,
                "cnot_order": _parse_list_field(row["cnot_order"]),
                "flag1_gaps": _parse_list_field(row["flag1_gaps"]),
                "flag2_gaps": _parse_list_field(row["flag2_gaps"]),
                "twist_gap": _parse_twist_gap(row.get("twist_gap", "")),
            })
            selected_rows.append(global_row_idx)

    if not configs:
        output_json.write_text('{"metadata":{"count":0},"configs":[]}\n')
        with output_tasks.open("w", newline="") as f:
            writer = csv.DictWriter(
                f, fieldnames=["local_idx", "config_index", "p", "result_path"]
            )
            writer.writeheader()
        return 0

    batch = generate_batch_schema(
        configs=configs,
        error_rates=[args.p],
        start_index=0,
        count=None,
        source_csv=input_csv.name,
    )
    batch.setdefault("metadata", {})
    if use_strided:
        batch["metadata"]["partition"] = {
            "mode": "strided",
            "job_index": args.job_index,
            "total_jobs": args.total_jobs,
            "num_selected_rows": len(selected_rows),
        }
    else:
        batch["metadata"]["partition"] = {
            "mode": "contiguous",
            "start": args.start,
            "count": args.count,
            "num_selected_rows": len(selected_rows),
        }
    write_batch_schema(batch, str(output_json))

    with output_tasks.open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=["local_idx", "config_index", "p", "result_path"]
        )
        writer.writeheader()
        p_text = str(args.p)
        for local_idx, cfg in enumerate(configs):
            config_index = int(cfg["config_index"])
            result_path = str(results_dir / f"d5_cfg{config_index}_p{p_text}")
            writer.writerow({
                "local_idx": local_idx,
                "config_index": config_index,
                "p": p_text,
                "result_path": result_path,
            })

    if use_strided:
        print(
            f"Built shard batch (strided): rows={len(configs)} "
            f"job_index={args.job_index}/{args.total_jobs} "
            f"json={output_json} tasks={output_tasks}"
        )
    else:
        print(
            f"Built shard batch (contiguous): rows={len(configs)} start={args.start} "
            f"count={args.count} json={output_json} tasks={output_tasks}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
