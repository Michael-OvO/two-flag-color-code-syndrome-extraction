"""T6 witnesses for every listed boundary shape in CROSSING_ALL_D.md.

Requires Python 3.10+ and the standard library. Optional --stim samples
complete ideal and injected Clifford circuits. No generator or schedule lists.
"""
import argparse
from functools import cache

OFF = ((5, 2), (2, 5), (5, -2), (-2, 5), (2, -5), (-5, 2), (-2, -5), (-5, -2))
SQUARE = ((5, 2), (2, 5), (8, 5), (5, 8))


def need(ok, label):
    if not ok:
        raise AssertionError(label)


def events(word, order):
    it = iter(map(int, order))
    return [next(it) if c == "D" else 7 + int(c) for c in word]



BASE = events("12DDD1DDDD2D", "06723145")
PULSE = {u: events("1DDD12DDDD2D", order) for u, order in (
    (0x0B, "01325467"), (0x1C, "24305167"), (0x4C, "26305417"), (0x58, "46325017"))}
W4 = (0, 4, 1, 2, 4, 3)
SHAPES = (0x17, 0x47, 0x53)


def check_prices():
    for label, seq in [(0, BASE), *PULSE.items()]:
        columns = []
        for j in range(len(seq)):
            e = 0
            for q in seq[j:]:
                e ^= 1 << q
            columns.append(e)
        costs = {0: 0}
        for e in columns + [256, 512]:
            for v, w in list(costs.items()):
                costs[v ^ e] = min(w + 1, costs.get(v ^ e, 100))
        # Complement pairs give an absolute score. The baseline must
        # satisfy T1 and T3 together, the target pulses only T0.
        bases = (0x57,) if label else (0x57, 0x97, 0xAB, 0x6B)
        for five in bases:
            for j in range(8):
                if five >> j & 1:
                    y = five ^ (1 << j)
                    need(all(costs[m] >= abs(4-(m ^ y).bit_count()) for m in range(256)),
                         ("toll", label, five, j))
        if label:
            need(columns[5] == 255 ^ label, "unit triple")


def sites(a, b, offsets=OFF):
    return tuple((x - 10*a, y - 10*b) for x, y in offsets)


def exterior(i, b, shape):
    """Grow the d=7 seed, or its d=5 left-end counterpart."""
    if i == 0:
        need(shape == 0x53, "left endpoint")
        points = {(8, -5)}
        alpha, gamma = 0, 1
    else:
        points = {(5, -2), (2, -5), {0x17: (-5, -12), 0x47: (-5, -8), 0x53: (-2, -5)}[shape]}
        alpha, gamma = 1, 0
    for _ in range(i - alpha):
        points = {(x-10, y) for x, y in points}
        points.update(sites(-1, gamma)[6:])
        alpha += 1
        gamma += 1
    for _ in range(b):
        points = {(x, y-10) for x, y in points}
        points.update(sites(alpha, -1)[6:])
        alpha += 1
    return points


@cache
def geometry(L):
    """Coordinates use the normalized frame. Weight-four rows keep project order."""
    faces = {}
    for s in range(L+1):
        for a in range(s+1):
            b = s-a
            faces["S", a, b] = sites(a, b, SQUARE)
            faces["O", a, b] = sites(a, b, OFF if s < L else OFF[:4])
        if (L-s) % 2 == 0:
            faces["O", s, -1] = tuple(sites(s, -1)[j] for j in (2, 4, 6, 7))
        else:
            faces["O", -1, s] = tuple(sites(-1, s)[j] for j in (3, 5, 6, 7))
    coords = sorted(set().union(*faces.values()), key=lambda p: (sum(p), p[0 if L % 2 else 1]),
                    reverse=True)
    index = {q: i for i, q in enumerate(coords)}
    rows = {}
    for f, sites_f in faces.items():
        row = tuple(index[q] for q in sites_f)
        rows[f] = row if len(row) == 8 else tuple(sorted(row))
    need(len(index) == 2*len(rows)+1, "patch size")
    need(all(len(set(f).intersection(g)) % 2 == 0 for f in rows.values() for g in rows.values()),
         "intersections")
    return rows, index


