#!/usr/bin/env python3
"""Run resumable D5 Monte Carlo over all configs at a fixed p and plot sorted results."""

from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PYTHON = ROOT / ".venv" / "bin" / "python"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run all D5 configs at p=0.0003, collect, sort, and plot."
    )
    parser.add_argument(
        "--input-csv",
        default="d5_distance5_configs.csv",
        help="D5 config CSV path",
    )
    parser.add_argument(
        "--output-dir",
        default="tmp/d5_all_rows_p0003",
        help="Run directory (manifest, results, summary, plot)",
    )
    parser.add_argument(
        "--p",
        type=float,
        default=0.0003,
        help="Physical error rate",
    )
    parser.add_argument(
        "--nshots",
        type=int,
        default=10000000,
        help="Shots per config",
    )
    parser.add_argument(
        "--max-errors",
        type=int,
        default=1000,
        help="Early-exit logical error cap per config",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=500,
        help="Configs per batch JSON file",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=os.cpu_count() or 8,
        help="Parallel d5_simulate processes",
    )
    parser.add_argument(
        "--time-decoder",
        default="twotail2.sfa.delta_flags.exit_early",
        help="Time decoder id",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=-1,
        help="RNG seed (-1 random)",
    )
    parser.add_argument(
        "--max-tasks",
        type=int,
        default=None,
        help="Optional cap for number of pending tasks to execute in this run",
    )
    parser.add_argument(
        "--rebuild-manifest",
        action="store_true",
        help="Rebuild batch JSONs and manifest even if manifest exists",
    )
    return parser.parse_args()


def run_cmd(cmd: list[str], cwd: Path = ROOT) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, text=True, capture_output=True)


def ensure_manifest(args: argparse.Namespace, pybin: str, run_dir: Path) -> Path:
    manifest = run_dir / "manifest.csv"
    if manifest.exists() and not args.rebuild_manifest:
        print(f"Using existing manifest: {manifest}")
        return manifest

    cmd = [
        pybin,
        "-m",
        "stim_analysis.monte_carlo",
        "batch",
        "-i",
        str(Path(args.input_csv)),
        "--error-rates",
        str(args.p),
        "--output-dir",
        str(run_dir),
        "--batch-size",
        str(args.batch_size),
        "-n",
        str(args.nshots),
        "-s",
        str(args.max_errors),
    ]
    print("Generating full manifest...")
    cp = run_cmd(cmd)
    if cp.returncode != 0:
        raise RuntimeError(f"Batch generation failed:\nSTDOUT:\n{cp.stdout}\nSTDERR:\n{cp.stderr}")
    print(cp.stdout.strip())
    return manifest


def result_file_for_row(row: dict[str, str]) -> Path:
    # d5_simulate writes: <result_path><thread_id>.csv (thread_id=0 here)
    return Path(row["result_path"] + "0.csv")


def run_task(row: dict[str, str], decoder: str, seed: int) -> tuple[int, int]:
    task_id = int(row["task_id"])
    cmd = [
        str(ROOT / "build" / "d5_simulate"),
        "-i",
        row["batch_file"],
        "--config-idx",
        row["config_idx"],
        "-o",
        row["result_path"],
        "-p",
        row["p"],
        "-n",
        row["nshots"],
        "-s",
        row["max_errors"],
        "-a",
        decoder,
        "-j",
        "1",
        "-y",
        str(seed),
    ]
    cp = subprocess.run(cmd, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT, text=True)
    return task_id, cp.returncode


