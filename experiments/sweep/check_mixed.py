"""Finite checks for mixed_rounds.tex, independent of the generator and schedule lists.

Run with Python 3.10 or later. Use --stim to sample both memory examples
with the specified faults at probability one and also without faults.
"""
from __future__ import annotations

import argparse
from itertools import combinations, permutations, product

D5 = ((0, 1, 2, 3), (0, 2, 4, 5), (4, 5, 8, 9), (8, 9, 12, 13), (7, 11, 15, 16),
      (6, 7, 10, 11), (10, 11, 14, 15), (2, 3, 5, 6, 9, 10, 13, 14))
OFF = ((5, 2), (2, 5), (5, -2), (-2, 5), (2, -5), (-5, 2), (-2, -5), (-5, -2))
SQUARE = ((5, 2), (2, 5), (8, 5), (5, 8))
FIRST = ("1DDD12DDDD2D", ("03415267", "12305467"), 5, (0xE6, 0xF1), 0)
SECOND = ("12DDD1DDDD2D", ("06743125", "16723045"), 7, (0x2E, 0x39), 2)


def need(ok, label):
    if not ok:
        raise AssertionError(label)


def mask(sites):
    return sum(1 << i for i in sites)


def threshold(d):
    shapes = set()
    for row in range((d - 3) // 2):
        last = row == (d - 3) // 2 - 1
        for end in ((6,) if last else (6, 7)):
            for four in combinations((0, 1, 2, 4, end), 4):
                y = mask(i ^ (row % 2) for i in four)
                shapes.update((y, y ^ 255))
    return [max(2 * (y & e).bit_count() - e.bit_count() for y in shapes) for e in range(256)]


def check_triples(d):
    u = threshold(d)
    weak = {e for e in range(256) if e.bit_count() == 3 and u[e] == 1}
    special = {0xC1, 0xC2}
    ordinary = {mask(t) for t in product((0, 1), (2, 4), (3, 5))}
    need(weak == special | ordinary, "weak triples")
    need(all(u[e] >= 2 for e in range(1, 255) if not e.bit_count() % 2), "even entries")
    possible = set()
    for order in permutations(range(8)):
        a = mask(order[:3])
        if a in weak and all(mask(order[i:i+3]) in weak for i in range(3, 6)):
            possible.add(a)
    need(possible == special, "three long-side windows")
    for a in range(256):
        if min(a, 255 - a) == 0 or min(a.bit_count(), 8 - a.bit_count()) == 1 or a in special or 255 ^ a in special:
            need(max(u[e ^ a] - u[e] for e in range(256)) <= 1, "unit Lipschitz property")
    print(f"d={d} weak={len(weak)} triples from window test={sorted(possible)}")


def events(word, order):
    """Target slots. Data slots are 0..7 and flag slots are 8 and 9."""
    it = iter(map(int, order))
    return [next(it) if c == "D" else 7 + int(c) for c in word]


def suffixes(targets):
    result = []
    for i in range(len(targets)):
        x = 0
        for q in targets[i:]:
            x ^= 1 << q
        result.append(x)
    return result


def check_prices(d, example):
    word, orders, start, data, flag = example
    u = threshold(d)
    for pi, expected in zip(orders, data, strict=True):
        columns = suffixes(events(word, pi))
        need(columns[start] == expected | (flag << 8), "example suffix")
        prices = [100] * 256
        for subset in range(1 << len(columns)):
            error = 0
            for i, col in enumerate(columns):
                if subset >> i & 1:
                    error ^= col
            e = error & 255
            prices[e] = min(prices[e], subset.bit_count() + (error >> 8).bit_count())
        need(all(a >= b for a, b in zip(prices, u, strict=True)), "local criterion")
        counts = tuple(prices.count(i) for i in range(4))
        maxima = tuple(max(u[e] for e in range(256) if prices[e] == i) for i in range(4))
        need(counts == ((1, 3, 22, 33) if d == 5 else (1, 2, 21, 43)), "local mask counts")
        need(maxima == (0, 1, 2, 3), "threshold maxima")
        if d == 5:
            check_one_round(word, pi)


def check_one_round(word, pi):
    """Independent check of the two D5 schedules by a meet in the middle over fault columns."""
    n = 17
    columns = [1 << i for i in range(n)]
    nf = n
    for support in D5:
        if len(support) == 4:
            targets = [support[0], nf, support[1], support[2], nf, support[3]]
            flags = 1
        else:
            targets = [support[q] if q < 8 else nf + q - 8 for q in events(word, pi)]
            flags = 2
        columns.extend(suffixes(targets))
        columns.extend(1 << i for i in range(nf, nf + flags))
        nf += flags

    def key(c):
        z = (c & ((1 << n) - 1)).bit_count() % 2
        for j, row in enumerate(D5):
            z |= ((c & mask(row)).bit_count() % 2) << (j + 1)
        return z | ((c >> n) << (len(D5) + 1))

    single = {0, *map(key, columns)}
    pairs = {a ^ b for a in single for b in single}
    need(all((a ^ 1) not in pairs for a in pairs), "bad D5 set with at most four faults")
    need(key(mask([2, 3, 5, 9, 12])) == 1, "D5 logical")
    print(f"d=5 pi={pi} one-round minimum=5 columns={len(columns)}")


def geometry(d):
    L = (d - 3) // 2

    def sites(a, b, offsets):
        return tuple((x - 10 * a, y - 10 * b) for x, y in offsets)

    faces = []
    for s in range(L + 1):
        for a in range(s + 1):
            b = s - a
            faces.append(sites(a, b, SQUARE))
            faces.append(sites(a, b, OFF if s < L else OFF[:4]))
        if s % 2:
            faces.append(sites(s, -1, [OFF[j] for j in (2, 4, 6, 7)]))
        else:
            faces.append(sites(-1, s, [OFF[j] for j in (3, 5, 6, 7)]))
    coords = sorted(set().union(*faces), key=lambda q: (sum(q), q[0]), reverse=True)
    index = {p: i for i, p in enumerate(coords)}
    rows = [tuple(sorted(index[p] for p in f)) for f in faces]
    if d == 5:
        need(set(rows) == set(D5), "D5 numbering")
        rows = list(D5)
    outside = {index[5, -12]}
    for u in range(L-1):
        outside.update(index[x - 10*u, -15] for x in (2, -2))
    anchor = tuple(index[p] for p in OFF)
    need(len(outside) == d-4 and outside.isdisjoint(anchor), "seed correction")
    return len(coords), rows, anchor, outside


def memory(d, example, use_stim):
    """Propagate the injected X errors through every CNOT and track every detector."""
    n, rows, root, outside = geometry(d)
    word, orders, start, _, raised_flag = example
    anc, f1, f2 = n, n+1, n+2
    ops = []
    frame = [0] * (n + 3)
    results = []
    faults = 0

    def gate(name, *q):
        nonlocal faults
        ops.append((name, q))
        if name in ("R", "RX"):
            frame[q[0]] = 0
        elif name == "CX":
            frame[q[1]] ^= frame[q[0]]
        elif name == "X_ERROR":
            frame[q[0]] ^= 1
            faults += 1
        else:
            need(name in ("M", "MX"), name)
            results.append(frame[q[0]] if name == "M" else 0)
            return len(results) - 1
        return None

    for q in range(n):
        gate("R", q)
    check_bits, flag_bits, expected_flags = [], {}, set()
    remaining = set(outside)
    for t, pi in enumerate(orders):
        checks = []
        for kind in ("ZX" if t == 0 else "XZ"):
            x = kind == "X"
            for row in rows:
                flags = [f1] if len(row) == 4 else [f1, f2]
                gate("RX" if x else "R", anc)
                for f in flags:
                    gate("R" if x else "RX", f)
                if len(row) == 4:
                    targets = [row[0], f1, row[1], row[2], f1, row[3]]
                else:
                    targets = [row[q] if q < 8 else flags[q-8] for q in events(word, pi)]
                for j, target in enumerate(targets):
                    gate("CX", *((anc, target) if x else (target, anc)))
                    if x and row == root and j == start-1:
                        gate("X_ERROR", anc)
                    if x and t and target in remaining:
                        gate("X_ERROR", target)
                        remaining.remove(target)
                k = gate("MX" if x else "M", anc)
                if not x:
                    checks.append(k)
                for i, f in enumerate(flags, 1):
                    k = gate("M" if x else "MX", f)
                    flag_bits.setdefault((kind, row, i), []).append(k)
                    if x and row == root and i == raised_flag:
                        expected_flags.add(k)
        check_bits.append(checks)
    readout = [gate("M", q) for q in range(n)]
    need(faults == d-2 and not remaining, "fault locations")
    support = {i for i in range(n) if results[readout[i]]}
    need(support == outside | {root[i] for i in (0, 1, 2, 4)}, "logical support")

    def verify(bits, noisy):
        m = [[int(bits[k]) for k in check] for check in check_bits]
        need(not any(m[0]) and m[0] == m[1], "check differences")
        h = [sum(int(bits[readout[q]]) for q in row) % 2 for row in rows]
        need(h == m[1], "readout comparison")
        raised = {k for pair in flag_bits.values() for k in pair if bits[k]}
        need(raised == (expected_flags if noisy else set()), "flags")
        need(all(bits[i] == bits[j] for i, j in flag_bits.values()), "cumulative flags")
        need(sum(int(bits[k]) for k in readout) % 2 == int(noisy), "observable")

    verify(results, True)
    if use_stim:
        import stim

        for noisy in (False, True):
            circuit = stim.Circuit()
            for gate_name, q in ops:
                if gate_name == "X_ERROR":
                    if noisy:
                        circuit.append(gate_name, q, 1.0)
                else:
                    circuit.append(gate_name, q)
            for bits in circuit.compile_sampler(seed=12345).sample(shots=16):
                verify(bits, noisy)
    print(f"d={d} support={sorted(support)} faults={faults} raised={len(expected_flags)} "
          f"cumulative=0 checks=0 final=0 observable=1 stim={use_stim}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stim", action="store_true")
    args = parser.parse_args()
    for d in (7, 9):
        check_triples(d)
    for d in (5, 7, 9, 11, 17, 31):
        ex = FIRST if d == 5 else SECOND
        if d <= 9:
            check_prices(d, ex)
        memory(d, ex, args.stim)


if __name__ == "__main__":
    main()
