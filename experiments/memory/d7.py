"""The same experiment on the d = 7 code with ONE noisy round (B(R = 1)).

With one round the circuit has 48 detectors, so the uint64 machinery of ``memlib`` applies
unchanged (three rounds would need 135 detector bits).  Two stages:

  census   exact circuit distance, exact f_1..f_3 and Monte Carlo f_4 of the
           minimum-weight decoder, exact f_1, f_2 of BP+OSD, for a seeded sample of
           schedules and both noise models          -> results/census_d7.csv
  main     representatives (first schedule of each class in sample order): f_4..f_6,
           BP+OSD f_3..f_6 and direct Monte Carlo   -> results/main_d7.json

Usage:  python d7.py census [--procs 6]
        python d7.py main   [--procs 6]
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import time
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("VECLIB_MAXIMUM_THREADS", "1")

import numpy as np
import stim

import census
import memlib as ml
import run_main
from twoflag_stim.distance import exact_distance
from twoflag_stim.placements import pi_from_string

HERE = Path(__file__).resolve().parent
D, ROUNDS = 7, 1
CENSUS_F4_SAMPLES = 100_000
DIRECT = {
    "standard": {3e-4: 50_000_000, 5e-4: 10_000_000, 1e-3: 1_000_000, 1.5e-3: 200_000},
    "noidle": {1e-3: 50_000_000, 2e-3: 5_000_000, 4e-3: 500_000},
}


def build(pi, placement, p, noise="standard"):
    circuit = ml.memory_circuit(D, pi, placement, p, ROUNDS)
    return census.without_idle_noise(circuit) if noise == "noidle" else circuit


# ``run_main.run_unit`` looks these two names up in its own module; every worker process
# imports this file, so the replacement is in place there as well.
run_main.build = build
run_main.DIRECT = DIRECT


def analyse(job: dict) -> list[dict]:
    rows = []
    pi = pi_from_string(job["pi"])
    for noise in ("standard", "noidle"):
        start = time.time()
        circuit = build(pi, job["placement"], 1e-3, noise)
        distance = exact_distance(circuit, D - 1, want_witness=False).distance
        model = ml.fault_model(circuit)
        check = ml.check_against_stim_dem(model, lambda p: build(pi, job["placement"], p, noise))
        decoder = ml.MinWeightDecoder(model)
        f = ml.exact_f(model, decoder.decode)
        rng = np.random.default_rng([census.SEED, 7, job["index"], noise == "noidle"])
        f4 = ml.sample_f(model, decoder.decode, 4, CENSUS_F4_SAMPLES, rng)
        g = ml.exact_f(model, ml.BpOsd(model, census.BPOSD_PRIOR).decode, max_weight=2)
        rows.append(dict(job, noise=noise, n_locations=model.n_locations, n_classes=model.n_classes - 1,
                         n_detectors=model.n_detectors, trivial_fraction=model.trivial_fraction(),
                         circuit_distance=distance, dem_set_equal=check["same_mechanism_set"],
                         dem_max_rel_diff=check["max_relative_probability_difference"],
                         mw_f1=f[1], mw_f2=f[2], mw_f3=f[3],
                         mw_f4_failures=f4["wrong"] + f4["give_up"], mw_f4_samples=f4["samples"],
                         bposd_f1=g[1], bposd_f2=g[2], seconds=round(time.time() - start, 2)))
    return rows


def representatives() -> list[dict]:
    with open(HERE / "results" / "census_d7.csv") as handle:
        rows = [row for row in csv.DictReader(handle) if row["noise"] == "standard"]
    wanted = [("2F-V9", "V9", None), ("2F-V7", "V7minusV9", None), ("2F-V5", "V5minusV7", None)]
    wanted += [(f"2F-D{k}", "random", k) for k in (6, 5, 4, 3)]
    single = [int(row["circuit_distance"]) for row in rows if row["family"] == "single"]
    wanted += [(f"1F-D{max(single)}", "single", max(single)), ("bare", "bare", None)]
    chosen = []
    for label, family, distance in wanted:
        for row in rows:
            if row["family"] == family and (distance is None or int(row["circuit_distance"]) == distance):
                chosen.append(dict(label=label, family=family, placement=row["placement"], pi=row["pi"],
                                   census_index=int(row["index"]), in_V5=row["in_V5"], in_V7=row["in_V7"],
                                   in_V9=row["in_V9"], circuit_distance=int(row["circuit_distance"])))
                break
    return chosen


def run_unit(job: dict) -> dict:
    return run_main.run_unit(job)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("census", "main"))
    parser.add_argument("--procs", type=int, default=6)
    parser.add_argument("--random", type=int, default=60)
    parser.add_argument("--valid", type=int, default=8)
    parser.add_argument("--single-per-window", type=int, default=1)
    parser.add_argument("--bare", type=int, default=4)
    parser.add_argument("--scale", type=float, default=1.0)
    args = parser.parse_args()
    start = time.time()
    versions = dict(stim=stim.__version__, numpy=np.__version__)
    if args.stage == "census":
        jobs = census.sample_schedules(args.random, args.valid, args.single_per_window, args.bare)
        results = []
        with Pool(args.procs) as pool:
            for done, rows in enumerate(pool.imap_unordered(analyse, jobs), 1):
                results += rows
                if done % 20 == 0:
                    print(f"{done}/{len(jobs)}  {time.time() - start:.0f} s", flush=True)
        results.sort(key=lambda row: (row["index"], row["noise"] != "standard"))
        out = HERE / "results" / "census_d7.csv"
        with open(out, "w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(results[0]))
            writer.writeheader()
            writer.writerows(results)
        meta = dict(seed=census.SEED, d=D, rounds=ROUNDS, bposd_prior=census.BPOSD_PRIOR, n_schedules=len(jobs),
                    f4_samples=CENSUS_F4_SAMPLES, wall_seconds=round(time.time() - start, 1), procs=args.procs,
                    args=vars(args), **versions)
        out.with_suffix(".meta.json").write_text(json.dumps(meta, indent=1))
    else:
        jobs = [dict(rep, noise=noise, scale=args.scale) for rep in representatives() for noise in ("standard", "noidle")]
        results = []
        with Pool(args.procs) as pool:
            for result in pool.imap_unordered(run_unit, jobs):
                results.append(result)
                print(f"{result['label']:6s} {result['noise']:8s} {result['seconds']:7.1f} s", flush=True)
        order = [rep["label"] for rep in representatives()]
        results.sort(key=lambda r: (order.index(r["label"]), r["noise"] != "standard"))
        meta = dict(seed=census.SEED, d=D, rounds=ROUNDS, wall_seconds=round(time.time() - start, 1),
                    procs=args.procs, scale=args.scale, direct=DIRECT, mw_samples=run_main.MW_SAMPLES,
                    bposd_samples=run_main.BPOSD_SAMPLES, bposd_prior_subset=census.BPOSD_PRIOR, **versions)
        (HERE / "results" / "main_d7.json").write_text(json.dumps(dict(meta=meta, results=results), indent=1))
    print("done", round(time.time() - start, 1), "s")


if __name__ == "__main__":
    main()
