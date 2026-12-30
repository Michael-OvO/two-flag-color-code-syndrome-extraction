"""Finite lower-bound certificate for SUB on triangular 4.8.8 patches.

This check uses the T9 octagon profiles and covers every odd d >= 7.
See STRIP_CERTIFICATE.md for the derivation. No data files are used.
All lengths in the geometry may be symbolic.
A variable in an affine expression ranges over *all* nonnegative integers.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import cache
from itertools import combinations
from typing import NamedTuple


def check(ok: bool, msg: str = "invariant failed") -> None:
    if not ok:
        raise ArithmeticError(msg)


@dataclass(frozen=True, eq=False)
class Form:
    """c + h H + a A + b B, with H,A,B independently nonnegative integers."""

    c: int
    h: int = 0
    a: int = 0
    b: int = 0

    def __add__(self, other):
        z = other if isinstance(other, Form) else Form(other)
        return Form(self.c + z.c, self.h + z.h, self.a + z.a, self.b + z.b)

    __radd__ = __add__

    def __mul__(self, n):
        check(isinstance(n, int))
        return Form(self.c * n, self.h * n, self.a * n, self.b * n)

    __rmul__ = __mul__

    def __neg__(self):
        return self * (-1)

    def __sub__(self, z):
        return self + (-z)

    def __rsub__(self, z):
        return (-self) + z

    def __ge__(self, z):
        d = self - z
        if d.c >= 0 and min(d.h, d.a, d.b) >= 0:
            return True
        if d.c < 0 and max(d.h, d.a, d.b) <= 0:
            return False
        raise ArithmeticError(f"undecided sign {d}")

    def __le__(self, z):
        return -self >= -z

    def __eq__(self, z):
        d = self - z
        if d.c == d.h == d.a == d.b == 0:
            return True
        if d.c > 0 and min(d.h, d.a, d.b) >= 0:
            return False
        if d.c < 0 and max(d.h, d.a, d.b) <= 0:
            return False
        raise ArithmeticError(f"undecided equality {d}")

    def parity(self):
        check(not ((self.h | self.a | self.b) & 1))
        return self.c % 2

    def natural(self):
        check(self.h == self.a == self.b == 0 and self.c >= 0)
        return self.c


# Theorem T9 tolls. Use all 128 complement classes.
@cache
def tolls(kind: int) -> tuple[int, ...]:
    shapes = []
    for indices in combinations([0, 1, 2, 4, 6], 4):
        for tau in range(1 + (kind & 1)):
            y = sum(1 << (i ^ (kind >> 1) ^ (tau if i >= 6 else 0)) for i in indices)
            shapes.extend((y, y ^ 255))
    toll = tuple(max(2 * (e & y).bit_count() - e.bit_count() for y in shapes) for e in range(256))
    check(toll == toll[::-1])
    return toll[:128]


# At row v the accumulator has the check bits for v,v-1,v-2. Each row
# contains the five slots u=k+1,...,k-3. Slot 4 handles the final top half
# octagon for odd L. P denotes transformed parity on the hypotenuse.
SLOTS = 5
MASK = (1 << SLOTS) - 1
P = 1 << (3 * SLOTS)


class Actions(NamedTuple):
    old: str
    new: str
    old_terminal: tuple[int, int]
    new_terminal: tuple[int, int]
    top: bool


class Row(NamedTuple):
    generators: tuple[tuple[tuple[int, int], ...], ...]
    actions: Actions


@dataclass(frozen=True)
class Strip:
    """Sweep across k-2 < (x-y)/10 < k, with extended end caps."""

    L: Form
    k: Form

    def row(self, v: Form) -> Row:
        L, k = self.L, self.k
        eps = L.parity()
        K = L - 1 - eps
        first, last = k == K + 2, k == -K
        top = v == L
        # Add generators centred at row w before finalizing row v=w+1.
        w = v - 1
        gs = []

        def u(j):
            return k + 1 - j

        def bit(j, t):
            z = (v - t).natural()
            check(0 <= j < SLOTS and z < 3, "interaction range")
            return 1 << (SLOTS * z + j)

        def octagon(j, t):
            # Full octagons, hypotenuse halves, right and top halves.
            x = u(j)
            check((x - t).parity() == 0)
            if t >= x and t >= -x and t <= L:
                return bit(j, t)
            if x.parity() == 1 and t == x - 2 and x >= 1 and x <= L + 1:
                return bit(j, t)
            if x.parity() == 0 and t == -x - 2 and x <= -2 and x >= -L - 1:
                return bit(j, t)
            return 0

        def square(j, t):
            x = u(j)
            check((x - t).parity() == 1)
            if t >= x - 1 and t >= -x - 1 and t <= L - 1:
                return bit(j, t)
            return 0

        def data(mask):
            check(mask != 0)
            gs.append(((0, 0), (mask, 1)))

        # S(u,w) has R,T,B,L data sites. Their other incident checks lie
        # directly east, north, south or west of the square centre.
        for j in (1, 2, 3):
            if w.parity() == u(j).parity():
                continue
            s = square(j, w)
            if not s:
                continue
            if j != 1 or first:  # R,B have u(q) = u + 0.3
                data(s | octagon(j - 1, w) | octagon(j, w - 1))
                data(s | octagon(j - 1, w) | octagon(j, w + 1))
            if j != 3 or last:  # T,L have u(q) = u - 0.3
                data(s | octagon(j + 1, w) | octagon(j, w - 1))
                data(s | octagon(j + 1, w) | octagon(j, w + 1))

        # The two outer vertices of H(u,L) are not in squares. Include
        # the extra corner on the right for L even or on top for L odd.
        if top:
            for j in range(4):
                x = u(j)
                if x.parity() != eps or not (L >= x and L >= -x):
                    continue
                for sign in (-1, 1):
                    rel = 10 * (1 - j) + 7 * sign
                    if (first or rel < 0) and (last or rel > -20):
                        data(P | bit(j, L) | octagon(j - sign, L - 1))
            if first and not eps:
                data(P | octagon(1, L - 1))
            if last and eps:
                data(P | octagon(4, L - 1))

        # Full octagons centred at u=k and u=k-1. The eight local vertices
        # are in the prescribed schedule order. A missing square on this
        # list occurs exactly on the hypotenuse and contributes parity.
        def add_block(j):
            def site(a, b, c, d):
                sq = square(j + c, w + d)
                if not sq:
                    check(w + d == L)
                return bit(j, w) | octagon(j + a, w + b) | (sq or P)

            sites = (
                site(-1, -1, 0, -1),
                site(1, -1, 0, -1),
                site(-1, -1, -1, 0),
                site(1, -1, 1, 0),
                site(-1, 1, -1, 0),
                site(1, 1, 1, 0),
                site(-1, 1, 0, 1),
                site(1, 1, 0, 1),
            )

            def pattern(e):
                mask = 0
                for q in range(8):
                    if (e >> q) & 1:
                        mask ^= sites[q]
                return mask

            check(pattern(255) == 0)
            kind = 2 * w.parity() + int(w != L - 1)
            gs.append(tuple((pattern(e), price) for e, price in enumerate(tolls(kind))))

        for j in (1, 2):
            x = u(j)
            if w.parity() != x.parity() or not (w >= x and w >= -x):
                continue

            add_block(j)

        def action(j, empty):
            if empty:
                return "X", (0, 0)
            if top:
                return ("H1" if eps else "H0"), (0, 0)
            if v.parity():
                if v >= j and v >= -j:
                    return "AB", (0, 0)
                if j >= 1 and v == j - 2:
                    return "R", (0, 0)
            elif v >= j - 1 and v >= -j - 1:
                if j >= 1 and v == j - 1:
                    return "D", (0, 0)
                if j <= -1 and v == -j - 1:
                    check(j.a == j.b == 0)
                    return "N", (-2 * j.c, -2 * j.h)
                return "CD", (0, 0)
            return "X", (0, 0)

        old, c0 = action(k, first)
        new, c1 = action(k - 2, last)
        if top and last:
            # End charge -d in the slack, d = 2L+3.
            check(L.a == L.b == 0)
            c1 = (2 * L.c + 3, 2 * L.h)
        return Row(tuple(gs), Actions(old, new, c0, c1, top))


def family(name: str, eps: int, n: Form) -> Strip:
    """All distances d>=7 and all cuts with the indicated strip type."""
    h = Form(0, 1)
    if name == "first" or name == "last":
        K = 1 + 2 * h
        k = K + 2 if name == "first" else -K
    else:
        k = {"positive": 3 + 2 * h, "middle": Form(1), "negative": -1 - 2 * h}[name]
        T = {"positive": k, "middle": Form(1), "negative": 2 - k}[name]
        K = T + 2 * n
    return Strip(K + 1 + eps, k)


def bottom(name, k):
    if name in ("positive", "first"):
        return k - 4
    if name == "middle":
        return Form(-1)
    return -k - 1


def words(name, eps):
    short = family(name, eps, Form(0))
    B = bottom(name, short.k)

    def segment(strip, top, count):
        return tuple(strip.row(top - i) for i in range(count))

    yield "finite", segment(short, short.L, (short.L - B + 1).natural())
    if name not in ("first", "last"):
        long = family(name, eps, Form(1, 0, 1))
        # n>=1. The first 1+eps rows and the final T+2 down to B.
        yield "head", segment(long, long.L, 1 + eps)
        T = short.L - 1 - eps
        yield "tail", segment(long, T + 2, (T + 2 - B + 1).natural())
        # A bulk pair has A earlier pairs and B later pairs.
        bulk = family(name, eps, Form(2, 0, 1, 1))
        yield "bulk", segment(bulk, bulk.L - 1 - eps - 2 * Form(0, 0, 1), 2)


def track(action, st, bits, weight, outgoing):
    """Advance the two bits on one side by one row, returning a cost pair."""
    r, s = st & 1, st >> 1
    a, b = bits & 1, bits >> 1
    if action == "X":
        check(st == 0)
        if bits:
            return None
        return 0, weight[0], weight[1]
    if action in ("H0", "H1"):
        check(r == s)
        if action == "H0":
            check(b == 0)
            s ^= a
        else:
            check(a == 0)
            r ^= b
        return r + 2 * s, r + s, 0
    if action == "AB":
        # Odd row, A on the square, B on the octagon.
        r ^= a ^ b
        s ^= a
        return r + 2 * s, r + s, 0
    if action == "R":
        if a:
            return None
        if b != r:
            check(not outgoing, "a reachable new cut violates R")
            return None
        return 0, b, 0
    if action == "D":
        if a:
            return None
        return r ^ b, 0, 0
    # Even row, C on the octagon, D on the square.
    check(action in ("CD", "N"))
    r ^= b
    s ^= a ^ b
    if action == "N":
        return 0, r + weight[0] * s, weight[1] * s
    return r + 2 * s, r + s, 0


@cache
def read(row: Actions, st: int, low: int, mask: int):
    if low >> 4:
        return ()
    # Each of the old and new cuts has two track bits, r then s.
    # Only the first row can contribute to transformed parity.
    states = [st]
    if row.top:
        check(not st)
        states = []
        for p in range(1 if row.old == "X" else 2):
            new = p ^ mask
            if row.new == "X" and new == 0:
                continue
            states.append(3 * p | (0 if row.new == "X" else 12 * new))
    else:
        check(not mask)
    result = []
    for pair in states:
        x = track(row.old, pair & 3, low & 3, row.old_terminal, False)
        if x is None:
            continue
        y = track(row.new, pair >> 2, low >> 2, row.new_terminal, True)
        if y is None:
            continue
        result.append((x[0] + 4 * y[0], x[1] - y[1], x[2] - y[2]))
    return tuple(result)


def apply(rows, cost, slope=False):
    """Map low register bits to an exact minimum. Work over ordinary integers."""
    for row in rows:
        for choices in row.generators:
            # A generator contributes exactly one option. Use the previous
            # vector for every relaxation, including the free identity.
            check(choices[0] == (0, 0))
            result = cost.copy()
            for mask, price in choices[1:]:
                delta = mask << 4
                for st, value in cost.items():
                    x = st ^ delta
                    z = value + (0 if slope else price)
                    if x not in result or z < result[x]:
                        result[x] = z
            cost = result
        result = {}
        for st, value in cost.items():
            syndrome = st >> 4
            for state, base, rate in read(row.actions, st & 15, syndrome & MASK, syndrome // P):
                x = state | (((syndrome % P) >> SLOTS) << 4)
                z = value + (rate if slope else base)
                if x not in result or z < result[x]:
                    result[x] = z
        cost = result
    return cost


def run():
    # Every path has slack b + a H. Lower-bound b and a separately.
    # In each case the vector after the bulk pair is a fixed point.
    ends = 0
    loops = 0
    sizes = set()
    start = {0: 0}
    for name in ("first", "positive", "middle", "negative", "last"):
        for eps in (0, 1):
            sections = dict(words(name, eps))
            for slope in (False, True):
                check(apply(sections["finite"], start, slope) == {0: 0}, "short strip")
                ends += 1
                if "bulk" not in sections:
                    continue
                head = apply(sections["head"], start, slope)
                fixed = apply(sections["bulk"], head, slope)
                check(apply(sections["bulk"], fixed, slope) == fixed, "bulk fixed point")
                sizes.add(len(fixed))
                for vector in (head, fixed):
                    check(apply(sections["tail"], vector, slope) == {0: 0}, "long strip")
                    ends += 1
                loops += 1
    print(
        f"All {ends} strip minima zero. Verified {loops} exact fixed points, "
        f"state counts {sorted(sizes)}."
    )


if __name__ == "__main__":
    run()
