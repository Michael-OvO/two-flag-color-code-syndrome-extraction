"""Logical error rates by direct sampling (Monte Carlo), the same shots for every decoder.

The Stim circuit is sampled, equal detector patterns are counted, and every distinct pattern is
decoded once by each decoder of ``settings.CHOSEN`` with prior = the actual p (with --uniform: the
same prior for every class of faults, whatever p is).  Reference: the exact minimum-weight decoder of
experiments/memory (at most 63 detectors).  In the variant ``XZall`` the full detector pattern is
sampled; the decoders of the variants ``own``/``XZ`` see only the detectors of their sector.
Intervals: 95 % Wilson.  Usage:
    python sample.py --d 5 --variant own --noise standard [--p 1e-3] [--scale 1] [--procs 48] [--only 'name;name'] [--uniform] --out results/sample_x.jsonl
"""
from __future__ import annotations

import argparse
import json
import multiprocessing
import os
import time

for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "RAYON_NUM_THREADS"):
    os.environ.setdefault(name, "1")

import numpy as np

import declib as dl
import memlib as ml
from enumerate_sets import VARIANTS, schedules
from settings import CHOSEN

SEED = 20261230
SHOTS = {
    (5, "standard"): {5e-5: 100_000_000, 1e-4: 40_000_000, 3e-4: 4_000_000, 1e-3: 400_000},
    (5, "noidle"): {2e-4: 100_000_000, 5e-4: 20_000_000, 1e-3: 5_000_000, 3e-3: 400_000},
    (7, "standard"): {3e-4: 50_000_000, 5e-4: 10_000_000, 1e-3: 1_000_000, 2e-3: 100_000},
    (7, "noidle"): {1e-3: 50_000_000, 2e-3: 5_000_000, 4e-3: 500_000},
}
CHUNK = 500_000
DECODER = PATTERNS = CIRCUIT = SECTOR = None


def _sample(job):
    seed, shots = job
    sampler = CIRCUIT.compile_detector_sampler(seed=seed)
    detectors, observables = sampler.sample(shots, separate_observables=True)
    words = dl.pack(np.concatenate([detectors, observables], axis=1).astype(np.uint8))
    unique, inverse = dl.unique_rows(words)
    return unique, np.bincount(inverse)


def merge(parts):
    words = np.concatenate([w for w, _ in parts])
    counts = np.concatenate([c for _, c in parts])
    unique, inverse = dl.unique_rows(words)
    return unique, np.bincount(inverse, weights=counts).astype(np.int64)


def _start(build):
    global DECODER
    DECODER = build()


def _decode(span):
    start = time.process_time()
    out = DECODER.decode(PATTERNS[span[0]: span[1]])
    return span[0], out, time.process_time() - start


