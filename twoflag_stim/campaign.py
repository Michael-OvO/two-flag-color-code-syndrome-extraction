"""Physical-circuit confirmation campaigns for the two-flag valid sets.

For every schedule of a set, build the Stim circuits of the requested experiments, find
their exact fault distance with ``distance.exact_distance`` and compare it with the
value the canonical kappa-table verifier predicts.

Schedule sets: see ``schedule_sets.SETS``.  Experiments: see ``EXPERIMENTS`` below.

The search for a schedule is capped at (largest predicted value of the set) - 1.  A
result d therefore means "no logical error of weight <= d - 1"; a weight-d data logical
always exists, so d is the exact distance.

Usage
    python -m twoflag_stim.campaign SET --exps A,B2 [--limit N] [--threads N]
                                    [--deadline SECONDS] [--tag NAME]
Outputs ``results/<set>__<exps>[__tag].json`` (summary: histograms, mismatches with
witnesses, timings) and ``.csv.gz`` (one row per schedule).
"""
from __future__ import annotations

import argparse
import csv
import gzip
import io
import json
import multiprocessing as mp
import os
import time
from collections import Counter
from functools import partial
from pathlib import Path
from typing import Callable

import stim

from .circuits import experiment_a, experiment_b, experiment_both
from .distance import ensure_built, exact_distance, kill_solver_on_sigterm
from .placements import pi_from_string, placement_by_id
from .schedule_sets import SETS, build_set

RESULTS_DIR = Path(__file__).resolve().parent / "results"

# name -> circuit builder (d, pi, placement).  "Both" has two observables; its result is
# the pair of distances.
EXPERIMENTS: dict[str, Callable[..., stim.Circuit]] = {
    "A": experiment_a,                                        # Z-basis memory (X sector), X-projected noise
    "AX": partial(experiment_a, basis="X"),                   # X-basis memory (Z sector), Z-projected noise
    "B2": partial(experiment_b, R=2),                         # 2 noisy rounds and a noisy readout, Z basis
    "B3": partial(experiment_b, R=3),                         # 3 noisy rounds and a noisy readout, Z basis
    "B2X": partial(experiment_b, R=2, basis="X"),             # B2 in the X basis
    "Adep": partial(experiment_a, noise_kind="depolarize"),   # A with full depolarizing noise
    "Both": experiment_both,                                  # both sectors, full depolarizing noise
}


def default_threads() -> int:
    return max(1, (os.cpu_count() or 2) - 1)


# ------------------------------------------------------------------ one schedule
def evaluate(task: dict) -> dict:
    """Exact capped distances of one schedule; a failed or timed-out search is
    recorded as an error instead of aborting the campaign."""
    try:
        return _evaluate(task)
    except Exception as e:  # noqa: BLE001 - reported in the summary
        return dict(task, error=f"{type(e).__name__}: {e}", seconds=0.0)


def _evaluate(task: dict) -> dict:
    """Exact capped distances of one schedule for the requested experiments.  Where a
    distance differs from the predicted value, the search is repeated with a witness."""
    pi, placement = pi_from_string(task["pi"]), placement_by_id(task["pid"])
    record = dict(task)
    start = time.time()
    for name in task["exps"]:
        experiment_start = time.time()
        circuit = EXPERIMENTS[name](task["d"], pi, placement)
        distances = []
        for observable in range(circuit.num_observables):
            result = exact_distance(circuit, task["cap"], want_witness=False, timeout=task["timeout"],
                                    observable=observable)
            if result.distance != task["expected"]:
                result = exact_distance(circuit, task["cap"], want_witness=True, timeout=task["timeout"],
                                        observable=observable)
                record.setdefault("witness", {})[f"{name}:{observable}"] = result.witness
            distances.append(result.distance)
        record[name] = distances[0] if len(distances) == 1 else distances
        record[f"t_{name}"] = time.time() - experiment_start
    record["seconds"] = time.time() - start
    return record


# ------------------------------------------------------------------ parallel driver
def run_parallel(function: Callable, tasks: list, threads: int, deadline: float) -> tuple[list, bool]:
    """Apply ``function`` to the tasks on a spawn-context pool of ``threads`` workers.
    Returns (results in completion order, complete).  At the wall-clock deadline
    (seconds) the pool is terminated and the results finished so far are returned with
    complete = False."""
    ensure_built()  # compile once here, not concurrently in every worker
    pool = mp.get_context("spawn").Pool(threads, initializer=kill_solver_on_sigterm)
    results, complete = [], True
    try:
        pending = pool.imap_unordered(function, tasks, chunksize=1)
        end = time.time() + deadline
        for _ in range(len(tasks)):
            remaining = end - time.time()
            if remaining <= 0:
                complete = False
                break
            try:
                results.append(pending.next(timeout=remaining))
            except mp.TimeoutError:
                complete = False
                break
    finally:
        pool.terminate()
        pool.join()
    return results, complete


