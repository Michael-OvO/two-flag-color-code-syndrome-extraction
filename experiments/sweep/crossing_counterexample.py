"""D5 counterexample to fixed per-qubit precedence. See CROSSING_COUNTEREXAMPLE.md.

Python >= 3.10, using only the standard library and sibling check_mixed.py.
Use --stim to also sample eight complete Clifford circuits.
"""
from __future__ import annotations

import argparse
from collections import Counter
from itertools import product

from check_mixed import D5, check_one_round, events, mask, need, suffixes, threshold

FIRST = ("1DDD12DDDD2D", "34605127", 5, 0xA7)
SECOND = ("1DDD12DDDD2D", "01325467", 5, 0xF4)
THIRD = ("1DDDDD12DD2D", "45627103", 7, 0x0B)
X_FIRST = frozenset({0, 2})
SLOTS = frozenset({4, 6, 9})


def build(second, control, *, x_first=X_FIRST, reverse=False):
    """Each X and Z check uses separate wires in each round."""
    ops, injected, precedences = [], {}, []
    fresh = iter(range(17, 200))

    def gate(name, *q, key=None):
        ops.append((name, q, key))
        return len(ops)-1

    for q in range(17):
        gate("R", q)

    def play(t, order):
        word, pi, start, _ = order
        times = {}
        wires = {}
        for sector, j in product("XZ", range(8)):
            x = sector == "X"
            anc = next(fresh)
            flags = [next(fresh) for _ in range(2 if j == 7 else 1)]
            wires[sector, j] = anc, flags
            gate("RX" if x else "R", anc)
            for f in flags:
                gate("R" if x else "RX", f)

        def couple(sector, j, target):
            anc = wires[sector, j][0]
            op = gate("CX", *((anc, target) if sector == "X" else (target, anc)))
            if target < 17:
                times[sector, j, target] = op
            if t == 1 and sector == "Z" and j == (2 if reverse else 1) and target == 4:
                injected[op] = (4,)
            return op

        def finish(sector, j):
            anc, flags = wires[sector, j]
            if sector == "X":
                gate("MX", anc)
                for i, f in enumerate(flags):
                    gate("M", f, key=("flag", t, j, i))
            else:
                op = gate("M", anc, key=("check", t, j))
                if t == 1 and j == 5:
                    injected[op] = (anc,)
                for f in flags:
                    gate("MX", f, key=("zflag", t, j, f))

        def w4(sector):
            row_order = (0, 2, 1, 3, 4, 5, 6) if reverse and sector == "Z" else range(7)
            for j in row_order:
                a, b, c, d = D5[j]
                f = wires[sector, j][1][0]
                for q in (a, f, b, c, f, d):
                    couple(sector, j, q)
                finish(sector, j)

        w4("X")
        for k, i in enumerate(events(word, pi)):
            earlier = (k in SLOTS if second == THIRD else i >= 8 or i in x_first)
            for sector in ("XZ" if control or earlier else "ZX"):
                target = D5[7][i] if i < 8 else wires[sector, 7][1][i-8]
                op = couple(sector, 7, target)
                if k == start-1 and sector == "X":
                    injected[op] = (wires["X", 7][0],)
        finish("X", 7)
        finish("Z", 7)
        w4("Z")
        order = {}
        for j, k in product(range(8), repeat=2):
            shared = set(D5[j]) & set(D5[k])
            first = {q for q in shared if times["Z", k, q] < times["X", j, q]}
            need(len(first) % 2 == 0, ("crossing", j, k))
            order[j, k] = first
        precedences.append(order)

    for t, order in enumerate(((second, FIRST) if reverse else (FIRST, second)), 1):
        play(t, order)
    expected = set() if control else {q for i, q in enumerate(D5[7]) if i not in x_first}
    need(precedences[0][7, 7] == expected, "self crossing")
    need(precedences[0] == precedences[1], "order changed between rounds")
    need(len(injected) == 4, "fault locations")
    for q in range(17):
        gate("M", q, key=("data", q))
    return ops, injected


def signature(result):
    """Zero checks are equivalent to zero differences when m_0=0."""
    bits = [v for k, v in result.items() if k[0] in ("check", "flag")]
    x = mask(q for q in range(17) if result["data", q])
    bits.extend((x & mask(row)).bit_count() % 2 for row in D5)
    return mask(i for i, bit in enumerate(bits, 1) if bit) | (x.bit_count() % 2)


def propagate(ops, faults):
    x = set()
    results = {}
    for i, (name, q, key) in enumerate(ops):
        if name == "CX" and q[0] in x:
            x ^= {q[1]}
        elif name in ("R", "RX"):
            x.discard(q[0])
        if i in faults:
            # A measurement flip is implemented by X just before the Z measurement.
            x.symmetric_difference_update(faults[i])
        if key is not None:
            results[key] = int(name == "M" and q[0] in x)
    return results


