"""All-distance timing example. See CROSSING_FAMILY.md.

Run with PYTHONPATH=. from the repository root. The default checks use
Python 3.10+ and the standard library. Optional Stim replays need stim.
"""

import argparse
from itertools import count, pairwise, product

from anchors import octagon
from audit_chain import SQUARE, require, toll
from check_mixed import events, suffixes
from crossing_counterexample import FIRST, SECOND, THIRD
from fixed_d5 import column_costs

from twoflag.family import ROW_ORDER, build

FOURTH = ("1DDD12DDDD2D", "46703125", 5, 0x2F)
FIFTH = ("1DDD12DDDD2D", "01723465", 5, 0x7C)
PACKETS = (FIRST, SECOND, THIRD, FOURTH, FIFTH)
BACKGROUND = ("12DDD1DDDD2D", "06723145")
MASKS = range(256)
LEGAL = [k for k in MASKS if k.bit_count() % 2 == 0]


def dot(a, b):
    return (a & b).bit_count() % 2


def check_prices():
    t0, t1, t3 = toll(0, True), toll(0, False), toll(1, False)
    bg = column_costs(*BACKGROUND)
    require(all(bg[x] >= max(t0[x], t1[x], t3[x]) for x in MASKS), "background")

    for word, order, start, e in PACKETS:
        k = column_costs(word, order)
        require(suffixes(events(word, order))[start] == e and k[e] == 1, "suffix")
        require(all(k[x] >= t0[x] for x in MASKS), "one-round threshold")
        require(
            all(x in (0, 255, e, e ^ 255) or x.bit_count() in (1, 7) for x in MASKS if k[x] == 1), "unit masks"
        )
    weak = [x for x in MASKS if x.bit_count() == 3 and t0[x] == 1]
    gaps = 0
    tight = set()
    edges = [3, 5, 20, 80, 40, 160]
    for a, b in product(weak, repeat=2):
        if t0[a ^ b] != 4:
            continue
        gaps += 1
        common = sum(dot(a, e) * dot(b, e) for e in edges)
        require(common >= 1, "common charge")
        if common == 1:
            tight.add((a, b))
    require(tight == {(x, x ^ 0x53) for x in (0x58, 0x0B, 0xD0, 0x83)}, "only tight triples")
    pulls = [0] * 5
    for x, y in product(MASKS, repeat=2):
        cost = bg[x] + bg[y]
        u = x ^ y
        require(cost >= bg[u], "subadditivity")
        if dot(x, 80) and dot(y, 80) and cost <= t3[u] + 1:
            require(1 + min(t3[u ^ 16], t3[u ^ 64]) <= cost, "F pull")
            pulls[0] += 1
        for idx, (t, a, b) in enumerate(((t3, 64, 128), (t0, 4, 16), (t3, 4, 16), (t0, 16, 64)), 1):
            n = dot(x, a | b) + dot(y, a | b)
            if cost == t[u] and n:
                rest = min(t[u ^ a], t[u ^ b]) if n == 1 else t[u ^ a ^ b]
                require(rest + n <= cost, "square pull")
                pulls[idx] += 1
    print("Ordered conflicts", gaps, "tight", len(tight), "extractions", pulls)


def distance(d, packets, orders):
    """Minimum distance over the allowed layouts, and first witnessing pair."""
    require(d >= 5 and d % 2 == 1, "odd distance at least five")
    require(len(packets) == len(orders) > 0 and all(k in LEGAL for k in orders), "orders")
    require(all(p in PACKETS for p in packets), "packets")
    for i, (a, b) in enumerate(pairwise(packets)):
        if a[3] ^ b[3] in (0x53, 0xAC) and dot(a[3], orders[i]) == 0 and dot(b[3], orders[i + 1]) == 1:
            return d - 1, i
    return d, None


