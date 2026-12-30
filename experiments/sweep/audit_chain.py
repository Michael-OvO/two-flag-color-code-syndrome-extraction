"""Independent finite check for the all-distance chain argument.

Run with Python 3.10+ and the standard library. This rederives T from T9.
It checks closure for arbitrary chain lengths. Geometry checks in the
second half are finite tests of the identification of chains with patches.
"""

import sys
from collections import defaultdict
from itertools import combinations, product

OFF = ((5, 2), (2, 5), (5, -2), (-2, 5), (2, -5), (-5, 2), (-2, -5), (-5, -2))
SQUARE = ((5, 2), (2, 5), (8, 5), (5, 8))
BITS = (0, 1)


def require(ok, detail):
    if not ok:
        raise AssertionError(detail)


def toll(c, last):
    """T0 or T2 at the last row, T1 or T3 in the bulk."""
    masks = set()
    for corner in (6,) if last else (6, 7):
        for subset in combinations([0, 1, 2, 4, corner], 4):
            m = sum(1 << (i ^ c) for i in subset)
            masks.update((m, 255 ^ m))
    return [max(2 * (v & m).bit_count() - v.bit_count() for m in masks) for v in range(256)]


def zval(c, m, n, i, bit):
    square_flip = 1 - m if i < 2 else 1 - n if i >= 6 else 0
    return c ^ bit ^ square_flip


def zbits(c, m, n, v):
    return tuple(zval(c, m, n, i, (v >> i) & 1) for i in range(8))


def build_tiles():
    """All possible zero-defect full faces. Use all 256 masks and both spins."""
    zero = defaultdict(set)
    count = 0
    for c, last in product(BITS, repeat=2):
        t = toll(c, last)
        for m, n in product(BITS, repeat=2):
            if last and not n:
                continue
            for error, spin in product(range(256), BITS):
                v = error ^ (255 * spin)
                z = zbits(c, m, n, v)
                r = t[error] + sum(z[::2]) - sum(z[1::2])
                count += 1
                require(r >= 0 and r % 2 == 0, ("R", c, m, n, error, spin))
                if not r:
                    # k-chain incidences are precisely local bits c,c+2,c+4,c+6.
                    a, b, p, q = z[c::2]
                    if m == 0 and a == 1 - c:
                        require(b == c and p == c and (n == 0 or q == c), ("lemma", z))
                    zero[c, last, m].add((a, b, p, q, n))
    return zero, count


def finite_closure(zero, weaken=False):
    """Find every state with zero accumulated defect.

    A state (c,m,n,p,q) enters a face of parity c and northeast square m.
    n is the southwest square of the preceding face, equal to the northeast
    square of the following one. p and q are the two outgoing bits of the
    preceding face. No constraints from the rest of the lattice are imposed.
    """

    def joins(c, p, q, a, b):
        if c == 0:  # odd predecessor -> even current
            return p <= a and (weaken or q <= b)
        return p >= a and (weaken or q >= b)

    start = set()
    for c, m, n in product(BITS, repeat=3):
        # Real leg of spin zero. Its predecessor virtual edge is determined by m.
        if c == 0:  # B_b has parity 1, preceding virtual vertex has parity 0.
            if 1 <= 1 - m:
                start.add((c, m, n, 1, n))
        else:  # A_a has parity 0, preceding virtual vertex has parity 1.
            if m <= 0:
                start.add((c, m, n, 0, 1 - n))

    def advance(front, last):
        nxt = set()
        for c, m, n, p, q in front:
            for a, b, pp, qq, nn in zero[c, last, m]:
                if joins(c, p, q, a, b):
                    nxt.add((1 - c, n, nn, pp, qq))
        return nxt

    bulk = start.copy()
    while True:
        nxt = advance(bulk, False)
        if nxt <= bulk:
            break
        bulk |= nxt

    # A chain either has no full face, or some bulk and one last full face.
    finals = start | advance(bulk, True)
    exits = set()
    for c, m, n, p, q in finals:
        if n != 1:  # preceding face abuts the hypotenuse
            continue
        for spin in BITS:
            a, b = zbits(c, m, 1, 255 * spin)[c : c + 3 : 2]
            if joins(c, p, q, a, b):
                exits.add((c, m, n, p, q, spin))
    return start, bulk, finals, exits


def site(face, i):
    a, b = face
    dx, dy = OFF[i]
    return (dx - 10 * a, dy - 10 * b)