# ------------------------------------------------------------------ summary and output
def summarize(name: str, d: int, exps: list[str], records: list[dict], wall: float,
              mapping: dict | None) -> dict:
    """Histograms, mismatches (with witnesses) and timings of the finished records."""
    summary = {"set": name, "d": d, "experiments": exps, "n": len(records), "wall_seconds": round(wall, 1),
               "cpu_seconds": round(sum(r["seconds"] for r in records), 1),
               "cpu_seconds_per_schedule": {e: round(sum(r[f"t_{e}"] for r in records) / max(1, len(records)), 4)
                                            for e in exps},
               "expected_hist": dict(sorted(Counter(r["expected"] for r in records).items())),
               "placements": len({r["pid"] for r in records}), "mapping_check": mapping, "per_experiment": {}}
    for exp in exps:
        hist, mismatches = Counter(), []
        for r in records:
            distances = r[exp] if isinstance(r[exp], list) else [r[exp]]
            hist[tuple(distances) if len(distances) > 1 else distances[0]] += 1
            if any(distance != r["expected"] for distance in distances):
                mismatches.append({k: r[k] for k in ("pid", "pi", "legacy_idx", "expected", exp)} |
                                  {"placement": placement_by_id(r["pid"]),
                                   "witness": {k: v for k, v in r.get("witness", {}).items()
                                               if k.startswith(exp + ":")}})
        summary["per_experiment"][exp] = {
            "hist": {str(k): v for k, v in sorted(hist.items())},
            "n_match": len(records) - len(mismatches), "n_mismatch": len(mismatches),
            "mismatches": mismatches[:50]}
    return summary


def write_outputs(stem: str, summary: dict, records: list[dict], exps: list[str]) -> None:
    """Write results/<stem>.json (summary) and results/<stem>.csv.gz (one row per schedule)."""
    RESULTS_DIR.mkdir(exist_ok=True)
    (RESULTS_DIR / f"{stem}.json").write_text(json.dumps(summary, indent=1) + "\n")
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["placement_id", "pi", "legacy_config_index", "expected", *exps, "seconds"])
    for r in sorted(records, key=lambda r: (r["pid"], r["pi"])):
        distances = [("/".join(map(str, r[e])) if isinstance(r[e], list) else r[e]) for e in exps]
        writer.writerow([r["pid"], r["pi"], "" if r["legacy_idx"] is None else r["legacy_idx"],
                         r["expected"], *distances, f"{r['seconds']:.3f}"])
    with gzip.open(RESULTS_DIR / f"{stem}.csv.gz", "wt", compresslevel=9) as f:
        f.write(buffer.getvalue())


def parse_args(argv=None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("set", choices=list(SETS), metavar="SET", help=", ".join(SETS))
    ap.add_argument("--exps", default="A", help="comma-separated, from: " + ", ".join(EXPERIMENTS))
    ap.add_argument("--limit", type=int, default=None, help="number of schedules (see schedule_sets.build_set)")
    ap.add_argument("--seed", type=int, default=2026, help="sampling seed")
    ap.add_argument("--threads", "--procs", dest="threads", type=int, default=default_threads(),
                    help="worker processes (--procs is an alias)")
    ap.add_argument("--deadline", type=float, default=1700.0, help="wall-clock limit (s)")
    ap.add_argument("--timeout", type=float, default=600.0, help="per-search limit (s)")
    ap.add_argument("--tag", default="", help="suffix of the output file names")
    args = ap.parse_args(argv)
    args.exps = args.exps.split(",")
    for exp in args.exps:
        if exp not in EXPERIMENTS:
            ap.error(f"unknown experiment {exp!r}")
    return args


def main(argv=None) -> int:
    args = parse_args(argv)
    exps = args.exps
    d, rows, expected, mapping = build_set(args.set, args.limit, args.seed)
    cap = max(expected) - 1
    tasks = [dict(d=d, pid=placement, legacy_idx=config, pi=pi, expected=e, cap=cap, exps=exps,
                  timeout=args.timeout)
             for (placement, config, pi), e in zip(rows, expected)]
    print(f"{args.set}: {len(tasks)} schedules, d={d}, cap={cap}, exps={exps}, threads={args.threads}", flush=True)
    start = time.time()
    records, complete = run_parallel(evaluate, tasks, args.threads, args.deadline)
    wall = time.time() - start
    errors = [r for r in records if "error" in r]
    records = [r for r in records if "error" not in r]
    if not complete:
        print(f"deadline reached: {len(records)} of {len(tasks)} schedules done", flush=True)

    summary = summarize(args.set, d, exps, records, wall, mapping)
    summary["n_errors"] = len(errors)
    summary["errors"] = [{k: r[k] for k in ("pid", "pi", "error")} for r in errors[:20]]
    summary["complete"] = complete and not errors
    summary["n_requested"] = len(tasks)
    summary["stim_version"] = stim.__version__
    stem = f"{args.set.replace('@', '_at')}__{'+'.join(exps)}" + (f"__{args.tag}" if args.tag else "")
    write_outputs(stem, summary, records, exps)
    print(json.dumps({k: summary[k] for k in ("set", "n", "wall_seconds", "cpu_seconds", "expected_hist")}))
    for exp, result in summary["per_experiment"].items():
        print(exp, result["hist"], "mismatches:", result["n_mismatch"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
