"""Time of the classification of all 38,465,280 schedules by the critical patterns (article, Sec. V A).

One thread, one machine, the median of RUNS runs in one process:

- evaluation: the minimum of the reduction theorem with the required tolls (experiments/beyond_d9/scripts/ft1.cpp
  on the recorded plans experiments/beyond_d9/r5/logs/plan_hyp_<d>_sub.txt), a separate process with its start-up;
- schedules: the 954 toll tables, the words of the placements and of the data orders, all comparisons, and the
  expansion to the list of valid schedules (functions of proof/checks/critical_patterns.py);
- compiled: the same classification with the 21 subsets of ancilla faults in C++ (twoflag/cpp/compact_sweep.cpp), a
  separate process with its start-up, once for the count and once with the list written to a file, which is compared
  with the certified list.

The number of valid schedules is compared with the certificate.  Writes pattern_timing.json next to this file;
make_values.py reads it.

    .venv/bin/python paper/scripts/measure_patterns.py        # a few seconds
"""
from __future__ import annotations

import gzip
import json
import os
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ[name] = "1"

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "proof/checks"))

import critical_patterns as cp  # noqa: E402
from lib import columns  # noqa: E402

RUNS = 5
BEYOND = ROOT / "experiments/beyond_d9"
UNION = {5: (0,), 7: (1, 2), 9: (1, 3), 11: (1, 3)}      # the families of Theorem T9 that occur at distance d


def classify(d: int) -> tuple[int, int, int]:
    """(valid schedules, words of data orders, comparisons)."""
    columns._base_kappa.cache_clear()                    # the toll tables are part of the measured work
    cheap = np.array([cp.cheap_word(p) for p in cp.canonical_placements()], dtype=np.uint64)
    patterns = set().union(*(cp.family(m) for m in UNION[d]))
    words, counts = np.unique(cp.critical_words(patterns, cp.all_perms()), return_counts=True)
    passes = (cheap[:, None] & words[None, :]) == 0
    return int((passes * counts).sum()), len(words), passes.size


def compiled(program: Path, d: int, folder: Path, certified: int) -> dict:
    """Median times of the C++ program for the count and for the sorted list of valid schedules."""
    listed, times = folder / "list.txt", {"count": [], "list": [], "inside": []}
    for _ in range(4 * RUNS + 1):
        for mode, extra in (("count", []), ("list", ["--text", "--out", listed])):
            start = time.perf_counter()
            result = subprocess.run([program, "--distance", str(d), *extra], check=True, capture_output=True).stdout
            times[mode].append(time.perf_counter() - start)
            summary = json.loads(result)
            assert summary["n_valid"] == certified and summary["threads"] == 1
            if mode == "count":
                times["inside"].append(summary["time_total_s"])
    recorded = gzip.open(ROOT / f"certify/results/d{min(d, 9)}_valid.txt.gz", "rt").read().split("\n")
    assert sorted(listed.read_text().split("\n")) == sorted(recorded)
    return {f"compiled_{mode}_s": round(statistics.median(values[1:]), 6) for mode, values in times.items()}


def main() -> None:
    certified = json.loads((ROOT / "certify/results/certificate_summary.json").read_text())["counts"]
    cpu = subprocess.check_output(["sysctl", "-n", "machdep.cpu.brand_string"], text=True).strip()
    out = {"cpu": cpu, "threads": 1, "runs": RUNS, "date": time.strftime("%Y-%m-%d"), "distances": {}}
    with tempfile.TemporaryDirectory() as folder:
        program = Path(folder) / "ft1"
        subprocess.run(["c++", "-std=c++20", "-O3", "-o", program, BEYOND / "scripts/ft1.cpp"], check=True)
        compact = Path(folder) / "compact"
        subprocess.run(["c++", "-std=c++20", "-O3", "-pthread", "-o", compact, ROOT / "twoflag/cpp/compact_sweep.cpp"], check=True)
        for d in UNION:
            evaluation, schedules = [], []
            for _ in range(RUNS + 1):                    # the first run is dropped (file cache, imports)
                start = time.perf_counter()
                result = subprocess.run([program, BEYOND / f"r5/logs/plan_hyp_{d}_sub.txt", "1"], check=True,
                                        capture_output=True, text=True).stdout
                evaluation.append(time.perf_counter() - start)
                assert result.split()[-1] == str(d), result
                start = time.perf_counter()
                valid, words, comparisons = classify(d)
                schedules.append(time.perf_counter() - start)
                assert valid == certified[str(min(d, 9))]
            out["distances"][d] = {"valid": valid, "data_order_words": words, "comparisons": comparisons,
                                   "evaluation_s": round(statistics.median(evaluation[1:]), 4),
                                   "schedules_s": round(statistics.median(schedules[1:]), 4),
                                   **compiled(compact, d, Path(folder), certified[str(min(d, 9))])}
            print(d, out["distances"][d], flush=True)
    (Path(__file__).with_name("pattern_timing.json")).write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