def main():
    global CIRCUIT, PATTERNS
    parser = argparse.ArgumentParser()
    parser.add_argument("--d", type=int, required=True)
    parser.add_argument("--variant", choices=VARIANTS, required=True)
    parser.add_argument("--noise", required=True)
    parser.add_argument("--schedule", type=int, default=0, help="index in enumerate_sets.schedules; 0 is Eq. (1)")
    parser.add_argument("--p", type=float, default=None)
    parser.add_argument("--scale", type=float, default=1.0)
    parser.add_argument("--procs", type=int, default=6)
    parser.add_argument("--only", default=None)
    parser.add_argument("--uniform", action="store_true", help="uniform priors instead of prior = p")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    schedule = schedules(args.d, "all")[args.schedule]
    fork = multiprocessing.get_context("fork")
    kw = dict(d=args.d, placement=schedule["placement"], pi=schedule["pi"], noise=args.noise)
    full = dl.fault_table(dl.memory_circuit(p=1e-3, **kw, **VARIANTS[args.variant]))
    kinds = np.array([c[0] for c in full.coordinates])
    in_sector = np.isin(kinds, (0, 1))
    sector = dl.fault_table(dl.memory_circuit(p=1e-3, **kw, flagged=VARIANTS[args.variant]["flagged"], detectors="sector"))
    for p, shots in SHOTS[args.d, args.noise].items():
        if args.p is not None and p != args.p:
            continue
        shots = int(shots * args.scale)
        CIRCUIT = dl.memory_circuit(p=p, **kw, **VARIANTS[args.variant])
        variant_id = list(VARIANTS).index(args.variant)
        root = np.random.SeedSequence([SEED, args.d, variant_id, args.noise == "noidle", round(p * 1e7), args.schedule])
        sizes = [CHUNK] * (shots // CHUNK) + ([shots % CHUNK] if shots % CHUNK else [])
        jobs = list(zip((int(s.generate_state(1, np.uint64)[0] >> 1) for s in root.spawn(len(sizes))), sizes))
        start = time.time()
        with fork.Pool(args.procs) as pool:
            parts, merged = [], None
            for part in pool.imap_unordered(_sample, jobs):
                parts.append(part)
                if len(parts) >= 40:
                    parts = [merge(parts)]
            words, counts = merge(parts)
        bits = dl.unpack(words, full.n_detectors + 1)
        actual, detectors = bits[:, -1].astype(np.int8), bits[:, :-1]
        print(f"p={p:g}: {shots} shots, {len(words)} distinct patterns, {time.time() - start:.0f} s", flush=True)

        chosen = [("minimum weight", "own", lambda: dl.MemlibTable(sector), None)] if sector.n_detectors <= 63 else []
        for label, c in CHOSEN.items():
            if label not in args.only.split(";") if args.only else not c["variants"]:
                continue
            uses_all = "XZall" in c["variants"] and "own" not in c["variants"]
            if uses_all and args.variant != "XZall":
                continue
            faults = full if uses_all else sector
            prior, name = (None, label + ", uniform prior") if args.uniform else (p, label)
            chosen.append((name, "all" if uses_all else "own",
                           lambda c=c, faults=faults, prior=prior: dl.make(c["decoder"], faults, prior, **c["options"]), prior))
            if args.variant == "XZall" and not uses_all and "XZall" in (c["variants"] or ("XZall",)):
                chosen.append((name + " [all detectors]", "all",
                               lambda c=c, prior=prior: dl.make(c["decoder"], full, prior, **c["options"]), prior))
        predictions = {}
        for label, view, build, prior in chosen:
            t0 = time.time()
            seen = detectors if view == "all" else detectors[:, in_sector]
            PATTERNS_packed, inverse = dl.unique_rows(dl.pack(seen))
            PATTERNS = dl.unpack(PATTERNS_packed, seen.shape[1])
            n = len(PATTERNS)
            chunk = max(20, min(2000, n // (8 * args.procs) + 1))
            out, seconds = np.empty(n, dtype=np.int8), 0.0
            with fork.Pool(args.procs, initializer=_start, initargs=(build,)) as pool:
                for s, part, used in pool.imap_unordered(_decode, [(i, min(i + chunk, n)) for i in range(0, n, chunk)]):
                    out[s: s + len(part)] = part
                    seconds += used
            wrong = out[inverse] != actual
            predictions[label] = wrong
            failures = int(counts[wrong].sum())
            low, high = ml.wilson(failures, shots)
            reference = predictions.get("minimum weight")
            row = dict(schedule, d=args.d, variant=args.variant, noise=args.noise, p=p, shots=shots, decoder=label,
                       detectors_used=view, prior=prior, failures=failures,
                       give_ups=int(counts[out[inverse] == dl.GIVE_UP].sum()), rate=failures / shots, low=low, high=high,
                       distinct=n, ms_per_distinct=round(1000 * seconds / n, 4), wall=round(time.time() - t0, 1))
            if reference is not None:   # paired comparison on the same shots
                row.update(only_this_fails=int(counts[wrong & ~reference].sum()),
                           only_reference_fails=int(counts[~wrong & reference].sum()))
            with open(args.out, "a") as handle:
                handle.write(json.dumps(row) + "\n")
            print(f"   {label:32s} {failures:8d}  {row['rate']:.3e} [{low:.3e}, {high:.3e}]  give-ups {row['give_ups']}"
                  f"  {row['ms_per_distinct']} ms  {row['wall']} s", flush=True)


if __name__ == "__main__":
    main()
