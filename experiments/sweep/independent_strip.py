"""Independent test for the repeated-round strip, using a third activity value.

0 means inactive, 1 active, 2 exempt from the detector charge. If counts
are combined, 2 also covers at least two different active blocks. Only a
combined count of exactly 1 is penalized. There are 576 input states.
"""
from collections import Counter
from heapq import heappop, heappush
from itertools import combinations, product
from math import inf

B = (0, 1)
C = (0, 1, 2)
F_ROWS = ((0, 1, 2, 3, 4, 5, 6, 7), (2, 4), (4, 6), (3, 5), (5, 7))
I_ROWS = ((4, 6), (5, 7), (6, 7))
EVEN = (0, 2, 4, 6)
ODD = (1, 3, 5, 7)
QUADS = tuple(product(B, repeat=4))
STATES = tuple(product(B, QUADS, B, C, C))
Z = tuple(product(B, repeat=8))


def mask(indices):
    return sum(1 << i for i in indices)


def price(e, interior):
    shapes = set()
    if interior:
        sources = ((0, 1, 3, 5, 7), (0, 1, 3, 5, 6))
    else:
        sources = ((0, 1, 2, 4, 6),)
    for source in sources:
        for y in combinations(source, 4):
            shapes.update((mask(y), 255 ^ mask(y)))
    v = max(2 * (e & y).bit_count() - e.bit_count() for y in shapes)
    triple = e if e.bit_count() <= 4 else e ^ 255
    if interior and v == 1 and triple.bit_count() == 3 and triple & 192 != 192:
        return 2
    return v


def table(interior):
    """All repetitions, via shortest paths on raw eight-bit masks and row states."""
    rows = [mask(row) for row in (I_ROWS if interior else F_ROWS)]
    moves = []
    # Cofaces use even overlaps, so complementing a pulse preserves its statuses.
    for e in range(1, 256):
        active = tuple((row & e).bit_count() % 2 for row in rows)
        moves.append((e, price(e, interior), active))
    if not interior:
        for i in range(8):
            moves.append((1 << i, 1, tuple(2 if r & (1 << i) else 0 for r in rows)))
    lookup = [{} for _ in range(256)]
    inactive = (0,) * len(rows)
    lookup[0][inactive] = 0
    queue = [(0, 0, inactive)]
    transitions = {}
    while queue:
        c, state, flags = heappop(queue)
        if lookup[state][flags] != c:
            continue
        if flags not in transitions:
            transitions[flags] = [
                (e, w, tuple(map(max, flags, act))) for e, w, act in moves
            ]
        for e, w, mark in transitions[flags]:
            dest = state ^ e
            if c+w < lookup[dest].get(mark, inf):
                lookup[dest][mark] = c + w
                heappush(queue, (c+w, dest, mark))
    if lookup != lookup[::-1]:
        raise AssertionError("complement mismatch")
    print("Interior" if interior else "Final", sum(map(len, lookup)),
          "attained states, maximum cost", max(max(v.values()) for v in lookup))
    return lookup


def effective(z, c, m, n):
    return mask(i for i in range(8) if z[i] ^ c ^ (1-m if i < 2 else 1-n if i >= 6 else 0))


def sign(z):
    return sum(z[::2]) - sum(z[1::2])


def end():
    """Right end of a final block, followed by the terminal A leg."""
    close = {}
    for a, b, x, n_f, n_s, n_h in product(B, B, B, C, C, C):
        n = 1 ^ a ^ b
        r = (1, n, a, b)
        charge = 2*x - 2
        for j in (n, a, b):
            charge += 2 * j * (1-x)
        charge += int(n_f == 1)
        charge += int(n_s == 1 and x == n == a)
        charge += int(n_h == 1 and x == a == b)
        key = r, n_f, n_s, n_h
        close[key] = min(charge, close.get(key, inf))
    return close


def extend(interior, future):
    """Prepend one interior block and keep all three pending counts."""
    backed = {}
    visits = 0
    for zi, mi, mf, a, b in product(Z, B, B, B, B):
        r = zi[4], zi[6], a, b
        le = zi[5], zi[7], a, b
        n = 1 ^ a ^ b
        v = effective(zi, 1, mi, n)
        debit = -2 if mi == 0 and zi[1] == 0 and (zi[3] == 0 or mf == 0) else 0
        base = sign(zi) + debit
        for (li, ri, si), w in interior[v].items():
            for ns, nh in product(C, C):
                nxt = mf, le, ri, min(ns + si, 2), nh
                charge = base + w + future[nxt]
                for nf in C:
                    k = r, nf, ns, nh
                    backed[k] = min(charge + int(nf + li == 1), backed.get(k, inf))
                    visits += 1
    print("Interior trials", visits)
    return backed


def step(final, continuation):
    """Prepend a final-row block and close the two incoming external checks."""
    ans = {s: inf for s in STATES}
    visits = 0
    for z, m in product(Z, B):
        l, r = z[::2], z[1::2]
        v = effective(z, 0, m, 1)
        for (own, ls, lh, rs, rh), price_f in final[v].items():
            for prev in B:
                cost = continuation.get((r, min(2, prev + own), rs, rh), inf)
                if cost == inf:
                    continue
                c = cost + sign(z) + price_f
                for ns, nh in product(C, C):
                    s = m, l, prev, ns, nh
                    val = c + int(ls+ns == 1) + int(lh+nh == 1)
                    ans[s] = min(ans[s], val)
                    visits += 1
    print("Final trials", visits)
    return ans


def main():
    last, inside = table(False), table(True)
    potential = step(last, end())
    if inf in potential.values():
        raise AssertionError("uncovered potential")
    print("Potential", sorted(Counter(potential.values()).items()))
    transition = step(last, extend(inside, potential))
    diff = Counter(transition[s] - potential[s] for s in STATES)
    print("Inductive excess", sorted(diff.items()))
    if min(diff) < 0:
        raise AssertionError("inductive inequality")
    values = []
    for x, m, a, b in product(B, repeat=4):
        n = 1 ^ a ^ b
        l = 1-x, x ^ n, a, b
        initial = 2*x-2 + 2*(1-x)*m
        values.append(initial + potential[m, l, 0, 2, 2])
    print("Left end excess", sorted(Counter(values).items()))
    if min(values) < 0:
        raise AssertionError("left endpoint")


if __name__ == "__main__":
    main()
