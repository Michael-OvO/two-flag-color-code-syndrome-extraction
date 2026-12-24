"""Size of the pruned problem in the fast search (article, section on the fast search).

For every valid schedule at d = 9 and every octagon: how many of the 256 error
patterns survive the pruning, and how many different keys they have.  Writes
search_numbers.json next to this file; make_values.py reads it.

    python paper/scripts/measure_search.py        # about one minute
"""
from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from twoflag.schedule import Schedule  # noqa: E402
from twoflag.verify import Verifier  # noqa: E402

D = 9


def main() -> None:
    verifier = Verifier.for_distance(D)
    with gzip.open(ROOT / f"certify/results/d{D}_valid.txt.gz", "rt") as handle:
        lines = handle.read().split("\n")[:-1]
    keys = [np.asarray(k) for k in verifier.block_keys]
    completion = [np.array([verifier.fixed_cost[int(k)] for k in block]) for block in keys]
    sizes: dict[bytes, list[int]] = {}
    n_patterns: list[int] = []
    for line in lines:
        placement, pi = line.split()[:2]
        kappa = verifier.kappa(Schedule(tuple(map(int, pi)), placement))
        if kappa.tobytes() in sizes:
            continue
        kept = [(kappa < D) & (kappa < cost) for cost in completion]
        for mask in kept:
            mask[0] = False
        sizes[kappa.tobytes()] = [len(set(block[mask].tolist())) for block, mask in zip(keys, kept)]
        n_patterns += [int(mask.sum()) for mask in kept]
        assert sizes[kappa.tobytes()] == [len(m) for m in verifier.block_moves(kappa)]
    flat = [n for counts in sizes.values() for n in counts]
    result = {"distance": D, "valid_schedules": len(lines), "distinct_tables": len(sizes), "octagons": len(keys),
              "patterns_min": min(n_patterns), "patterns_max": max(n_patterns),
              "keys_min": min(flat), "keys_max": max(flat)}
    out = Path(__file__).with_name("search_numbers.json")
    out.write_text(json.dumps(result, indent=1) + "\n")
    print(result)


if __name__ == "__main__":
    main()
