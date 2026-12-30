"""Regenerate twoflag/results/: full sweeps for d = 5, 7, 9 and the legacy714 comparison.

    python -m twoflag.reproduce [--threads N] [--out-dir DIR]

Written per distance: ``d{d}_summary.json`` (generator summaries of the sweep
over all 954 placements and over the legacy 714), ``d{d}_counts.csv`` (valid
schedules per placement) and ``d{d}_valid.csv.gz`` (placement_id,
legacy_config_index, pi).  ``comparison.json`` holds the nesting and reversal
checks, the exact difference to the valid sets of the earlier search
(:mod:`twoflag.legacy714`), and a second D9 computation: the full dynamic
programme on every D7-valid schedule.

The CSV and gzip files are byte-reproducible; the JSON files also record
timings and the thread count.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import shutil
import tempfile
from pathlib import Path
from typing import NamedTuple

from . import cppcore
from .legacy714 import legacy_valid_indices
from .schedule import Schedule

RESULTS = Path(__file__).resolve().parent / "results"
SWEEP_DISTANCES = (5, 7, 9)
LEGACY_DISTANCES = (5, 7)  # distances at which the earlier search has complete valid sets


class ValidRow(NamedTuple):
    """One row of a valid list; ``pi`` is the digit string of the CSV."""

    placement_id: int
    legacy_config_index: int | None
    pi: str

    @property
    def schedule_id(self) -> tuple[int, str]:
        return self.placement_id, self.pi


def read_valid_csv(path: Path) -> list[ValidRow]:
    with open(path) as f:
        rows = list(csv.reader(f))[1:]  # skip the header
    return [ValidRow(int(pid), int(legacy) if legacy else None, pi) for pid, legacy, pi in rows]


def run_sweeps(out_dir: Path, threads: int | None) -> dict[int, list[ValidRow]]:
    """Sweep every distance, write its three result files and return the valid rows."""
    valid = {}
    with tempfile.TemporaryDirectory() as tmp:
        for d in SWEEP_DISTANCES:
            valid_csv = Path(tmp) / f"d{d}.csv"
            # The paper uses the original DP update counts from these summaries.
            all954 = cppcore.sweep(d, "all", threads, out=valid_csv, counts=out_dir / f"d{d}_counts.csv",
                                   engine="reference")
            legacy714 = cppcore.sweep(d, "legacy714", threads, engine="reference")
            summary = {"all954": all954, "legacy714": legacy714}
            (out_dir / f"d{d}_summary.json").write_text(json.dumps(summary, indent=1))
            # mtime=0 keeps the gzip header, and so the file, independent of when it was written.
            with open(valid_csv, "rb") as src, gzip.GzipFile(out_dir / f"d{d}_valid.csv.gz", "wb", mtime=0) as dst:
                shutil.copyfileobj(src, dst)
            valid[d] = read_valid_csv(valid_csv)
            print(json.dumps({"d": d, "n_valid": all954["n_valid"], "legacy": legacy714["n_valid"],
                              "time_s": all954["time_total_s"]}))
    return valid


def reversed_schedule_id(schedule_id: tuple[int, str]) -> tuple[int, str]:
    placement_id, pi = schedule_id
    reverse = Schedule.from_ids(placement_id, [int(c) for c in pi]).reversed()
    return reverse.placement_id, "".join(map(str, reverse.pi))


def compare_sets(valid: dict[int, list[ValidRow]]) -> dict:
    """Is each valid set contained in the next smaller distance's, and closed under time reversal?"""
    ids = {d: {row.schedule_id for row in rows} for d, rows in valid.items()}
    return {
        "nested": {"d7_subset_d5": ids[7] <= ids[5], "d9_subset_d7": ids[9] <= ids[7]},
        "reversal_closed": {d: all(reversed_schedule_id(x) in ids[d] for x in ids[d]) for d in ids},
    }


def legacy_diff(d: int, rows: list[ValidRow]) -> dict:
    """Our valid schedules inside the legacy 714 against the valid set of the earlier search."""
    legacy = {int(i) for i in legacy_valid_indices(d)}
    ours = {row.legacy_config_index for row in rows if row.legacy_config_index is not None}
    return {"legacy": len(legacy), "ours_in_legacy714": len(ours),
            "only_ours": len(ours - legacy), "only_legacy": len(legacy - ours)}


def d9_on_d7_valid(valid: dict[int, list[ValidRow]], threads: int | None) -> dict:
    """Exact D9 weight of every D7-valid schedule (no early exit), compared with the D9 sweep."""
    schedules = [(row.placement_id, tuple(int(c) for c in row.pi)) for row in valid[7]]
    weights, generator_summary = cppcore.min_weights(9, schedules, threads=threads)
    valid_at_9 = {schedule for schedule, weight in zip(schedules, weights) if weight >= 9}
    swept_at_9 = {(row.placement_id, tuple(int(c) for c in row.pi)) for row in valid[9]}
    return {**generator_summary,
            "n_valid_d9": sum(weight >= 9 for weight in weights),
            "agrees_with_full_sweep": valid_at_9 == swept_at_9,
            "min_weight_histogram": {str(w): weights.count(w) for w in sorted(set(weights))}}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m twoflag.reproduce",
                                     description="Regenerate the sweep results and the legacy714 comparison.")
    parser.add_argument("--threads", type=int,
                        help=f"generator threads (default: ${cppcore.THREADS_ENV}, else every core)")
    parser.add_argument("--out-dir", type=Path, default=RESULTS, help="output directory (default: twoflag/results)")
    args = parser.parse_args(argv)
    args.out_dir.mkdir(parents=True, exist_ok=True)

    valid = run_sweeps(args.out_dir, args.threads)
    comparison = compare_sets(valid)
    for d in LEGACY_DISTANCES:
        comparison[f"legacy_d{d}"] = legacy_diff(d, valid[d])
    comparison["d9_on_d7_valid"] = d9_on_d7_valid(valid, args.threads)
    (args.out_dir / "comparison.json").write_text(json.dumps(comparison, indent=1))
    print(json.dumps(comparison))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