def replay(d, packets, orders, stim_check=False):
    """Replay the declared upper bound through both sectors at gate level."""
    expected, start = distance(d, packets, orders)
    require(start is not None, "need a pair")
    L = (d - 3) // 2
    patch = build(d)
    ids = {(y, x) if L % 2 == 0 else (x, y): q for q, (x, y) in enumerate(patch.xy)}

    def oct_row(a, b):
        return tuple(ids[q] for q in octagon(a, b))

    def square(a, b):
        return tuple(sorted(ids[x - 10 * a, y - 10 * b] for x, y in SQUARE))

    anchor = oct_row(0, L - 1)
    leg = tuple(sorted(ids[octagon(-1, L - 1)[i]] for i in (3, 5, 6, 7)))
    s0, s1 = square(0, L), square(1, L - 1)
    h1 = tuple(sorted(ids[p] for p in octagon(1, L - 1)[:4]))
    q = ids[8, -5 - 10 * (L - 1)]
    extra = {ids[p] for t in range(L - 1) for p in octagon(t, L - 3 - t)[6:]}
    require(len(extra) == d - 5 and not extra.intersection((*anchor, q)), "extra points")
    rows = [patch.faces[f] for f in ROW_ORDER.get(d, patch.faces)]
    small = [r for r in rows if len(r) == 4]
    blocks = [oct_row(a, r - a) for r in range(L) for a in range(r + 1)]
    require(set(map(frozenset, blocks)) == {frozenset(r) for r in rows if len(r) == 8}, "all blocks")
    squares = {patch.faces[f] for f in patch.faces if f[0] == "sq"}
    require(leg in small and {s0, s1} <= squares, "weights")
    others = small + [r for r in blocks if r != anchor]
    # I_0 meets F_0 at slots 1 and 3.
    extra_round = start if dot(packets[start][3], 10) else start + 1
    charge = s1 if dot(packets[start][3], 40) else h1
    live = set()
    injected = 0
    wires = count(patch.n)
    if stim_check:
        import stim

        circuit = stim.Circuit()
        checks = []

    def gate(name, *targets, fault=None):
        nonlocal injected
        if stim_check:
            if name == "M" and fault is not None:
                circuit.append("X_ERROR", [fault], 1.0)
            if name == "M" and targets[0] >= patch.n:
                checks.append(circuit.num_measurements)
            circuit.append(name, list(targets))
            if name == "CX" and fault is not None:
                circuit.append("X_ERROR", [fault], 1.0)
        if name == "CX" and targets[0] in live:
            live.symmetric_difference_update([targets[1]])
        if fault is not None:
            require(name in ("CX", "M") and fault in targets, "fault location")
            live.symmetric_difference_update([fault])
            injected += 1
        if name == "M" and targets[0] >= patch.n:
            require(targets[0] not in live, ("check or flag", d, targets))
        if name in ("MX", "M") and targets[0] >= patch.n:
            live.discard(targets[0])

    def prep(row, x):
        anc = next(wires)
        gate("RX" if x else "R", anc)
        flags = tuple(next(wires) for _ in range(len(row) // 4))
        for f in flags:
            gate("R" if x else "RX", f)
        return anc, row + flags

    def finish(row, x, anc, targets, flip=False):
        gate("MX" if x else "M", anc, fault=anc if flip else None)
        for f in targets[len(row) :]:
            gate("M" if x else "MX", f)

    for v in range(patch.n):
        gate("R", v)

    for t, ((word, order, cut, _), k) in enumerate(zip(packets, orders, strict=True)):
        leg_first = dot(packets[start][3], 20)
        earlier, later = (leg, s0) if leg_first else (s0, leg)
        z_order = others.copy()
        a, b = z_order.index(earlier), z_order.index(later)
        if a > b:
            z_order[a], z_order[b] = z_order[b], z_order[a]

        def regular(row, x, t=t, earlier=earlier):
            anc, targets = prep(row, x)
            for j in (0, 4, 1, 2, 4, 3) if len(row) == 4 else events(*BACKGROUND):
                v = targets[j]
                if x:
                    hit = t == extra_round and row in squares and v in extra
                    gate("CX", anc, v, fault=v if hit else None)
                else:
                    hit = t == start and row == earlier and v == q
                    gate("CX", v, anc, fault=v if hit else None)
            finish(row, x, anc, targets, t == start and not x and row == charge)

        for row in others:
            regular(row, True)
        ax, tx = prep(anchor, True)
        az, tz = prep(anchor, False)
        for j, label in enumerate(events(word, order)):
            first = label >= 8 or (k >> label) & 1
            if k == 5 and all(p in (FIRST, THIRD) for p in packets):
                # The fixed event priority of example B.
                first = j in (4, 6, 9)
                require(label >= 8 or first == ((k >> label) & 1), "event priority")
            for sector in "XZ" if first else "ZX":
                if sector == "X":
                    hit = t in (start, start + 1) and j == cut - 1
                    gate("CX", ax, tx[label], fault=ax if hit else None)
                else:
                    gate("CX", tz[label], az)
        finish(anchor, True, ax, tx)
        finish(anchor, False, az, tz)
        for row in z_order:
            regular(row, False)
    for v in range(patch.n):
        gate("M", v)

    def logical(support):
        require(len(support) % 2 and all(not len(support.intersection(r)) % 2 for r in rows), "readout")

    logical(live)
    require(injected == expected and len(live) == d, "weight")
    if stim_check:
        for bits in circuit.compile_sampler(seed=132).sample(shots=8):
            require(not bits[checks].any(), "Stim measured flags or checks")
            logical(set(bits[-patch.n :].nonzero()[0]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stim", action="store_true")
    args = parser.parse_args()
    check_prices()
    for d in (5, 7, 9, 11, 13, 15, 21, 31, 51, 101):
        cases = 0
        for k in LEGAL if d <= 11 else (5, 9):
            for first, second in ((FIRST, SECOND), (FIRST, THIRD), (FOURTH, FIFTH)):
                witnesses = 0
                for pair in ((first, second), (second, first)):
                    if distance(d, pair, (k, k))[0] == d - 1:
                        replay(d, pair, (k, k), args.stim and d <= 11 and k in (5, 9))
                        witnesses += 1
                        cases += 1
                require(witnesses == dot(0x53, k), "fixed precedence")
        replay(d, (SECOND, FIRST, THIRD, SECOND), (0, 5, 5, 255), args.stim and d <= 11)
        print("d", d, "fixed-order witnesses", cases, "plus one four-round witness", flush=True)


if __name__ == "__main__":
    main()
