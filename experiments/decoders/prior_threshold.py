"""Largest prior p at which the most likely error still corrects every pair of faults (d = 5),
by bisection with the unpruned Tesseract search.  Above it a more likely set of three faults can beat
the two faults that happened: that is correct behaviour of a most-likely-error decoder at this
p, not a failure of the search, and it disappears as p -> 0.
Usage:  python prior_threshold.py [--schedules N|all] [--procs 4]      (writes results/prior_threshold.json)"""
from __future__ import annotations

import argparse
import json
import math
import os
from multiprocessing import Pool

for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(name, "1")

import declib as dl
from enumerate_sets import VARIANTS, schedules


def threshold(job):
    schedule, variant, noise = job
    faults = dl.fault_table(dl.memory_circuit(5, schedule["placement"], schedule["pi"], 1e-3, noise=noise, **VARIANTS[variant]))
    sets = dl.FaultSets(faults, 2)

    def failing(p):
        r = dl.test(dl.Tesseract(faults, p, beam=None, no_revisit=False, pqlimit=10_000_000), sets)["by_weight"]
        return r[1]["failing_sets"] + r[2]["failing_sets"]

    low, high = 1e-7, 1e-2
    assert failing(low) == 0
    if failing(high) == 0:
        return dict(schedule, variant=variant, noise=noise, zero_failures_at=high, failures_at=None)
    while high / low > 1.1:
        middle = math.sqrt(low * high)
        low, high = (middle, high) if failing(middle) == 0 else (low, middle)
    return dict(schedule, variant=variant, noise=noise, zero_failures_at=low, failures_at=high)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--schedules", default="0")
    parser.add_argument("--procs", type=int, default=4)
    parser.add_argument("--out", default=str(dl.HERE / "results" / "prior_threshold.json"))
    args = parser.parse_args()
    jobs = [(s, v, n) for s in schedules(5, args.schedules) for v in ("own", "XZ") for n in ("standard", "noidle")]
    with Pool(args.procs) as pool:
        rows = []
        for row in pool.imap(threshold, jobs, chunksize=1):
            rows.append(row)
            print(row["label"], row["variant"], row["noise"], f"zero failures up to p = {row['zero_failures_at']:.2g}, failures at {row['failures_at']}", flush=True)
    with open(args.out, "w") as handle:
        json.dump(rows, handle, indent=1)


if __name__ == "__main__":
    main()