def collect_and_plot(args: argparse.Namespace, pybin: str, run_dir: Path) -> None:
    results_dir = run_dir / "results"
    summary_raw = run_dir / "summary_raw.csv"
    summary_raw_fast = run_dir / "summary_raw_fast.csv"
    summary_sorted = run_dir / "summary_sorted_with_schedules.csv"
    plot_png = run_dir / "d5_p0003_all_sorted.png"
    shard_summaries = run_dir / "shard_summaries"
    summary_for_plot = summary_raw

    shard_summary_files = list(shard_summaries.glob("shard_*.summary.csv"))
    if shard_summary_files:
        fast_collect_cmd = [
            pybin,
            str(ROOT / "scripts" / "aggregate_d5_shard_summaries.py"),
            "--summaries-dir",
            str(shard_summaries),
            "-o",
            str(summary_raw_fast),
        ]
        cp = run_cmd(fast_collect_cmd)
        if cp.returncode == 0:
            summary_for_plot = summary_raw_fast
            print(cp.stdout.strip())
        else:
            print("Fast shard summary aggregation failed. Falling back to collect.")
            print(cp.stdout)
            print(cp.stderr)

    if summary_for_plot == summary_raw:
        collect_cmd = [
            pybin,
            "-m",
            "stim_analysis.monte_carlo",
            "collect",
            "--results-dir",
            str(results_dir),
            "-o",
            str(summary_raw),
        ]
        cp = run_cmd(collect_cmd)
        if cp.returncode != 0:
            print("Collect step failed.")
            print(cp.stdout)
            print(cp.stderr)
            return
        print(cp.stdout.strip())

    plot_cmd = [
        pybin,
        str(ROOT / "scripts" / "plot_d5_sorted_schedules.py"),
        "--summary-csv",
        str(summary_for_plot),
        "--config-csv",
        str(Path(args.input_csv)),
        "--output-csv",
        str(summary_sorted),
        "--output-png",
        str(plot_png),
        "--x-axis",
        "rank",
        "--title",
        f"D5 all configs at p={args.p} (sorted by logical error rate)",
    ]
    cp = run_cmd(plot_cmd)
    if cp.returncode != 0:
        print("Plot step failed.")
        print(cp.stdout)
        print(cp.stderr)
        return
    print(cp.stdout.strip())


def main() -> int:
    args = parse_args()
    run_dir = Path(args.output_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "results").mkdir(parents=True, exist_ok=True)

    exe = ROOT / "build" / "d5_simulate"
    if not exe.exists():
        print(f"Missing executable: {exe}")
        return 1

    pybin = str(DEFAULT_PYTHON if DEFAULT_PYTHON.exists() else Path(sys.executable))
    manifest = ensure_manifest(args, pybin, run_dir)

    with manifest.open() as f:
        rows = list(csv.DictReader(f))

    pending = [r for r in rows if not result_file_for_row(r).exists()]
    total = len(rows)
    print(f"Manifest tasks: {total}")
    print(f"Pending tasks: {len(pending)}")

    if args.max_tasks is not None:
        pending = pending[: args.max_tasks]
        print(f"Applying max-tasks cap: {len(pending)}")

    start = time.time()
    done = 0
    failed = 0
    progress_path = run_dir / "progress.json"

    if pending:
        print(f"Running {len(pending)} tasks with workers={args.workers}...")
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futures = [ex.submit(run_task, r, args.time_decoder, args.seed) for r in pending]
            for fut in as_completed(futures):
                task_id, rc = fut.result()
                done += 1
                if rc != 0:
                    failed += 1
                    print(f"task {task_id} failed (rc={rc})")
                if done % 100 == 0 or done == len(pending):
                    elapsed = time.time() - start
                    rate = done / elapsed if elapsed > 0 else 0.0
                    remaining = len(pending) - done
                    eta = remaining / rate if rate > 0 else -1.0
                    status = {
                        "timestamp": time.time(),
                        "total_tasks": total,
                        "pending_initial": len(pending),
                        "completed_this_run": done,
                        "failed_this_run": failed,
                        "rate_tasks_per_sec": rate,
                        "eta_sec": eta,
                    }
                    progress_path.write_text(json.dumps(status, indent=2))
                    print(
                        f"progress {done}/{len(pending)} "
                        f"rate={rate:.3f} tasks/s eta={eta/3600:.2f}h failures={failed}"
                    )
    else:
        print("No pending tasks. Skipping simulation.")

    elapsed = time.time() - start
    print(f"Run complete in {elapsed:.1f}s (done={done}, failed={failed})")

    collect_and_plot(args, pybin, run_dir)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
