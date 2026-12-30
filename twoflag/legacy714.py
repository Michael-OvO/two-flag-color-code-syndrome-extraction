"""The legacy714 encoding: the 714 placements covered by the earlier search.

The earlier C++ search (git tag ``archive/pre-cleanup``) covered 714 of the
954 placements and addressed a schedule by a single integer, its *config
index*::

    config_index = pair * 40320 + lehmer_rank(pi)

A *pair* puts each flag's two CNOTs into gaps between data CNOTs (gap g is
the slot after g data CNOTs, so gaps run from 0 to 8).  A flag occupies a gap
interval ``(first, second)`` with ``first < second``.  The 714 pairs are, in
index order:

* 630 standard pairs: two different intervals, flag 1 taking the
  lexicographically smaller one.  CNOTs that share a gap are ordered flag 1
  first, then flag 2.
* 84 twisted pairs ``((a, b), (b, c))``: the same intervals as the standard
  pair that touches at gap b, but in gap b flag 2 opens before flag 1 closes.

This module exists for the comparison with the earlier results (claims C4,
C5 and C25 of ``RESEARCH_LOG.md``).  ``data/legacy714/`` holds the complete
valid sets of the earlier search at d = 5 and d = 7.
"""
from __future__ import annotations

import gzip
from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING

from .permutations import N_PERMS
from .placements import N_DATA, placement_id

if TYPE_CHECKING:
    import numpy as np

N_GAPS = N_DATA + 1
NO_TWIST = -1
N_LEGACY714_PAIRS = 714
N_LEGACY714_SCHEDULES = N_LEGACY714_PAIRS * N_PERMS

DATA_DIR = Path(__file__).resolve().parent / "data" / "legacy714"

GapInterval = tuple[int, int]


@cache
def legacy_pairs() -> tuple[tuple[GapInterval, GapInterval, int], ...]:
    """The 714 triples ``(flag 1 interval, flag 2 interval, twist gap)``; twist gap -1 if untwisted."""
    intervals = [(a, b) for a in range(N_GAPS) for b in range(a + 1, N_GAPS)]
    standard = [(intervals[i], intervals[j], NO_TWIST)
                for i in range(len(intervals)) for j in range(i + 1, len(intervals))]
    twisted = [((a, b), (b, c), b)
               for a in range(N_GAPS) for b in range(a + 1, N_GAPS) for c in range(b + 1, N_GAPS)]
    return tuple(standard + twisted)


def legacy_sequence(pair: int) -> str:
    """Placement string of a legacy pair index."""
    flag1, flag2, twist = legacy_pairs()[pair]
    standard_order = ((flag1[0], "1"), (flag1[1], "1"), (flag2[0], "2"), (flag2[1], "2"))
    twisted_order = ((flag1[0], "1"), (flag2[0], "2"), (flag2[1], "2"), (flag1[1], "1"))
    events = []
    for gap in range(N_GAPS):
        order = twisted_order if gap == twist else standard_order
        events.extend(label for flag_gap, label in order if flag_gap == gap)
        if gap < N_DATA:
            events.append("D")
    return "".join(events)


@cache
def legacy_to_canonical() -> tuple[int, ...]:
    """Placement id of every legacy pair index (0..713)."""
    return tuple(placement_id(legacy_sequence(pair)) for pair in range(len(legacy_pairs())))


@cache
def canonical_to_legacy() -> dict[int, int]:
    """Legacy pair index of each of the 714 covered placement ids."""
    pair_of: dict[int, int] = {}
    for pair, pid in enumerate(legacy_to_canonical()):
        if pid in pair_of:
            raise AssertionError("legacy map is not injective")
        pair_of[pid] = pair
    return pair_of


def legacy_valid_indices(d: int) -> np.ndarray:
    """Sorted config indices of the schedules the earlier search found valid at d = 5 or 7.

    The files are gzipped ``numpy.packbits`` bitsets over all 714 * 40320
    config indices.
    """
    import numpy as np

    packed = gzip.decompress((DATA_DIR / f"legacy_d{d}_valid_bitset.bin.gz").read_bytes())
    bits = np.unpackbits(np.frombuffer(packed, dtype=np.uint8))[:N_LEGACY714_SCHEDULES]
    return np.flatnonzero(bits)
