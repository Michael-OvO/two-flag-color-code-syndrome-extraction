"""Settings scan on ONE schedule: Eq. (1) of the article, d = 5, three rounds, with idle errors.

For each decoder and setting: exact number of single faults and pairs of faults that are
decoded wrongly.  The minimum-weight decoder has zero.  The settings chosen here
(``CHOSEN`` in settings.py) are used unchanged for all other schedules and circuits.
Usage:  python tune.py [--procs 6]      [--only relay]
(one JSON line per setting and prior in results/tune.jsonl; existing lines are kept)
"""
from __future__ import annotations

import argparse
import json
import os

for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "RAYON_NUM_THREADS"):
    os.environ.setdefault(name, "1")

import declib as dl
import enumerate_sets as es

PRIORS = (1e-2, 1e-3, 3e-4, 1e-4, 1e-5, 1e-6, None)
GRID = {
    "bposd": [dict()],
    "tesseract": [
        dict(beam=None, no_revisit=False, pqlimit=10_000_000),           # no pruning at all
        dict(),                                                          # package default: beam 5
        dict(beam=0), dict(beam=1), dict(beam=2), dict(beam=10),
        dict(beam=15, climbing=True, orders=16, pqlimit=200_000),        # "short beam" of the package
        dict(beam=20, climbing=True, orders=21, pqlimit=1_000_000),      # "long beam" of the package
    ],
    "relay": [
        dict(),                                                          # sinter default of the package
        dict(stop_nconv=1), dict(stop_nconv=20), dict(num_sets=300, stop_nconv=100),
        dict(num_sets=1000, stop_nconv=1000),                            # as many solutions as possible
        dict(gamma0=0.65, pre_iter=80, num_sets=100),                    # README example
        dict(gamma0=0.0), dict(gamma0=0.9),
        dict(gamma=(0.0, 0.9)), dict(gamma=(-0.24, 0.3)), dict(gamma=(0.3, 0.9)), dict(gamma=(-0.8, 0.9)),
        dict(alpha=0.625), dict(alpha=0.9), dict(alpha=1.0),
        dict(pre_iter=200, set_max_iter=200),
    ] + [dict(num_sets=300, stop_nconv=100, **extra) for extra in (
        dict(gamma=(0.0, 0.9)), dict(gamma=(-0.8, 0.9)), dict(gamma=(-0.24, 0.3)), dict(gamma0=0.9),
        dict(alpha=0.625), dict(alpha=0.9), dict(set_max_iter=20), dict(set_max_iter=200))],
    "frontier": [dict(beta=beta, **extra) for beta in (0.75, 0.0) for extra in (
        dict(),                                                          # package default (beta = 0.75)
        dict(screen=None),
        dict(screen=5.0), dict(screen=10.0),
        dict(screen=None, deltas=(6.0, 13.0)),
        dict(screen=None, deltas=(22.0, 40.0)),
        dict(screen=None, deltas=(40.0, 80.0)),
        dict(screen=None, deltas=(40.0, 80.0), K=262144),                # practically no pruning
        dict(screen=None, K=256), dict(screen=None, K=32),
        dict(screen=None, block_size=1),
    )],
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--procs", type=int, default=6)
    parser.add_argument("--only", default=None, help="decoder names, comma separated")
    parser.add_argument("--out", default=str(dl.HERE / "results" / "tune.jsonl"))
    args = parser.parse_args()
    es.FAULTS = dl.fault_table(dl.memory_circuit(5, p=1e-3, **dl.EQ1))
    es.SETS = dl.FaultSets(es.FAULTS, 2)
    done = set()
    if os.path.exists(args.out):
        done = {json.dumps([r["decoder"], r["settings"], r["prior"]]) for r in map(json.loads, open(args.out))}
    for name in GRID:
        for settings in GRID[name] if args.only is None or name in args.only.split(",") else ():
            for prior in PRIORS:
                if json.dumps([name, settings, prior]) in done:
                    continue
                prediction, ms = es.decode_all(name, prior, settings, args.procs, chunk=100)
                r = es.SETS.count_failures(prediction)
                row = dict(decoder=name, settings=settings, prior=prior, singles=r[1], pairs=r[2], ms_per_syndrome=round(ms, 3))
                with open(args.out, "a") as handle:
                    handle.write(json.dumps(row) + "\n")
                print(f"{name:10s} prior {str(prior):6s} singles {r[1]['failing_sets']:5d} pairs {r[2]['failing_sets']:8d} "
                      f"give-up syndromes {r[2]['give_up_syndromes']:6d} {ms:7.3f} ms  {settings}", flush=True)


if __name__ == "__main__":
    main()
