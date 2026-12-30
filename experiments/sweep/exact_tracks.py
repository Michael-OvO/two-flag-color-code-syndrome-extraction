"""Upper-bound companion to all_d_certificate.py.

Verify that the two track bits describe the exact minimum for every
admissible outgoing cut. The witnesses use only toll-one triples.
Read EXACT_TRACKS.md together with STRIP_CERTIFICATE.md.
"""

from __future__ import annotations

from collections import defaultdict

import all_d_certificate as cert
from all_d_certificate import MASK, SLOTS, P, check


def cut_value(L: int, j: int, bits):
    """Minimum prefix cost on a clean cut, or None if it is unreachable.

    The bit stream starts with transformed parity and the hypotenuse half.
    Continue in descending v, largest u first. Only include active faces.
    """
    if L < 2 or j % 2 != 1 or abs(j) >= L:
        raise ValueError("expected L >= 2 and odd cut |j| < L")
    it = iter(bits)

    def take():
        b = next(it, None)
        if b not in (0, 1):
            raise ValueError("missing or invalid frontier bit")
        return int(b)

    r = s = take()
    if L % 2 == 0:
        s ^= take()
    else:
        r ^= take()
    total = r + s
    for v in range(L - 1, abs(j) - 2, -1):
        if v == j - 1 and j > 0:
            r ^= take()
            right = take()
            total = total + right if right == r else None
        elif v % 2:
            a = take()
            r ^= a ^ take()
            s ^= a
            total += r + s
        else:
            c, d = take(), take()
            r ^= d
            s ^= c ^ d
            total += r + ((-2 * j) * s if v == -j - 1 else s)
    sentinel = object()
    if next(it, sentinel) is not sentinel:
        raise ValueError("extra frontier bits")
    return total


def relax(table, key, cost, sources):
    """Keep every tight predecessor via a bit set over the prior row's states."""
    if key not in table or cost < table[key][0]:
        table[key] = (cost, sources)
    elif cost == table[key][0]:
        table[key] = (cost, table[key][1] | sources)


def add_generators(generators, costs):
    # A predecessor's rank is its position in sorted register order.
    current = {key: (costs[key], 1 << i) for i, key in enumerate(sorted(costs))}
    for choices in generators:
        check(choices[0] == (0, 0))
        nxt = current.copy()
        check(len(choices) in (2, 128))
        # In a complement pair use e or its complement as a triple.
        # Each retained pattern costs one. The identity costs zero.
        for e, (mask, price) in enumerate(choices[1:], 1):
            if len(choices) == 128 and not (price == 1 and e.bit_count() in (3, 5)):
                continue
            for key, (cost, sources) in current.items():
                relax(nxt, key ^ (mask << 4), cost + price, sources)
        current = nxt
    return current


def edges(row, costs):
    """Read this row. Label tight edges by all emitted new-cut bits."""
    candidates = defaultdict(dict)
    minima = {}
    for key, (value, sources) in add_generators(row.generators, costs).items():
        raw = key >> 4
        low = raw & MASK
        for tracks, base, rate in cert.read(row.actions, key & 15, low, raw // P):
            dest = (((raw % P) >> SLOTS) << 4) | tracks
            # The label comprises the new-side syndrome pair and, on the
            # first row only, the new parity p. The H0 action leaves r = p
            # and the H1 action leaves s = p.
            label = low >> 2
            if row.actions.new == "H0":
                label |= ((tracks >> 2) & 1) << 2
            if row.actions.new == "H1":
                label |= ((tracks >> 3) & 1) << 2
            value_out = value + base + rate
            relax(candidates[label], dest, value_out, sources)
            if dest not in minima or value_out < minima[dest]:
                minima[dest] = value_out
    links = defaultdict(list)
    for label, table in candidates.items():
        for i, dest in enumerate(sorted(minima)):
            if dest in table and table[dest][0] == minima[dest]:
                links[label].append((table[dest][1], 1 << i))
    return minima, links


def alphabet(action, prior_keys, subset):
    """All labels for the next row, conditional on the emitted prefix."""
    if action in ("AB", "CD", "N"):
        return (0, 1, 2, 3)
    if action == "H0":
        return (0, 1, 4, 5)
    if action == "H1":
        return (0, 2, 4, 6)
    if action == "D":
        return (0, 2)
    if action == "X":
        return (0,)
    check(action == "R")
    required = {(key >> 2) & 1 for i, key in enumerate(prior_keys) if (subset >> i) & 1}
    check(len(required) == 1, "right half bit must be determined by the output prefix")
    return (2 * required.pop(),)


def advance(rows, state):
    costs, groups = state
    for row in rows:
        prior = sorted(costs)
        costs, links = edges(row, costs)
        reached = set()
        for subset in groups:
            for symbol in alphabet(row.actions.new, prior, subset):
                target = 0
                for sources, destination in links[symbol]:
                    if subset & sources:
                        target |= destination
                check(target != 0, "an admissible output prefix has no tight realization")
                reached.add(target)
        groups = frozenset(reached)
    return costs, groups


def run():
    # Nonnegative base and slope for every path are essential here.
    cert.run()
    loops = 0
    sizes = set()
    start = ({0: 0}, frozenset({1}))
    for name in ("first", "positive", "middle", "negative", "last"):
        for eps in (0, 1):
            sections = dict(cert.words(name, eps))
            check(advance(sections["finite"], start) == start, "short strip")
            if "bulk" not in sections:
                continue
            head = advance(sections["head"], start)
            fixed = advance(sections["bulk"], head)
            check(advance(sections["bulk"], fixed) == fixed, "tight-edges fixed point")
            sizes.add((len(fixed[0]), len(fixed[1])))
            for state in (head, fixed):
                check(advance(sections["tail"], state) == start, "long strip")
            loops += 1
    print(
        f"Verified every allowed cut output. {loops} augmented fixed points, "
        f"(states, subsets) = {sorted(sizes)}."
    )


if __name__ == "__main__":
    run()
