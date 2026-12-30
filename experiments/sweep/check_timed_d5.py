"""Gate-level regressions for timed_d5.py, Python 3.10+, standard library."""
from collections import Counter
from itertools import combinations, count
from random import Random

from check_mixed import D5, need
from timed_d5 import Round, distance, repeated_distance

P = "1DDD12DDDD2D"
Q = "12DD1DDDDD2D"
FIRST = (P, "03415267")
SECOND = (P, "12305467")
LOW = (P, "03145267")
HIGH = (Q, "05132476")
A, B, C, D = ((P, order) for order in ("34605127", "01325467", "46703125", "01723465"))
ORDERS = (FIRST, SECOND, LOW, HIGH, A, B, C, D)
EVEN = [k for k in range(256) if k.bit_count() % 2 == 0]


def build(plan):
    """Build full X and Z gadgets, using fresh ancillas and private flags."""
    gates = [("R", q, 0) for q in range(17)]
    wires = count(17)
    sign = count(9)  # Bit 0 is logical. Bits 1 to 8 are the final syndrome.
    rounds = []
    for (word, pi), groups in plan:
        xtime, ztime = [None] * 8, [{} for _ in D5]
        used = set()

        def gadget(x, j, used=used, word=word, pi=pi):
            need((x, j) not in used, "duplicate gadget")
            used.add((x, j))
            a = next(wires)
            flags = [next(wires) for _ in range(2 if j == 7 else 1)]
            gates.append(("RX" if x else "R", a, 0))
            gates.extend(("R" if x else "RX", f, 0) for f in flags)
            row = D5[j]
            if j == 7:
                labels = iter(map(int, pi))
                targets = [row[next(labels)] if c == "D" else flags[int(c)-1] for c in word]
            else:
                targets = [row[0], flags[0], row[1], row[2], flags[0], row[3]]
            return a, flags, targets

        for kind, j, earlier in groups:
            parts = {x: gadget(x, j) for x in (True, False) if ("X" if x else "Z") in kind}
            for k in range(12 if j == 7 else 6):
                q = next(iter(parts.values()))[2][k]
                x_first = q >= 17 or earlier >> D5[j].index(q) & 1
                for x in ((True, False) if x_first else (False, True)):
                    if x not in parts:
                        continue
                    a, _, targets = parts[x]
                    q = targets[k]
                    if q < 17:
                        if x and j == 7:
                            xtime[D5[j].index(q)] = len(gates)
                        if not x:
                            ztime[j][q] = len(gates)
                    gates.append(("CX", a, q) if x else ("CX", q, a))
            for x, (a, flags, _) in parts.items():
                gates.append(("MX", a, 0) if x else ("M", a, 1 << next(sign)))
                for f in flags:
                    gates.append(("M", f, 1 << next(sign)) if x else ("MX", f, 0))
        need(len(used) == 16, "incomplete round")
        rounds.append(Round(word, pi, tuple(xtime), tuple(ztime)))
    for q in range(17):
        effect = 1 + sum(2 << j for j, row in enumerate(D5) if q in row)
        gates.append(("M", q, effect))
    return gates, rounds


def exact(gates):
    """Backward propagation of ALL physical X columns, including both-wire faults."""
    single = {0}
    influence = {}
    for name, a, b in reversed(gates):
        if name == "CX":
            single.update((influence[a], influence[b], influence[a] ^ influence[b]))
            influence[a] ^= influence[b]
        elif name in ("R", "RX"):
            single.add(influence.pop(a))
        else:
            need(name in ("M", "MX"), "unknown gate")
            influence[a] = b
            single.add(b)
    need(not influence, "uninitialized wires")
    if 1 in single:
        return 1
    pairs = {a ^ b for a in single for b in single}
    if 1 in pairs:
        return 2
    if any((a ^ 1) in pairs for a in single):
        return 3
    if any((a ^ 1) in pairs for a in pairs):
        return 4
    return 5  # Known upper bound by five final measurement flips.


def split(order):
    return [(x, j, 0) for x in order for j in range(8)]


def partially_interleaved(k, reverse):
    order = [0, 2, 1, 3, 4, 5, 6] if reverse else range(7)
    return [("X", j, 0) for j in range(7)] + [("XZ", 7, k)] + [("Z", j, 0) for j in order]


def shuffled(rng):
    groups = []
    for j in range(8):
        if rng.randrange(2):
            groups.append(("XZ", j, rng.choice(EVEN) if j == 7 else rng.choice(EVEN[:8])))
        else:
            groups.extend([("X", j, 0), ("Z", j, 0)])
    rng.shuffle(groups)
    return groups


def main():
    results = Counter()

    def verify(plan, expected=None):
        gates, rounds = build(plan)
        a = distance(iter(rounds))
        b = exact(gates)
        need(a == b and (expected is None or b == expected), (a, b, expected, plan))
        need(repeated_distance(iter(rounds), 1) == b, "one period")
        need(repeated_distance(iter(rounds), 10**12) == distance(rounds*3), "join")
        results[len(rounds), b] += 1

    zx, xz = split("ZX"), split("XZ")
    verify([(FIRST, zx)], 5)
    verify([(FIRST, zx), (SECOND, xz)], 3)
    verify([(LOW, zx), (HIGH, xz)], 4)
    verify([(FIRST, zx), (SECOND, zx)], 5)
    # A bad pair can occur only at the join between adjacent periods.
    _, word = build([(SECOND, xz), (FIRST, zx)])
    need(distance(word) == 5 and repeated_distance(word, 2) == 3, "period boundary")
    need(exact(build([(SECOND, xz), (FIRST, zx)]*2)[0]) == 3, "period boundary gates")
    verify([(LOW, xz), (FIRST, zx), (SECOND, xz), (HIGH, zx)], 3)
    for first, second in ((A, B), (B, A), (C, D), (D, C)):
        reverse = first in (B, D)
        # K={0,2} sees B and D oddly, A and C evenly. Complement for the reverse order.
        k = 250 if reverse else 5
        for wrong in (False, True):
            g = partially_interleaved(k, reverse ^ wrong)
            verify([(first, g), (second, g)], 5 if wrong else 4)
        verify([(first, partially_interleaved(k, reverse)),
                (second, partially_interleaved(255 ^ k, reverse))], 5)
    # Generate all 90 ordered conflicting pairs by permuting the three
    # prefix labels and the five remaining labels of 01325467 within type.
    core, outer = {0, 1, 2, 4, 6}, {3, 5, 7}

    def schedule(pair, other):
        a, b = pair
        c, d, e = sorted(core.difference(pair))
        f, g = sorted(outer.difference([other]))
        return P, f"{a}{b}{other}{c}{f}{d}{e}{g}"

    for pair in combinations(sorted(core), 2):
        for other in sorted(outer):
            for pair2 in combinations(sorted(core.difference(pair)), 2):
                verify([(schedule(pair, other), zx), (schedule(pair2, other), xz)], 3)
    rng = Random(93401)
    for i in range(96):
        length = 2 + i % 3
        plan = [(rng.choice(ORDERS), shuffled(rng)) for _ in range(length)]
        verify(plan)
    print("Exact gate comparisons by (rounds, distance)", dict(sorted(results.items())))


if __name__ == "__main__":
    main()