def build(L, i, shape, k, control=False):
    d = 2*L+3
    b = L-1-i
    rows, index = geometry(L)
    n = len(index)
    anchor = ("O", i, b)
    prior = ("O", i-1, b)
    square = ("S", i+1, b)
    data = {index[q] for q in exterior(i, b, shape)}
    q_star = index[sites(i-1, b)[2 if i else 6]]
    need(len(data) == d-4 and q_star in data and q_star in rows[prior], "correction")
    logical = data | {q for j, q in enumerate(rows[anchor]) if shape >> j & 1}
    need(len(logical) == d and all(len(logical.intersection(row)) % 2 == 0
                                   for row in rows.values()), "seed")
    need(k.bit_count() % 2 == 0 and (k & shape).bit_count() % 2, "bad mask")
    u, v = 0x0B, 0x0B ^ shape
    reverse = bool((k & u).bit_count() % 2)
    order = (v, u) if reverse else (u, v)
    other = [f for f in rows if f not in (prior, anchor)]
    order_rows = [anchor] + ([prior] + other if reverse else other + [prior])
    # Choose arbitrary even masks for all non-target self pairs, even
    # for weight-four rows. Their values cannot affect the witness.
    masks = {}
    for j, f in enumerate(order_rows):
        a = (j * 37 + k) % (1 << len(rows[f]))
        masks[f] = a ^ (a.bit_count() % 2)
    masks[anchor] = 255 if control else k
    need(all(m.bit_count() % 2 == 0 for m in masks.values()), "crossing")
    ops, injected = [], {}
    fresh = iter(range(n, n+12*len(rows)))

    def gate(name, *q, key=None):
        ops.append((name, q, key))
        return len(ops)-1

    for q in range(n):
        loc = gate("R", q)
        if reverse and q in data and q != q_star:
            injected[loc] = (q,)

    for t, pulse in enumerate(order):
        last = {}
        for f in order_rows:
            row = rows[f]
            seq = (PULSE[pulse] if f == anchor else BASE) if len(row) == 8 else W4
            wires = {}
            for x in (True, False):
                anc = next(fresh)
                flags = tuple(next(fresh) for _ in range(len(row)//4))
                gate("RX" if x else "R", anc)
                for flag in flags:
                    gate("R" if x else "RX", flag)
                wires[x] = anc, flags
            for step, pos in enumerate(seq):
                first = bool(masks[f] >> pos & 1)
                for x in (first, not first):
                    anc, flags = wires[x]
                    q = (row + flags)[pos]
                    loc = gate("CX", *((anc, q) if x else (q, anc)))
                    if q < n:
                        last[q] = loc
                    if f == anchor and x and step == 4:
                        injected[loc] = (anc,)
                    if t == 0 and not x and f == prior and q == q_star:
                        injected[loc] = (q,) if reverse else (q, anc)
            for x, (anc, flags) in wires.items():
                loc = gate("MX" if x else "M", anc, key=None if x else "check")
                if t == 0 and not x and f == square:
                    injected[loc] = (anc,)
                for flag in flags:
                    gate("M" if x else "MX", flag, key="flag")
        if not t and not reverse:
            for q in data - {q_star}:
                injected[last[q]] = (q,)
    for q in range(n):
        gate("M", q, key="readout")
    need(len(injected) == d-1, "fault count")
    return ops, injected, logical, list(rows.values())


def verify(case, control, stim):
    ops, faults, logical, rows = case
    frame, keys, result = set(), [], []
    for i, (name, q, key) in enumerate(ops):
        if name == "CX" and q[0] in frame:
            frame ^= {q[1]}
        elif name in ("R", "RX"):
            frame.discard(q[0])
        if i in faults:
            need(set(faults[i]).issubset(q), "physical location")
            frame.symmetric_difference_update(faults[i])
        if name in ("M", "MX"):
            keys.append(key)
            result.append(int(name == "M" and q[0] in frame))

    def check(bits, injected):
        measurements = [x for key, x in zip(keys, bits, strict=True) if key == "check"]
        need(sum(measurements) == int(injected and control), "Z measurement")
        need(not any(x for key, x in zip(keys, bits, strict=True) if key == "flag"), "flag")
        readout = {i for i, x in enumerate(bits[keys.index("readout"):]) if x}
        need(all(len(readout.intersection(r)) % 2 == 0 for r in rows), "final syndrome")
        need(len(readout) % 2 == int(injected), "observable")
        return readout
    need(check(result, True) == logical, "logical support")
    if stim:
        for errors in ({}, faults):
            circuit = stim.Circuit()
            for i, (name, q, _) in enumerate(ops):
                if name == "M" and i in errors:
                    circuit.append("X_ERROR", errors[i], 1)
                circuit.append(name, q)
                if name != "M" and i in errors:
                    circuit.append("X_ERROR", errors[i], 1)
            for bits in circuit.compile_sampler(seed=97).sample(shots=8):
                check(bits, bool(errors))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stim", action="store_true")
    parser.add_argument("--all-k", action="store_true")
    parser.add_argument("--max-d", type=int, default=11)
    args = parser.parse_args()
    need(args.max_d >= 5 and args.max_d % 2 == 1, "odd maximum d>=5")
    stim = None
    if args.stim:
        import stim
    check_prices()
    for L in range(1, (args.max_d-3)//2+1):
        count = 0
        for i in range(L):
            for y in SHAPES if i else (0x53,):
                for parity in (0, 1):
                    candidates = [k for k in range(256) if k.bit_count() % 2 == 0
                                  and (k & y).bit_count() % 2 and (k & 11).bit_count() % 2 == parity]
                    need(len(candidates) == 32, "mask count")
                    for k in candidates if args.all_k else candidates[:1]:
                        for control in (False, True):
                            verify(build(L, i, y, k, control), control, stim)
                        count += 1
        print("d", 2*L+3, "anchors", L, "witnesses and controls", count,
              "faults", 2*L+2, "Stim", bool(stim))


if __name__ == "__main__":
    main()
