"""Census: exact low-order failure probabilities of many gadget schedules.

For every schedule of a seeded sample (two-flag valid and invalid, single-flag, bare) this
computes, for the d = 5 memory circuit B(R = 3):
  * the exact circuit distance D (``twoflag_stim.distance.exact_distance``, capped at 5),
  * the fault model (N locations, M effect classes),
  * exact f_1, f_2, f_3 of the minimum-weight decoder,
  * exact f_1, f_2 of BP+OSD (prior p = 1e-4), standard noise only,
for the standard noise model and for the variant without idle errors.

Usage:  python census.py [--procs 6] [--out results/census.csv]
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import random
import time
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("VECLIB_MAXIMUM_THREADS", "1")

import numpy as np
import stim

import memlib as ml
from twoflag_stim.distance import exact_distance
from twoflag_stim.placements import placement_by_id, pi_from_string
from twoflag_stim.schedule_sets import load_valid, random_schedules

HERE = Path(__file__).resolve().parent
SEED = 20261130
D, ROUNDS = 5, 3
BPOSD_PRIOR = 1e-4


def without_idle_noise(circuit: stim.Circuit) -> stim.Circuit:
    """Remove every DEPOLARIZE1 (idle qubits in CNOT layers, data at round start and
    before readout): only CNOT, reset and measurement faults remain."""
    out = stim.Circuit()
    for instruction in circuit:
        if instruction.name != "DEPOLARIZE1":
            out.append(instruction)
    return out


def build(pi, placement, p, noise="standard"):
    circuit = ml.memory_circuit(D, pi, placement, p, ROUNDS)
    return without_idle_noise(circuit) if noise == "noidle" else circuit


def sample_schedules(n_random: int, n_valid: int, n_single_per_window: int, n_bare: int) -> list[dict]:
    rng = random.Random(SEED)
    v5, v7, v9 = ({(pl, pi) for pl, _, pi in load_valid(d)} for d in (5, 7, 9))
    jobs = []

    def two_flag(family, placement_id, pi):
        key = (placement_id, pi)
        jobs.append(dict(family=family, placement_id=placement_id, placement=placement_by_id(placement_id), pi=pi,
                         in_V5=key in v5, in_V7=key in v7, in_V9=key in v9))

    for name, pool in (("V9", sorted(v9)), ("V7minusV9", sorted(v7 - v9)), ("V5minusV7", sorted(v5 - v7))):
        for placement_id, pi in rng.sample(pool, n_valid):
            two_flag(name, placement_id, pi)
    for placement_id, _, pi in random_schedules(n_random, SEED):
        two_flag("random", placement_id, pi)
    # one flag on the octagon: start in gap i, end in gap j > i (36 windows)
    for i in range(9):
        for j in range(i + 1, 9):
            tokens = []
            for gap in range(9):
                if gap == i:
                    tokens.append("f1s")
                if gap == j:
                    tokens.append("f1e")
                if gap < 8:
                    tokens.append("d")
            for _ in range(n_single_per_window):
                pi = list(range(8))
                rng.shuffle(pi)
                jobs.append(dict(family="single", placement_id=-1, placement=" ".join(tokens),
                                 pi="".join(map(str, pi)), in_V5=False, in_V7=False, in_V9=False))
    for index in range(n_bare):
        pi = list(range(8))
        if index:
            rng.shuffle(pi)
        jobs.append(dict(family="bare", placement_id=-1, placement="d d d d d d d d",
                         pi="".join(map(str, pi)), in_V5=False, in_V7=False, in_V9=False))
    for index, job in enumerate(jobs):
        job["index"] = index
    return jobs


def analyse(job: dict) -> list[dict]:
    rows = []
    pi = pi_from_string(job["pi"])
    for noise in ("standard", "noidle"):
        start = time.time()
        circuit = build(pi, job["placement"], 1e-3, noise)
        distance = exact_distance(circuit, 4, want_witness=False).distance
        model = ml.fault_model(circuit)
        check = ml.check_against_stim_dem(model, lambda p: build(pi, job["placement"], p, noise))
        decoder = ml.MinWeightDecoder(model)
        f = ml.exact_f(model, decoder.decode)
        row = dict(job, noise=noise, n_locations=model.n_locations, n_classes=model.n_classes - 1,
                   n_detectors=model.n_detectors, trivial_fraction=model.trivial_fraction(),
                   circuit_distance=distance, dem_set_equal=check["same_mechanism_set"],
                   dem_max_rel_diff=check["max_relative_probability_difference"],
                   mw_f1=f[1], mw_f2=f[2], mw_f3=f[3])
        if noise == "standard":
            bposd = ml.BpOsd(model, BPOSD_PRIOR)
            g = ml.exact_f(model, bposd.decode, max_weight=2)
            row.update(bposd_f1=g[1], bposd_f2=g[2])
        else:
            row.update(bposd_f1="", bposd_f2="")
        row["seconds"] = round(time.time() - start, 2)
        rows.append(row)
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--procs", type=int, default=6)
    parser.add_argument("--random", type=int, default=200)
    parser.add_argument("--valid", type=int, default=16)
    parser.add_argument("--single-per-window", type=int, default=2)
    parser.add_argument("--bare", type=int, default=8)
    parser.add_argument("--out", default=str(HERE / "results" / "census.csv"))
    args = parser.parse_args()
    jobs = sample_schedules(args.random, args.valid, args.single_per_window, args.bare)
    start = time.time()
    with Pool(args.procs) as pool:
        results = []
        for done, rows in enumerate(pool.imap_unordered(analyse, jobs), 1):
            results += rows
            if done % 20 == 0:
                print(f"{done}/{len(jobs)}  {time.time() - start:.0f} s", flush=True)
    results.sort(key=lambda row: (row["index"], row["noise"] != "standard"))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    meta = dict(seed=SEED, d=D, rounds=ROUNDS, bposd_prior=BPOSD_PRIOR, n_schedules=len(jobs),
                wall_seconds=round(time.time() - start, 1), procs=args.procs,
                stim=stim.__version__, numpy=np.__version__, args=dict(vars(args), out=out.name))
    out.with_suffix(".meta.json").write_text(json.dumps(meta, indent=1))
    print("wrote", out, meta["wall_seconds"], "s")


if __name__ == "__main__":
    main()
