"""Corollary (critical patterns) and Fact (one evaluation for all gadgets) of 08_alldistances.tex.

A critical pattern of an octagon is a set of four of its qubits in which a logical operator of weight d meets
the octagon.  This script checks for d = 5, 7, 9 and every octagon, from the check supports alone:
  (a) the critical patterns, read off all logical operators of weight d, are the 4-sets with eta_d = d - 4 and
      are the family Y_m that Theorem T9 assigns to the octagon;
  (b) d - eta_d(E) = max over the critical patterns Y of 4 - |E + Y|;
  (c) up to complement there are 5, 12 and 14 of them on the whole patch;
  (d) the minimum of the reduction theorem is d when every octagon has the toll table d - eta_d(E; b), and
      d - 1 when one such toll is lowered by one.
It then classifies all 954 x 8! schedules by the critical patterns.  For a placement P one 35-bit word marks the
complementary pairs of 4-sets of CNOT positions that fewer than four faults leave; for a data order pi another
word marks the pairs that pi maps to critical patterns.  The schedule passes iff the two words are disjoint.
  (e) the schedules that pass are the listed valid schedules for d = 5, 7, 9."""
from itertools import combinations

import numpy as np

from common import (LOGICAL_KEY, Code, Report, all_perms, base_kappa, canonical_placements, load_valid, mu_table,
                    perm_pattern_matrix, span_array)

PATTERNS = np.arange(256)
SIZE = np.bitwise_count(PATTERNS).astype(np.int64)
PAIRS = [sum(1 << k for k in (0, *rest)) for rest in combinations(range(1, 8), 3)]      # 4-sets with label 0
PAIR_INDEX = {pattern: i for i, y in enumerate(PAIRS) for pattern in (y, y ^ 255)}


def family(m: int) -> set:
    """The set Y_m of Theorem T9 as bit patterns."""
    mask = lambda labels: sum(1 << k for k in labels)
    tau, rho = {6: 7, 7: 6}, {k: k ^ 1 for k in range(8)}
    sets = [set(c) for c in combinations((0, 1, 2, 4, 6), 4)]
    if m % 2:
        sets += [{tau.get(k, k) for k in y} for y in sets]
    if m >= 2:
        sets = [{rho[k] for k in y} for y in sets]
    return {mask(y) for y in sets} | {255 ^ mask(y) for y in sets}


def crossings(code: Code, d: int) -> list[set]:
    """For every octagon the patterns in which the logical operators of weight d meet it."""
    checks = [sum(1 << q for q in support) for support in code.checks]
    logicals = span_array(checks).astype(np.uint64) ^ np.uint64((1 << code.n) - 1)     # odd kernel vectors
    weight = np.bitwise_count(logicals)
    assert weight.min() == d
    shortest = [int(x) for x in logicals[weight == d]]
    return [{sum((x >> q & 1) << k for k, q in enumerate(code.checks[row])) for x in shortest} for row in code.w8]


def evaluate(code: Code, mu: np.ndarray, tolls: list) -> int:
    """The minimum of the reduction theorem over all pattern tuples, by a full table over the keys."""
    cost, keys = mu.astype(np.uint8), np.arange(len(mu))
    for row, toll in zip(code.w8, tolls):
        block, best = code.block_keys(row), cost.copy()
        for E in range(1, 128):                                         # E and its complement have one key
            t = min(toll[E], toll[E ^ 255])
            if t < min(SIZE[E], 8 - SIZE[E]):                           # otherwise data errors are as cheap
                np.minimum(best, cost[keys ^ block[E]] + np.uint8(t), out=best)
        cost = best
    return int(cost[LOGICAL_KEY])


def word(patterns) -> int:
    return sum(1 << i for i in {PAIR_INDEX[int(y)] for y in patterns})


def cheap_word(placement: str) -> int:
    """The 4-sets of CNOT positions that fewer than four faults leave, data errors included."""
    kappa = base_kappa(placement).astype(np.int64)
    return word(y for y in PAIR_INDEX if (kappa + SIZE[PATTERNS ^ y]).min() < 4)


def critical_words(patterns: set, perms: np.ndarray) -> np.ndarray:
    """For every data order pi the 4-sets of positions T with pi T critical."""
    image = perm_pattern_matrix(perms)                                   # [order, T] = pi T
    is_critical = np.isin(PATTERNS, list(patterns))
    words = np.zeros(len(perms), dtype=np.uint64)
    for i, y in enumerate(PAIRS):
        words |= (is_critical[image[:, y]] | is_critical[image[:, y ^ 255]]).astype(np.uint64) << np.uint64(i)
    return words


def main() -> int:
    report = Report("critical_patterns")
    perms = all_perms()
    orders = [tuple(order) for order in perms.tolist()]
    placements = canonical_placements()
    cheap = np.array([cheap_word(p) for p in placements], dtype=np.uint64)
    for d, pairs in ((5, 5), (7, 12), (9, 14)):
        code, mu = Code(d), mu_table(d, d + 1)
        eta = [mu[code.block_keys(row) ^ LOGICAL_KEY].astype(np.int64) for row in code.w8]
        met = crossings(code, d)
        families = [{y for y in met_b if SIZE[y] == 4} for met_b in met]
        named = [next((m for m in (0, 1, 2, 3) if family(m) == f), None) for f in families]
        report.check(f"D{d}: critical patterns = 4-sets with eta = d - 4 = the family of Theorem T9",
                     None not in named and all(f == {int(y) for y in PATTERNS if SIZE[y] == 4 and e[y] == d - 4}
                                               for f, e in zip(families, eta)), f"families {named}")
        report.check(f"D{d}: no logical operator of weight d meets an octagon in more than four qubits",
                     max(SIZE[y] for met_b in met for y in met_b) == 4)
        required = [np.max([4 - SIZE[PATTERNS ^ y] for y in f], axis=0) for f in families]
        report.check(f"D{d}: d - eta_d(E) = max over critical Y of 4 - |E + Y|",
                     all((d - e == r).all() for e, r in zip(eta, required)))
        union = set().union(*families)
        report.check(f"D{d}: critical patterns up to complement", len(union) == 2 * pairs, str(len(union) // 2))
        lowered = [required[0].copy(), *required[1:]]
        lowered[0][[min(families[0]), min(families[0]) ^ 255]] -= 1
        values = evaluate(code, mu, required), evaluate(code, mu, lowered)
        report.check(f"D{d}: the reduction theorem with the required tolls gives d; one toll lowered gives d - 1",
                     values == (d, d - 1), str(values))
        words = critical_words(union, perms)
        passing = {(p, orders[i]) for p, c in enumerate(cheap) for i in np.flatnonzero((words & c) == 0).tolist()}
        report.check(f"D{d}: schedules that pass the critical patterns == valid schedules",
                     passing == set(load_valid(d)), f"{len(passing)} pass, {len(np.unique(words))} words of data orders")
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
