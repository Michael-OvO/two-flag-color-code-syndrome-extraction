"""Fact (twenty-one subsets) of 09_sufficiency.tex: which subsets of the ancilla faults decide a schedule.

A subset J of the 12 location columns of a gadget leaves a data error E(J) and raises flags F(J); its faults cost
|J| + |F(J)|.  It produces a 4-set Y of the octagon with |J| + |F(J)| + |E(J) + Y| faults, data errors included.
For every placement P and every division {Y, Y + 1} of the CNOT positions into two 4-sets the script compares
  - the minimum over all 2^12 subsets and both sets of the division, and
  - the same minimum over the 21 subsets with positions in 2..10, neighbours at least 3 apart, and an odd number of
    even positions,
and checks that one is below four iff the other is.  The verdicts for all data orders follow by relabeling.  Then it
classifies all 954 x 8! schedules with the 21 subsets alone, for a whole patch and for one octagon at a time, and once
more with the allowed triples of positions, the form in which compact_sweep.cpp uses the critical patterns."""
from itertools import combinations

import numpy as np

from common import IDENTITY, Report, all_perms, canonical_placements, events, load_valid, suffix_columns
from critical_patterns import PAIRS, critical_words, family

EVENTS = 12
SUBSETS = [sum(1 << k for k in c) for size in (1, 2, 3) for c in combinations(range(2, 11), size)
           if all(b - a >= 3 for a, b in zip(c, c[1:])) and sum(k % 2 == 0 for k in c) % 2]


def subset_effects(placement: str):
    """(E(J), |J| + |F(J)|) for all 2^12 subsets J of the location columns, J as a bit mask."""
    data, flags = np.zeros(1, dtype=np.int64), np.zeros(1, dtype=np.int64)
    for data_mask, flag_mask in suffix_columns(events(IDENTITY, placement)):
        data, flags = np.concatenate([data, data ^ data_mask]), np.concatenate([flags, flags ^ flag_mask])
    return data, np.bitwise_count(np.arange(1 << EVENTS)).astype(np.int64) + np.bitwise_count(flags)


def produced(data, cost) -> int:
    """35-bit word: division i has bit i iff one of its two sets is produced by fewer than four faults."""
    word = 0
    for i, y in enumerate(PAIRS):
        distance = np.bitwise_count(data ^ y).astype(np.int64)
        word |= int((cost + np.minimum(distance, 8 - distance)).min() < 4) << i
    return word


TRIPLES = [sum(1 << k for k in c) for c in combinations(range(8), 3)]
# complements of the five-element sets of Theorem T9; a schedule is valid iff the positions of each are allowed
REQUIRED = {5: ((3, 5, 7),), 7: ((3, 5, 7), (3, 5, 6), (2, 4, 6)), 9: ((3, 5, 7), (3, 5, 6), (2, 4, 6), (2, 4, 7))}


def allowed_triples(word: int) -> np.ndarray:
    """[256] bool: 3-sets of positions that are in neither half of a marked division."""
    halves = [h for i, y in enumerate(PAIRS) if word >> i & 1 for h in (int(y), 255 ^ int(y))]
    table = np.zeros(256, dtype=bool)
    table[[t for t in TRIPLES if all(t & ~h for h in halves)]] = True
    return table


def main() -> int:
    report = Report("ancilla_subsets")
    placements, perms = canonical_placements(), all_perms()
    report.check("number of subsets by size", [sum(j.bit_count() == s for j in SUBSETS) for s in (1, 2, 3)] == [5, 12, 4],
                 f"{len(SUBSETS)} subsets")
    full, few = [], []
    for placement in placements:
        data, cost = subset_effects(placement)
        full.append(produced(data, cost))
        few.append(produced(data[SUBSETS], cost[SUBSETS]))
    report.check("the 21 subsets mark the same divisions as all 4096", full == few,
                 f"{len(placements)} placements x {len(PAIRS)} divisions")
    marks = np.array(few, dtype=np.uint64)
    tables = [allowed_triples(word) for word in few]
    report.note("different_words_of_placements", len(set(few)))

    def valid(patterns) -> np.ndarray:
        """[placement, data order]: no critical pattern is produced by fewer than four faults."""
        return (marks[:, None] & critical_words(patterns, perms)[None, :]) == 0

    orders = [tuple(p) for p in perms.tolist()]
    for d, families in ((5, (0,)), (7, (1, 2)), (9, (1, 3))):
        ok = valid(set().union(*(family(m) for m in families)))
        found = {(p, orders[i]) for p, row in enumerate(ok) for i in np.flatnonzero(row).tolist()}
        report.check(f"d = {d}: the 21 subsets give the certified list", found == set(load_valid(d)), f"{len(found)} schedules")
        positions = np.argsort(perms, axis=1)
        triples = [(1 << positions[:, list(t)]).sum(axis=1) for t in REQUIRED[d]]
        by_triples = np.array([np.logical_and.reduce([table[t] for t in triples]) for table in tables])
        report.check(f"d = {d}: the allowed triples give the same schedules", bool((by_triples == ok).all()),
                     f"{len(REQUIRED[d])} triples for each data order")
    single = [int(valid(family(m)).sum()) for m in range(4)]
    report.check("one octagon: as many schedules for a family as for its reflection",
                 single[0] == single[2] and single[1] == single[3], str(single))
    report.note("schedules_boundary_octagon", single[0])
    report.note("schedules_interior_octagon", single[1])
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