def check_geometry(L):
    d = 2 * L + 3
    full = {(a, b): tuple(range(8)) for a in range(L) for b in range(L - a)}
    hyp = {(a, L - a): (0, 1, 2, 3) for a in range(L + 1)}
    top = {(a, -1): (2, 4, 6, 7) for a in range(1, L + 1, 2)}
    right = {(-1, b): (3, 5, 6, 7) for b in range(0, L + 1, 2)}
    real = full | hyp | top | right
    legs = set(top) | set(right)
    points = {site(f, i) for f in real for i in real[f]}
    sq = {}
    for a in range(L + 1):
        for b in range(L + 1 - a):
            for dx, dy in SQUARE:
                q = (dx - 10 * a, dy - 10 * b)
                require(q not in sq, ("square overlap", q))
                sq[q] = (a, b)
    points.update(sq)
    require(len(points) == (d * d + 2 * d - 1) // 2, ("qubit count", d))
    edge_end = site((-1, L), 6) if L % 2 == 0 else site((L, -1), 7)
    boundary = {site(f, i) for f in hyp for i in (2, 3)} | {edge_end}
    require(len(boundary) == d and boundary == points - sq.keys(), ("hyp boundary", d))

    # Recover both endpoints solely from the point coordinates.
    inc = defaultdict(set)
    for x, y in points:
        ends = []
        for i, (dx, dy) in enumerate(OFF):
            if (dx - x) % 10 == (dy - y) % 10 == 0:
                f = ((dx - x) // 10, (dy - y) // 10)
                inc[f].add(i)
                ends.append((f, i))
        require(len(ends) == 2, ("incidences", x, y))
        ends.sort(key=lambda item: item[1] % 2)
        (f, i), (g, j) = ends
        require((i, j) in ((0, 5), (2, 7), (4, 1), (6, 3)), ("link", ends))
        require((sum(f) + sum(g)) % 2 == 1, ("parities", ends))
        for delta in BITS if (x, y) in sq else (1,):
            b1 = zval(sum(f) % 2, delta, delta, i, 0)
            b2 = zval(sum(g) % 2, delta, delta, j, 0)
            for u, v in product(BITS, repeat=2):
                ze, zo = b1 ^ u, b2 ^ v
                require((delta ^ u ^ v) == ze - zo + 2 * zo * (1 - ze), ("identity", ends, delta, u, v))
    for f in real:
        require(inc[f] == set(real[f]), ("real", f))
    for f in full:
        a, b = f
        for i in (0, 1):
            require(sq[site(f, i)] == f, ("first square", f))
        for i in (6, 7):
            require(sq.get(site(f, i)) == ((a + 1, b + 1) if a + b < L - 1 else None), ("last square", f))
    # Exactly expand the nonfull R contribution as an integer affine polynomial.
    # x XOR s = x + s - 2xs on each incidence, then complement when beta requires.
    poly = defaultdict(int)
    for f in set(inc) - set(full):
        for i in inc[f]:
            sign = (-1) ** i
            parity = sum(f) % 2
            v = []
            if f in real:
                v.append(("x", f))
            if i in (0, 1, 6, 7) and site(f, i) in sq:
                v.append(("s", sq[site(f, i)]))
                parity ^= 1
            if parity:
                poly[()] += sign
                sign *= -1
            for k in range(1, len(v) + 1):
                for monomial in combinations(v, k):
                    poly[monomial] += sign * (-2) ** (k - 1)
    poly = {term: c for term, c in poly.items() if c}
    require(poly == {(): 1} | {(("x", f),): 2 for f in legs}, ("nonfull", d, poly))

    chains = set()
    used_edges = set()
    used_full = set()
    used_hyp = set()
    for f in legs:
        a, b = f
        k = b - a + int((a + b) % 2 == 0)
        require(k not in chains, ("key", d, k))
        chains.add(k)
        g = (a - 1, b) if f in top else (a, b - 1)
        i, j = (7, 2) if f in top else (6, 3)
        point = site(g, i)
        require(g not in real and i in inc[g] and point == site(f, j), ("virtual edge", d, g))
        require(point not in used_edges, ("virtual collision", d, point))
        used_edges.add(point)
        for m, n in product(BITS, repeat=2):
            c = sum(f) % 2
            zpred = zval(1 - c, m, m, i, 0)
            zleg = zval(c, 0, n, j, 0)
            p, h = zbits(c, 0, n, 0)[4 + c :: 2]
            require((zpred, zleg, p, h) == (m ^ c, c, c, (1 - n) ^ c), ("leg", d, f, m, n))
        prev = g
        while sum(f) < L:
            c = sum(f) % 2
            u = (f[0] + c, f[1] + 1 - c)
            require(u in full or u in hyp, ("successor", d, u))
            require(u[1] - u[0] + c == k, ("chain conservation", d, u, k))
            require(sq[site(prev, 7 - c)] == sq[site(u, c ^ 1)], ("shared square", d, prev, u))
            for i, j in ((4 + c, 1 - c), (6 + c, 3 - c)):
                point = site(f, i)
                require(i in inc[f] and j in inc[u] and site(u, j) == point, ("edge", d, f, i, u, j))
                require(point not in used_edges, ("collision", d, point))
                used_edges.add(point)
            if u in full:
                require(u not in used_full, ("overlap", d, u))
                used_full.add(u)
            else:
                require(site(f, 6 + c) not in sq, ("terminal n", d, f))
                used_hyp.add(u)
            prev, f = f, u
    require(len(chains) == L + 1 and used_full == set(full) and used_hyp == set(hyp), ("chain cover", d))
    return len(chains), len(used_edges)


if __name__ == "__main__":
    zero, count = build_tiles()
    start, bulk, finals, exits = finite_closure(zero)
    require(not exits, ("counterexample", exits))
    require(finite_closure(zero, True)[-1], "negative control failed")
    print(
        f"Checked {count} masks with spins, {len(start)} initial states, "
        f"{len(bulk)} reachable bulk states, {len(finals)} candidate finals, no exit."
    )
    print("Negative control deleting the second comparison admits an exit.")
    limits = list(map(int, sys.argv[1:])) or list(range(5, 102, 2))
    for d in limits:
        require(d >= 5 and d % 2 == 1, d)
        n, e = check_geometry((d - 3) // 2)
        print(f"d={d} OK {n} chains {e} edges")
