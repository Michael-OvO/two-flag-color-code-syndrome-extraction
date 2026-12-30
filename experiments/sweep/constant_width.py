"""Finite width certificate for intermediate T9 frontier diagrams.

Run exact_tracks.py first for the clean-cut theorem. This script verifies
the additional finite closure needed between those cuts. See
POLYNOMIAL_WIDTH.md for the proof, the order and the scope.
"""

from __future__ import annotations

from functools import cache

from all_d_certificate import MASK, SLOTS, P, check, tolls, track, words
from partial_query import add_items, restrict_options

# Generator keys relative to a row. The first coordinate measures distance
# from the high-u side of the strip. The second is twice the longitudinal
# offset in tenths, with a -1 correction for the block-before-data tie.
PHASES = (3, 7, 13, 17)
BEFORE = -16
AFTER = 14


def offsets(action):
    if action in ("H1", "AB"):
        data = [(3, -6), (3, 6), (17, -6), (17, 6)]
        block = (13, -15)
    else:
        check(action in ("H0", "CD"))
        data = [(7, -6), (7, 6), (13, -6), (13, 6)]
        block = (3, -15)
    if action == "H0":
        data += [(17, 14), (3, 14)]
    if action == "H1":
        data += [(7, 14), (13, 14)]
    return data + [block]


def verify_move_sets():
    """Compare the short filter against the two Plan pruning tests."""
    for kind in range(4):
        costs = tolls(kind)
        all_options = tuple(enumerate(costs))

        def price(e, costs=costs):
            return costs[e if e < 128 else e ^ 255]

        sub = [(0, 0)]
        minimal = [(0, 0)]
        for e in range(1, 128):
            c = price(e)
            if c >= min(e.bit_count(), 8 - e.bit_count()):
                continue
            sub.append((e, c))
            if all(price(e ^ (1 << j)) >= c for j in range(8)):
                minimal.append((e, c))
        check(restrict_options(all_options, "minimal") == tuple(minimal))
        check(restrict_options(all_options, "sub") == tuple(sub))
        check(restrict_options(all_options, "all") == all_options)


def templates():
    """Check symbolic head, bulk and finite lengths for all strip types."""
    found = {}
    for name in ("first", "positive", "middle", "negative", "last"):
        for eps in (0, 1):
            sections = dict(words(name, eps))
            check(len(sections["finite"]) <= 7)
            if name in ("first", "last"):
                continue
            check(len(sections["tail"]) <= 7)
            head = sections["head"]
            bulk = sections["bulk"]
            head_types = ("H1", "CD") if eps else ("H0",)
            check(tuple(x.actions.old for x in head) == head_types)
            check(tuple(x.actions.old for x in bulk) == ("AB", "CD"))
            for row in head + bulk:
                action = row.actions.old
                check(row.actions.old_terminal == (0, 0))
                check(len(row.generators) == len(offsets(action)))
                check(all(len(g) == 2 for g in row.generators[:-1]))
                check(len(row.generators[-1]) == 128)
                check(found.setdefault(action, row) == row)
    return {k: v.generators for k, v in found.items()}


@cache
def track_edges(action):
    """List all incoming bits. The row starts the old tracks at old parity."""
    allowed = {"H0": (0, 1), "H1": (0, 2)}.get(action, (0, 1, 2, 3))
    edges = []
    for st in range(4):
        out = []
        for p in (0, 1) if action.startswith("H") else (None,):
            for b in allowed:
                initial = st if p is None else 3 * p
                dest, cost, rate = track(action, initial, b, (0, 0), False)
                check(not rate)
                out.append((b | ((p or 0) << SLOTS), dest, cost))
        edges.append(out)
    return edges


def normalize(costs):
    base = min(costs.values())
    return tuple(sorted((k, v - base) for k, v in costs.items()))


@cache
def advance(vector, action, items):
    """One min-plus step for every output, with all five target slots free."""
    costs = add_items(dict(vector), items)
    edges = track_edges(action)
    by_output = [{} for _ in range(1 << (SLOTS + 1))]
    for key, cost in costs.items():
        raw = key >> 2
        low = (raw & MASK) | ((raw // P) << SLOTS)
        high = ((raw % P) >> SLOTS) << 2
        for sym, st, charge in edges[key & 3]:
            dest = high | st
            nxt = by_output[low ^ sym]
            val = cost + charge
            if dest not in nxt or val < nxt[dest]:
                nxt[dest] = val
    return frozenset(normalize(x) for x in by_output if x)


def phase_rules(action, generators, phase, mode):
    items = [
        (h, delta, restrict_options(g, mode))
        for (h, delta), g in zip(offsets(action), generators, strict=True)
    ]
    rules = {}
    for t in range(BEFORE, AFTER + 1):
        selected = tuple(
            g for h, delta, g in items if h < phase or (h == phase and delta <= t)
        )
        next_t = (
            tuple(range(BEFORE, BEFORE + 21)) if t == BEFORE else (min(AFTER, t + 20),)
        )
        rules[t] = selected, next_t
    return rules


def layer(states, action, rules):
    batches = {}
    for t, vectors in states.items():
        batches.setdefault(rules[action][t], set()).update(vectors)
    nxt = {}
    for (items, next_t), vectors in batches.items():
        targets = set().union(*(advance(x, action, items) for x in vectors))
        for t in next_t:
            nxt.setdefault(t, set()).update(targets)
    return nxt


def run():
    verify_move_sets()
    table = templates()
    count = 0
    for mode in ("minimal", "sub", "all"):
        peaks = []
        for phase in PHASES:
            peak = 1
            rules = {
                a: phase_rules(a, items, phase, mode) for a, items in table.items()
            }
            for head in (("H0",), ("H1", "CD")):
                states = {t: {((0, 0),)} for t in range(BEFORE, AFTER + 1)}
                for part in (head, ("AB", "CD"), ("AB", "CD")):
                    prev = states
                    for action in part:
                        states = layer(states, action, rules)
                        peak = max(peak, len(set().union(*states.values())))
                check(
                    states == prev,
                    "full family of normalized cost vectors failed to stabilize",
                )
                count += 1
            peaks.append(peak)
            advance.cache_clear()
        print(f"{mode} peak vector counts by phase {peaks}")
    print(f"Verified {count} constant-width fixed points.")


if __name__ == "__main__":
    run()
