"""Main experiment: logical error rate versus p for representative gadgets.

Representatives are taken from the census sample by a rule fixed in advance: the first
schedule, in sample order, of each class (``REPRESENTATIVES``).  For each of them and
for both noise models this computes

  * minimum-weight decoder: exact f_1..f_3, Monte Carlo f_4..f_6 (random fault sets);
  * BP+OSD (prior p = 1e-4): exact f_1, f_2, Monte Carlo f_3..f_6;
  * direct Monte Carlo of the Stim circuit at several p, the same shots decoded by the
    minimum-weight decoder and by BP+OSD (prior = the actual p).

Usage:  python run_main.py [--procs 6] [--scale 1.0]     (writes results/main.json)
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

import memlib as ml
from census import BPOSD_PRIOR, SEED, build
from twoflag_stim.placements import pi_from_string

HERE = Path(__file__).resolve().parent

# label -> (family in census.csv, circuit distance required or None)
REPRESENTATIVES = {
    "2F-V9": ("V9", None),
    "2F-V7": ("V7minusV9", None),
    "2F-V5": ("V5minusV7", None),
    "2F-D4": ("random", 4),
    "2F-D3": ("random", 3),
    "2F-D2": ("random", 2),
    "1F-D4": ("single", 4),
    "1F-D3": ("single", 3),
    "bare": ("bare", None),
}
# p -> shots of the direct Monte Carlo
DIRECT = {
    "standard": {5e-5: 100_000_000, 1e-4: 50_000_000, 2e-4: 20_000_000, 5e-4: 5_000_000, 1e-3: 1_000_000},
    "noidle": {2e-4: 100_000_000, 5e-4: 40_000_000, 1e-3: 10_000_000, 2e-3: 2_000_000, 4e-3: 400_000},
}
MW_SAMPLES = {4: 1_000_000, 5: 200_000, 6: 40_000}
BPOSD_SAMPLES = {3: 400_000, 4: 200_000, 5: 100_000, 6: 40_000}
CHUNK = 2_000_000


def representatives() -> list[dict]:
    with open(HERE / "results" / "census.csv") as handle:
        rows = [row for row in csv.DictReader(handle) if row["noise"] == "standard"]
    chosen = []
    for label, (family, distance) in REPRESENTATIVES.items():
        for row in rows:
            if row["family"] == family and (distance is None or int(row["circuit_distance"]) == distance):
                chosen.append(dict(label=label, family=family, placement=row["placement"], pi=row["pi"],
                                   census_index=int(row["index"]), in_V5=row["in_V5"], in_V7=row["in_V7"],
                                   in_V9=row["in_V9"], circuit_distance=int(row["circuit_distance"])))
                break
    return chosen


def sample_counts(circuit: stim.Circuit, shots: int, seed: int):
    """(unique keys, counts): key = detector bits | observable << 63."""
    assert circuit.num_detectors <= 63 and circuit.num_observables == 1
    sampler = circuit.compile_detector_sampler(seed=seed)
    keys = np.zeros(0, dtype=np.uint64)
    counts = np.zeros(0, dtype=np.int64)
    done = 0
    while done < shots:
        n = min(CHUNK, shots - done)
        detectors, observable = sampler.sample(n, separate_observables=True, bit_packed=True)
        padded = np.zeros((n, 8), dtype=np.uint8)
        padded[:, : detectors.shape[1]] = detectors
        chunk = padded.view("<u8").ravel() | (observable[:, 0].astype(np.uint64) << np.uint64(63))
        unique, c = np.unique(chunk, return_counts=True)
        merged, inverse = np.unique(np.concatenate([keys, unique]), return_inverse=True)
        counts = np.bincount(inverse, weights=np.concatenate([counts, c]), minlength=len(merged)).astype(np.int64)
        keys = merged
        done += n
    return keys, counts


def run_unit(job: dict) -> dict:
    start = time.time()
    scale = job["scale"]
    pi = pi_from_string(job["pi"])
    noise = job["noise"]
    builder = lambda p: build(pi, job["placement"], p, noise)   # noqa: E731
    model = ml.fault_model(builder(1e-3))
    rng = np.random.default_rng([SEED, job["census_index"], 0 if noise == "standard" else 1])
    out = dict(job, n_locations=model.n_locations, n_classes=model.n_classes - 1,
               n_detectors=model.n_detectors, trivial_fraction=model.trivial_fraction())

    mw = ml.MinWeightDecoder(model)
    out["mw_exact_f"] = ml.exact_f(model, mw.decode)
    out["mw_sampled_f"] = [ml.sample_f(model, mw.decode, w, int(n * scale), rng) for w, n in MW_SAMPLES.items()]
    out["seconds_mw_subset"] = round(time.time() - start, 1)

    t = time.time()
    bposd = ml.BpOsd(model, BPOSD_PRIOR)
    out["bposd_parameters"] = bposd.parameters
    out["bposd_exact_f"] = ml.exact_f(model, bposd.decode, max_weight=2)
    out["bposd_sampled_f"] = [ml.sample_f(model, bposd.decode, w, int(n * scale), rng) for w, n in BPOSD_SAMPLES.items()]
    out["seconds_bposd_subset"] = round(time.time() - t, 1)

    out["direct"] = []
    for index, (p, shots) in enumerate(DIRECT[noise].items()):
        t = time.time()
        shots = int(shots * scale)
        keys, counts = sample_counts(builder(p), shots, seed=SEED + 1000 * job["census_index"] + 10 * index + (noise == "noidle"))
        syndrome = keys & ml.DET_MASK
        actual = (keys >> np.uint64(63)).astype(np.int8)
        prediction, weight = mw.decode(syndrome, return_weight=True)
        give_up = prediction == ml.MinWeightDecoder.GIVE_UP
        wrong = (prediction != actual) & ~give_up
        prediction_bposd = ml.BpOsd(model, p).decode(syndrome)
        out["direct"].append(dict(
            p=p, shots=shots, distinct_outcomes=int(len(keys)),
            mw_wrong=int(counts[wrong].sum()), mw_give_up=int(counts[give_up].sum()),
            bposd_wrong=int(counts[prediction_bposd != actual].sum()),
            undecoded_flips=int(counts[actual == 1].sum()),
            shots_by_min_weight={int(w): int(counts[weight == w].sum()) for w in np.unique(weight)},
            seconds=round(time.time() - t, 1)))
    out["seconds"] = round(time.time() - start, 1)
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--procs", type=int, default=6)
    parser.add_argument("--scale", type=float, default=1.0, help="multiplies every sample size")
    parser.add_argument("--out", default=str(HERE / "results" / "main.json"))
    parser.add_argument("--only", default="", help="comma-separated labels")
    args = parser.parse_args()
    jobs = [dict(rep, noise=noise, scale=args.scale) for rep in representatives() for noise in ("standard", "noidle")
            if not args.only or rep["label"] in args.only.split(",")]
    start = time.time()
    results = []
    with Pool(args.procs) as pool:
        for result in pool.imap_unordered(run_unit, jobs):
            results.append(result)
            print(f"{result['label']:6s} {result['noise']:8s} {result['seconds']:7.1f} s", flush=True)
    order = list(REPRESENTATIVES)
    results.sort(key=lambda r: (order.index(r["label"]), r["noise"] != "standard"))
    meta = dict(seed=SEED, wall_seconds=round(time.time() - start, 1), procs=args.procs, scale=args.scale,
                stim=stim.__version__, numpy=np.__version__, direct=DIRECT, mw_samples=MW_SAMPLES,
                bposd_samples=BPOSD_SAMPLES, bposd_prior_subset=BPOSD_PRIOR)
    Path(args.out).write_text(json.dumps(dict(meta=meta, results=results), indent=1))
    print("wrote", args.out, meta["wall_seconds"], "s")


if __name__ == "__main__":
    main()
