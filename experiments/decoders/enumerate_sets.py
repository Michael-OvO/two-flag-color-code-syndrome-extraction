"""Exact enumeration: which sets of at most (d-1)/2 faults does each decoder get wrong?

A *unit* is one circuit (schedule, distance, noise model, variant).  For each unit every
decoder of ``settings.CHOSEN`` decodes every distinct syndrome of 1, 2 (and at d = 7: 3) faults.

  variants   own      flags on the X-type gadgets only, the detectors of experiments/memory
             XZ       flags on both types of gadget, the same detectors
             XZall    flags on both types of gadget, every detector of the circuit
             XZ_X     the same circuit in the X basis: data in |+>, observable X^n, the X syndromes
                      and the flags of the Z-type gadgets
  schedules  Eq. (1) of the article, and the distance-preserving schedules of the census in
             experiments/memory (d = 5: 49, d = 7: 16)

Usage:  python enumerate_sets.py --d 5 --variant own [--schedules all|eq1|N] [--shard i/n]
                                 [--only 'name;name'] [--skip 'name'] [--priors 1e-5,uniform] [--procs 48] [--out results/enum_x.jsonl]
One JSON line per unit and decoder.  Lines already in the output are not computed again.
"""
from __future__ import annotations

import argparse
import csv
import json
import multiprocessing
import os
import time

for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "RAYON_NUM_THREADS"):
    os.environ.setdefault(name, "1")

import numpy as np

import declib as dl
from settings import CHOSEN

VARIANTS = {"own": dict(flagged="own", detectors="sector"), "XZ": dict(flagged="XZ", detectors="sector"),
            "XZall": dict(flagged="XZ", detectors="all"), "XZ_X": dict(flagged="XZ", detectors="sector", basis="X")}


def schedules(d: int, which: str) -> list[dict]:
    """Eq. (1) first, then the census schedules whose exact circuit distance is d."""
    out = [dict(label="Eq1", **dl.EQ1)]
    file = dl.REPO / "experiments" / "memory" / "results" / ("census.csv" if d == 5 else "census_d7.csv")
    for row in csv.DictReader(open(file)):
        if row["noise"] == "standard" and int(row["circuit_distance"]) == d:
            out.append(dict(label=f"{row['family']}-{row['index']}", placement=row["placement"], pi=row["pi"]))
    return out[:1] if which == "eq1" else out if which == "all" else out[:1 + int(which)]


# the parent builds the unit; the forked workers inherit it
FAULTS = SETS = DECODER = None


def _start(decoder, prior, options):
    global DECODER
    DECODER = dl.make(decoder, FAULTS, prior, **options)


def _decode(span):
    start = time.process_time()
    prediction = DECODER.decode(dl.unpack(SETS.unique[span[0]: span[1]], FAULTS.n_detectors))
    return span[0], prediction, time.process_time() - start


def decode_all(decoder, prior, options, procs, chunk):
    n = len(SETS.unique)
    prediction, seconds = np.full(n, -1, dtype=np.int8), 0.0
    context = multiprocessing.get_context("fork")
    with context.Pool(procs, initializer=_start, initargs=(decoder, prior, options)) as pool:
        for start, part, used in pool.imap_unordered(_decode, [(i, min(i + chunk, n)) for i in range(0, n, chunk)]):
            prediction[start: start + len(part)] = part
            seconds += used
    assert (prediction >= 0).all()
    return prediction, 1000 * seconds / n


def main():
    global FAULTS, SETS
    parser = argparse.ArgumentParser()
    parser.add_argument("--d", type=int, required=True)
    parser.add_argument("--variant", choices=VARIANTS, required=True)
    parser.add_argument("--noise", default="standard,noidle")
    parser.add_argument("--schedules", default="all")
    parser.add_argument("--max-weight", type=int, default=None)
    parser.add_argument("--only", default=None, help="labels of settings.CHOSEN, separated by semicolons")
    parser.add_argument("--skip", default="", help="labels to leave out, separated by semicolons")
    parser.add_argument("--priors", default=None, help="e.g. 1e-5,uniform; default: the priors of settings.CHOSEN")
    parser.add_argument("--shard", default="0/1")
    parser.add_argument("--procs", type=int, default=6)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    max_weight = args.max_weight or (args.d - 1) // 2
    index, n = map(int, args.shard.split("/"))
    done = set()
    if os.path.exists(args.out):
        done = {(r["label"], r["noise"], r["decoder"], r["prior"]) for r in map(json.loads, open(args.out))}
    units = [(s, noise) for s in schedules(args.d, args.schedules) for noise in args.noise.split(",")][index::n]
    priors = None if args.priors is None else [None if p == "uniform" else float(p) for p in args.priors.split(",")]
    configurations = [(label, c, prior) for label, c in CHOSEN.items() for prior in priors or c["priors"]
                      if (args.variant in c["variants"] if args.only is None else label in args.only.split(";"))
                      and label not in args.skip.split(";")]
    for schedule, noise in units:
        todo = [c for c in configurations if (schedule["label"], noise, c[0], c[2]) not in done]
        if not todo:
            continue
        FAULTS = dl.fault_table(dl.memory_circuit(args.d, schedule["placement"], schedule["pi"], 1e-3, noise=noise,
                                                  **VARIANTS[args.variant]))
        SETS = dl.FaultSets(FAULTS, max_weight)
        reference = dl.LookupTable(FAULTS, max_weight, SETS)
        assert np.array_equal(np.arange(len(SETS.unique)), np.sort(list(reference.keys.values())))
        exact = SETS.count_failures((reference.table[:, 1] > reference.table[:, 0]).astype(np.int8))
        common = dict(schedule, d=args.d, noise=noise, variant=args.variant, n_detectors=FAULTS.n_detectors,
                      n_locations=FAULTS.n_locations, n_classes=FAULTS.n_classes - 1, n_syndromes=len(SETS.unique))
        for label, c, prior in todo:
            start = time.time()
            prediction, ms = decode_all(c["decoder"], prior, c["options"], args.procs,
                                        chunk=max(50, min(2000, len(SETS.unique) // (8 * args.procs))))
            result = SETS.count_failures(prediction)
            row = dict(common, decoder=label, prior=prior, by_weight=result,
                       minimum_weight_failing_sets={w: exact[w]["failing_sets"] for w in exact},
                       ms_per_syndrome=round(ms, 4), wall=round(time.time() - start, 1))
            with open(args.out, "a") as handle:
                handle.write(json.dumps(row) + "\n")
            print(schedule["label"], noise, args.variant, label, prior,
                  {w: result[w]["failing_sets"] for w in result}, f"{ms:.3f} ms, {row['wall']} s", flush=True)


if __name__ == "__main__":
    main()
