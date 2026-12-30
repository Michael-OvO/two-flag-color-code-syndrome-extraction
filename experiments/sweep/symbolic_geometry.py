"""Check the local geometry identities of chain.tex for unbounded L >= 1.

A chart at octagon (a,b) uses A=a+1, B=b+1, C=L-a-b. Each coordinate
ranges over 0,1,2,3,4+2u,5+2u with independent u>=0. Relative positions
are exact. Only signs, values ±1, zero and parities are queried after translations.
coords() checks every translated half-line stays above one. Hence replacing
all u by zero cannot change a decision. See SYMBOLIC_GEOMETRY.md.
"""

from collections import Counter
from itertools import product

OCT = ((5, 2), (2, 5), (5, -2), (-2, 5), (2, -5), (-5, 2), (-2, -5), (-5, -2))
SQ = {"R": (8, 5), "T": (5, 8), "B": (5, 2), "L": (2, 5)}
INDICES = {"F": range(8), "H": range(4), "A": (2, 4, 6, 7), "B": (3, 5, 6, 7), "V": ()}
ORIGIN = (0, 0)


def check(condition, *why):
    if not condition:
        raise AssertionError(why)


def lookup(p, offsets):
    """All translated centres with a vertex at p, by residues modulo ten."""
    for label, (x, y) in offsets:
        dx, dy = x - p[0], y - p[1]
        if dx % 10 == dy % 10 == 0:
            yield (dx // 10, dy // 10), label


def chart(cell):
    def coords(f):
        u, v = f
        out = tuple(n + shift for n, shift in zip(cell, (u, v, -u - v)))
        for start, x in zip(cell, out):
            check(start < 4 or x > 1, "ambiguous shift", cell, f)
        return out

    def kind(f):
        x, y, h = coords(f)
        if x > 0 and y > 0 and h >= 0:
            return "F" if h else "H"
        if x > 0 and y == 0 and h > 0 and x % 2 == 0:
            return "A"
        if x == 0 and y > 0 and h > 0 and y % 2 == 1:
            return "B"
        return "V"

    def layer(s, label):
        # Qubit numbering rule in twoflag.family, with t=L+1.
        x, y, h = coords(s)
        if x <= 0 or y <= 0:
            return False
        if h >= 0:
            return True
        if h != -1 or label not in "RT":
            return False
        if (sum(cell) - 1) % 2 == 0:
            return label != "R" or x != 1
        return label != "T" or y != 1

    def c(f):
        x, y, _ = coords(f)
        return (x + y) % 2

    def succ(f):
        p = c(f)
        return (f[0] + p, f[1] + 1 - p)

    def pred(f):
        p = c(f)
        return (f[0] + p - 1, f[1] - p)

    def outside(f, i):
        # The two hypotenuse slots and the one exceptional leg endpoint.
        k = kind(f)
        return (k == "H" and i in (2, 3)) or (coords(f)[2] == 1 and (k, i) in (("A", 7), ("B", 6)))

    A, B, C = cell
    k = kind(ORIGIN)
    p = c(ORIGIN)
    physical = set()
    overlaps = Counter()
    squares = {}
    other = {}
    for i, point in enumerate(OCT):
        ((s, label),) = lookup(point, SQ.items())
        links = set(lookup(point, enumerate(OCT)))
        links.remove((ORIGIN, i))
        ((g, j),) = links
        other[i] = (g, j)
        check(c(g) != p and i % 2 != j % 2 and (i in (0, 1, 6, 7)) != (j in (0, 1, 6, 7)), cell, i)
        real_square = kind(s) in "FH"
        present = real_square or i in INDICES[k] or j in INDICES[kind(g)]
        check(present == layer(s, label), "qubit layer", cell, i)
        check(int(present) == real_square + outside(ORIGIN, i) + outside(g, j), "partition", cell, i)
        if not present:
            continue
        check(min(coords(g)) >= 0, "domain", cell, i)
        physical.add(i)
        if real_square:
            squares[i] = s
            overlaps["square", s] += 1
        if kind(g) != "V":
            check(j in INDICES[kind(g)], "truncation", cell, i)
            overlaps["octagon", g] += 1

    if k != "V":
        check(physical == set(INDICES[k]), "support", cell)
        check(all(n == 2 for n in overlaps.values()), "odd overlap", cell)

    if k in "FH":
        check(squares[0] == squares[1] == ORIGIN, "NE square", cell)
    if k in "FAB":
        sw = (1, 1) if C > 1 else None
        check(squares.get(6) == squares.get(7) == sw, "SW square", cell)
        g = succ(ORIGIN)
        check(kind(g) in "FH" and pred(g) == ORIGIN, "successor", cell)
        check(other[4 + p] == (g, 1 - p) and other[6 + p] == (g, 3 - p), "step", cell)
        # The predecessor's SW phase gives the successor's NE phase.
        check(squares[2 + p] == g, "shared square", cell)
    if k != "V":
        h = pred(ORIGIN)
        check(succ(h) == ORIGIN and other[2 + p] == (h, 7 - p), "predecessor", cell)
        check(kind(h) in ("V" if k in "AB" else "FAB"), "source", cell)
    if k != "F":
        # Every occurrence of the same square shares the same bit.
        names = sorted(set(squares.values()))
        for spin in range(1 if k == "V" else 2):
            for values in product(range(2), repeat=len(names)):
                bits = dict(zip(names, values))

                def z(i, bits=bits, spin=spin):
                    delta = bits.get(squares.get(i), 1)
                    return spin ^ p ^ ((1 - delta) if i in (0, 1, 6, 7) else 0)

                r = sum((-1) ** i * z(i) for i in physical)
                if k in "AB" and not spin:
                    m = bits[squares[2 + p]]
                    n = bits.get(squares.get(6), 1)
                    virt = c(pred(ORIGIN)) ^ (1 - m)  # virtual slot 7-p
                    zo, ze = (z(2 + p), virt) if p else (virt, z(2 + p))
                    check((zo <= ze) == (m == 0), "start", cell, bits)
                    check((z(4 + p), z(6 + p)) == (p, 1 ^ p ^ n), "leg bits", cell, bits)
                if k == "H" and bits[ORIGIN] == 0:
                    check(z(p) != z(2 + p), "terminal", cell, bits)
                target = 2 * spin * (k in "AB")
                target += 2 * (B == 0 and C > 0 and A % 2 == 1)
                target -= 2 * (A == 0 and C > 0 and B % 2 == 1)
                target += int(B == 0 and C in (0, 1) and A % 2 == 1)
                check(r == target, "boundary", cell, spin, bits, r, target)
    return k


def verify():
    # Each square vertex uses a distinct residue with two incident octagons.
    U, V, W, Z = ORIGIN, (-1, 0), (0, -1), (-1, -1)
    pairs = {"B": {(U, 0), (V, 5)}, "L": {(U, 1), (W, 4)}, "T": {(W, 2), (Z, 7)}, "R": {(V, 3), (Z, 6)}}
    for label, point in SQ.items():
        check(len(list(lookup(point, SQ.items()))) == 1, point)
        ends = list(lookup(point, enumerate(OCT)))
        check(set(ends) == pairs[label], "square links", point)
        for (u, v), _ in ends:
            check(u in (-1, 0) and v in (-1, 0), "square coverage")
    counts = Counter(chart(f) for f in product(range(6), repeat=3) if sum(f) >= 3)
    print("Symbolic geometry for all L >= 1,", sum(counts.values()), "charts", dict(counts))


if __name__ == "__main__":
    verify()
