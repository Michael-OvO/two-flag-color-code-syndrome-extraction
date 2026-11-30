"""Schedules to test: the valid lists of the twoflag sweep (read-only) and random samples."""
from __future__ import annotations

import gzip
from pathlib import Path

import numpy as np

from .placements import canonical_placements

REPO = Path(__file__).resolve().parents[3]
TWOFLAG_RESULTS = REPO / "twoflag" / "results"


def load_valid(d: int):
    """The valid schedules of the sweep at distance d as (placement id, pi) pairs,
    in file order; None if the result file is absent."""
    path = TWOFLAG_RESULTS / f"d{d}_valid.csv.gz"
    if not path.exists():
        return None
    out = []
    with gzip.open(path, "rt") as f:
        next(f)                                     # header
        for line in f:
            placement_id, _, pi = line.strip().split(",")
            out.append((int(placement_id), tuple(int(ch) for ch in pi)))
    return out


def random_schedules(count: int, gen: np.random.Generator):
    """``count`` uniformly random schedules as (pi, placement string) pairs."""
    placements = canonical_placements()
    out = []
    for _ in range(count):
        pi = tuple(int(x) for x in gen.permutation(8))
        out.append((pi, placements[int(gen.integers(len(placements)))]))
    return out