def check_distance(ops, expected, *, verbose=True):
    """Exact by all single-fault effects and a meet in the middle for weights up to four."""
    effects = {0}
    for i, (name, q, _) in enumerate(ops):
        if name == "MX":
            continue
        support = [(a,) for a in q]
        if name == "CX":
            support.append(q)
        for part in support:
            effects.add(signature(propagate(ops, {i: part})))
    pairs = {a ^ b for a in effects for b in effects}
    need(all((v ^ 1) not in pairs for v in effects), "weight at most three")
    at_most_four = any((v ^ 1) in pairs for v in pairs)
    need(at_most_four == (expected == 4), "weight four")
    # The five readout faults on the known logical are always available.
    readout = {i: q for i, (_, q, k) in enumerate(ops) if k and k[0] == "data" and q[0] in (2, 3, 4, 9, 13)}
    need(signature(propagate(ops, readout)) == 1, "weight five")
    if verbose:
        print(f"Columns including zero={len(effects)} distinct pair sums={len(pairs)} distance={expected}")


def sample(ops, faults, expected):
    import stim

    circuit = stim.Circuit()
    keys = []
    for i, (name, q, key) in enumerate(ops):
        if name == "M" and i in faults:
            circuit.append("X_ERROR", faults[i], 1)
        circuit.append(name, q)
        if name != "M" and i in faults:
            circuit.append("X_ERROR", faults[i], 1)
        if name in ("M", "MX"):
            keys.append(key)
    for bits in circuit.compile_sampler(seed=1937).sample(shots=16):
        result = {k: int(v) for k, v in zip(keys, bits, strict=True) if k is not None}
        need(signature(result) == expected, "Stim detector comparison")
        need(not any(v for k, v in result.items() if k[0] == "zflag"), "Z flag")


def classify(use_stim):
    """Check the conflict count and one complete two-round circuit per even K."""
    u = threshold(5)
    weak = [e for e in range(256) if e.bit_count() == 3 and u[e] == 1]
    rows = [mask(i for i, q in enumerate(D5[7]) if q in row) for row in D5[:7]]
    conflicts = Counter()
    singleton = []
    for a, b in product(weak, repeat=2):
        if u[a ^ b] != 4:
            continue
        hits = [j for j, r in enumerate(rows) if (a & r).bit_count() % 2 and (b & r).bit_count() % 2]
        conflicts[a ^ b, len(hits)] += 1
        if len(hits) == 1:
            singleton.append((a, b, hits[0]))
    need(len(weak) == 30 and sum(conflicts.values()) == 90, "ordered weak pairs")
    need(min(g for _, g in conflicts) == 1, "common odd contact")
    need(len(singleton) == 4 and all(a ^ b == 0x53 for a, b, _ in singleton), "unique XOR")
    for y in sorted({y for y, _ in conflicts}):
        print(f"XOR {y:02x} counts by g=1..5", [conflicts[y, g] for g in range(1, 6)])
    tested = Counter()
    for k in range(256):
        if k.bit_count() % 2:
            continue
        x_first = {i for i in range(8) if k >> i & 1}
        reverse = bool((k & FIRST[3]).bit_count() % 2)
        bad = bool((k & 0x53).bit_count() % 2)
        ops, faults = build(SECOND, False, x_first=x_first, reverse=reverse)
        result = signature(propagate(ops, faults))
        need((result == 1) == bad, "classification witness")
        check_distance(ops, 4 if bad else 5, verbose=False)
        if use_stim:
            sample(ops, {}, 0)
            sample(ops, faults, result)
        tested[4 if bad else 5] += 1
    need(tested == {4: 64, 5: 64}, "coverage")
    print("Two-round cases at distance 4 and 5", dict(sorted(tested.items())))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stim", action="store_true")
    parser.add_argument("--all-k", action="store_true", help="test every even X-first mask")
    args = parser.parse_args()
    for word, pi, start, suffix in (FIRST, SECOND, THIRD):
        check_one_round(word, pi)
        need(suffixes(events(word, pi))[start] == suffix, "suffix")
    for second, control in product((SECOND, THIRD), (False, True)):
        dist = 5 if control else 4
        ops, faults = build(second, control)
        results = propagate(ops, faults)
        flipped = [k for k, bit in results.items() if k[0] != "data" and bit]
        data = sorted(k[1] for k, bit in results.items() if k[0] == "data" and bit)
        print("Second", second[1], "control", control, "data", data, "flipped", flipped)
        expected = [2, 3, 4, 9, 13] if second == SECOND else [4, 5, 6, 10, 14]
        need(data == expected, "logical support")
        need(flipped == ([] if dist == 4 else [("check", 1, 7)]), "measurements")
        check_distance(ops, dist)
        if args.stim:
            sample(ops, {}, 0)
            sample(ops, faults, signature(results))
    if args.all_k:
        classify(args.stim)
    if args.stim:
        print("Stim baseline and injected circuits agree in both orders")


if __name__ == "__main__":
    main()
