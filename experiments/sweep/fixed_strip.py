"""Finite check of the fixed-subround theorem in FIXED_STRIP.md.

Python >= 3.10. All code and data needed for this check are in this file.
Bits in masks are numbered from zero. The last block row has even colour.
"""
from collections import Counter
from functools import cache
from heapq import heappop, heappush
from itertools import combinations, product

BITS = (0, 1)
NIBBLES = tuple(product(BITS, repeat=4))
STATES = tuple(product(BITS, NIBBLES, BITS, range(3), BITS))

# Ordered lists of the tracked checks meeting each block.
# F, left square, left hypotenuse, right square, right hypotenuse.
F_TOUCH = ((0, 1, 2, 3, 4, 5, 6, 7), (2, 4), (4, 6), (3, 5), (5, 7))
# Left F, right F, intervening square.
I_TOUCH = ((4, 6), (5, 7), (6, 7))


def mask(indices):
    return sum(1 << i for i in indices)


def representative(x):
    return min(x, x ^ 255)


def tolls(interior, lift=True):
    """T0 on F and T3 on I. Raise the impossible unit triples on I."""
    shapes = []
    for end in ((6, 7) if interior else (6,)):
        for y in combinations((0, 1, 2, 4, end), 4):
            shapes.append(mask(y))
    for e in range(1, 128):
        # Reflect an I mask into T1 coordinates.
        v = ((e & 0x55) << 1) | ((e & 0xaa) >> 1) if interior else e
        price = max(abs(4 - (v ^ y).bit_count()) for y in shapes)
        if v.bit_count() == 5:
            v ^= 255
        if (interior and lift and price == 1 and (v & 0x17).bit_count() == 2
                and (v & 0x28).bit_count() == 1):
            price = 2
        yield e, price


def local(interior, lift=True):
    """Minimum cost for every aggregate and activation pattern."""
    rows = tuple(map(mask, I_TOUCH if interior else F_TOUCH))
    size = 1 << len(rows)
    moves = []
    for e, price in tolls(interior, lift):
        active = mask(i for i, r in enumerate(rows) if (r & e).bit_count() % 2)
        moves.append((e, price, tuple((h | active,) for h in range(size))))
    if not interior:
        for q in range(8):
            incident = mask(i for i, r in enumerate(rows) if r >> q & 1)
            targets = tuple(tuple(k for k in range(size) if not ((h ^ k) & ~incident))
                            for h in range(size))
            moves.append((representative(1 << q), 1, targets))
    # Pulses have positive cost. Empty and whole-block pulses do nothing.
    dist = [[None] * size for _ in range(128)]
    dist[0][0] = 0
    queue = [(0, 0, 0)]
    while queue:
        d, v, h = heappop(queue)
        if d != dist[v][h]:
            continue
        for e, price, targets in moves:
            w = d + price
            for k in targets[h]:
                old = dist[v ^ e][k]
                if old is None or w < old:
                    dist[v ^ e][k] = w
                    heappush(queue, (w, v ^ e, k))
    return [[(tuple(h >> j & 1 for j in range(len(rows))), w)
             for h, w in enumerate(row) if w is not None] for row in dist]


def face(z, colour, m, n):
    """Return the mask of v up to complement and the signed part of R."""
    v = mask(i for i, x in enumerate(z)
             if x ^ colour ^ (1-m if i < 2 else 1-n if i >= 6 else 0))
    return representative(v), sum(z[::2]) - sum(z[1::2])


def verify(lift=True):
    f_table = local(False)
    i_table = local(True, lift)

    @cache
    def block(m, even, odd):
        z = tuple(x for pair in zip(even, odd, strict=True) for x in pair)
        v, signed = face(z, 0, m, 1)
        return [(h, price + signed) for h, price in f_table[v]]

    def advance(state, tails):
        """Minimize over the F block and a right interface with tail costs."""
        m, even, prev, square, hyp = state
        best = None
        for (odd, active), tail in tails.items():
            for (own, sl, hl, sr, hr), base in block(m, even, odd):
                cost = base + (prev + own + active == 1) + (square + sl == 1) + (hyp + hl == 1)
                total = cost + tail[sr, hr]
                if best is None or total < best:
                    best = total
        return best

    # Close the rightmost F using the virtual A_(L-1) and real A_L.
    last = {}
    for a, b in product(BITS, repeat=2):
        n = 1 ^ a ^ b
        costs = {}
        for sr, hr in product(BITS, repeat=2):
            costs[sr, hr] = min(2*(1-x)*(n+a+b-1) + sr*(x == n == a) + hr*(x == a == b)
                                for x in BITS)
        last[(1, n, a, b), 0] = costs
    potential = {s: advance(s, last) for s in STATES}

    # One internal interface, carrying the potential at the next F.
    tails = {}
    for z, m, m_next, a, b in product(product(BITS, repeat=8), BITS, BITS, BITS, BITS):
        v, signed = face(z, 1, m, 1 ^ a ^ b)
        if m == 0 and z[1] == 0 and (z[3] == 0 or m_next == 0):
            signed -= 2
        odd = z[4], z[6], a, b
        even_next = z[5], z[7], a, b
        for (left, right, square), price in i_table[v]:
            tail = tails.setdefault((odd, left), {})
            for sr, hr in product(BITS, repeat=2):
                next_state = m_next, even_next, right, square + sr, hr
                cost = price + signed + potential[next_state]
                if (sr, hr) not in tail or cost < tail[sr, hr]:
                    tail[sr, hr] = cost

    step = [advance(s, tails) - potential[s] for s in STATES]
    # H_0 and its square are uncharged. Allow any incoming bits.
    start = []
    for x, m, a, b, sq, hyp in product(BITS, repeat=6):
        n = 1 ^ a ^ b
        state = m, (1-x, x ^ n, a, b), 0, sq, hyp
        start.append(potential[state] - 2*(x == m == 0))

    print("lift", lift, "states", len(potential), "entries", sum(map(len, f_table)), sum(map(len, i_table)))
    print("potential", dict(sorted(Counter(potential.values()).items())))
    print("minimum initial slack", min(start), "minimum step slack", min(step))
    return min(start), min(step)


if __name__ == "__main__":
    if verify() != (0, 0):
        raise AssertionError("induction failed")
    if verify(False)[1] >= 0:
        raise AssertionError("negative control did not break this induction")
