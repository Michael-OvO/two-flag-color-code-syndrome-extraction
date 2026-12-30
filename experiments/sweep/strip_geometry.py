"""Independent geometry check for fixed_strip.py at all L >= 1.

Use F_i = (i,j) with L = i+j+1. The two coordinates have independent
classes 0, 1, 2+2u, 3+2u for u>=0. After translation only parity and
negative coordinates need classification. pos() rejects any translation
that could make the result ambiguous on an unbounded class. All names
of faces, squares and sites below are offsets relative to F_i.
"""

from collections import defaultdict
from itertools import product

from fixed_strip import F_TOUCH, I_TOUCH
from symbolic_geometry import OCT, SQ, check, lookup

F, NEXT = (0, 0), (1, -1)
PREV, I = (-1, 0), (0, -1)
LEFT_H, H = (0, 1), (1, 0)


def q(f, r):
    x, y = OCT[r]
    return x - 10 * f[0], y - 10 * f[1]


def chart(i, j):
    # Reflect when L is even. The row parity of the new F strip is zero.
    eps = (i + j) % 2

    def pos(f):
        a, b = i + f[0], j + f[1]
        check((i < 2 or a >= 0) and (j < 2 or b >= 0), "unstable shift", i, j, f)
        return a, b

    def kind(f):
        a, b = pos(f)
        if min(a, b) >= 0:
            if sum(f) <= 0:
                return "full"
            if sum(f) == 1:
                return "hyp"
        if b == -1 and a >= 0 and sum(f) <= 0 and a % 2 != eps:
            return "top"
        if a == -1 and b >= 0 and sum(f) <= 0 and b % 2 == eps:
            return "right"
        return "virtual"

    def pred(f):
        p = (sum(pos(f)) + eps) % 2
        return f[0] + p - 1, f[1] - p

    def square(f, r):
        ((s, _),) = lookup(q(f, r), SQ.items())
        return s if min(pos(s)) >= 0 and sum(s) <= 1 else None

    # Every chain ends with F_i -> H_i except the chain A_L -> H_L.
    check(kind(F) == "full" and kind(LEFT_H) == kind(H) == "hyp", i, j)
    check(pred(LEFT_H) == F and pred(H) == NEXT and pred(F) == PREV, i, j)
    check(kind(PREV) == ("full" if i else "right"), i, j)
    check(kind(I) == ("full" if j else "virtual"), i, j)
    check(kind(NEXT) == ("full" if j else "top") and pred(NEXT) == I, i, j)
    if j:
        e = pred(I)
        check(kind(e) == ("full" if j > 1 else "top"), i, j)
        check(q(I, 3) == q(e, 6) and square(e, 6) == NEXT, "prefix", i, j)
        check(square(I, 0) == square(I, 1) == I, "interior NE", i, j)
    if not i:
        check(kind(pred(PREV)) == "virtual" and q(PREV, 3) == q(pred(PREV), 6), i, j)
        check(square(PREV, 3) == F and square(PREV, 7) == LEFT_H, "left start", i, j)
        check(q(F, 0) == q(PREV, 5) and q(F, 2) == q(PREV, 7), i, j)
        check(q(F, 4) == q(LEFT_H, 1) and q(F, 6) == q(LEFT_H, 3), i, j)

    # The queried link labels give both ends of each interface. If j=0,
    # I is virtual, NEXT is A_L and only its slots 2,4,6 are used.
    check(square(F, 0) == square(F, 1) == F and square(F, 6) is square(F, 7) is None, i, j)
    check(square(I, 6) == square(I, 7) == square(H, 0) == square(H, 1) == H, i, j)
    check(q(F, 1) == q(I, 4) and q(F, 3) == q(I, 6), i, j)
    check(q(F, 5) == q(H, 0) and q(F, 7) == q(H, 2), i, j)
    if j:
        check(q(NEXT, 0) == q(I, 5), i, j)
    else:
        check(square(NEXT, 6) is None, "right end", i, j)
    check(q(NEXT, 2) == q(I, 7) and q(NEXT, 4) == q(H, 1) and q(NEXT, 6) == q(H, 3), i, j)

    # Recover every full block touching each charged row and every site
    # on that row outside the union of the F blocks. No two F blocks
    # may contain the same site, since its two octagons differ in row.
    def contacts(sites, expected, external):
        groups = defaultdict(set)
        leftover = set()
        for site in sites:
            count = 0
            for f, r in lookup(site, enumerate(OCT)):
                if kind(f) == "full":
                    groups[f].add(r)
                    count += sum(f) == 0
            check(count <= 1, "overlapping F", i, j, site)
            if not count:
                leftover.add(site)
        check(groups == {f: set(t) for f, t in expected.items()}, i, j, groups)
        check(leftover == {q(NEXT, r) for r in external}, i, j, leftover)

    active = {F: F_TOUCH[0]}
    if i:
        active[PREV] = I_TOUCH[1]
    if j:
        active[I] = I_TOUCH[0]
    contacts([q(F, r) for r in range(8)], active, ())
    hs, ss = {F: F_TOUCH[4]}, {F: F_TOUCH[3]}
    if j:
        hs[NEXT], ss[NEXT], ss[I] = F_TOUCH[2], F_TOUCH[1], I_TOUCH[2]
    contacts([q(H, r) for r in range(4)], hs, () if j else (4, 6))
    contacts([(x - 10, y) for x, y in SQ.values()], ss, () if j else (2, 4))


if __name__ == "__main__":
    for row, col in product(range(4), repeat=2):
        chart(row, col)
    print("All 16 symbolic strip charts passed.")
