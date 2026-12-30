"""Independent local audit for strip_three_shapes.md. Python >= 3.10, no dependencies.

Construct the cheapest aggregate pulses by Dijkstra search with no limit
on their number. Test each inequality directly, including both endpoints.
There is no distance parameter, precomputed potential vector or global DP.
"""
from itertools import combinations, product

from audit_local_strip import BITS, bits, closure, mask, norm, require


def potential(m, left, t, s, e):
    a, *tail = left
    k = sum(tail)
    p = 2 * s + e
    B = int(m == 0 and a == 1 and k > 0)
    U = int(k == 3 and 0 < p < 4)
    N = int(p > 0 and (sum(left) == 0 or (t and B and k == 1)))
    return 2 * B + U - N, B, U, N


def middle(right, s_plus, e_plus, h):
    if not (s_plus or e_plus):
        return 0
    return int(sum(right[1:]) == 0) - (1 + h) * int(sum(right) == 4)


def check_f():
    table = closure(False)
    count = exact = 0
    for z, m in product(range(256), BITS):
        Z = bits(z)
        left, right = Z[::2], Z[1::2]
        v = z ^ (0 if m else 3)
        c = (v & mask(0, 1, 2, 4, 6)).bit_count()
        b = (v & mask(3, 5, 7)).bit_count()
        k = sum(left[1:])
        delta = Z[1] if m else int(Z[0] == 0 or k > 0)
        for st, w in table[norm(v)].items():
            f, sl, el, sr, er = bits(st)[:5]
            R = w + sum(left) - sum(right)
            for t, s, e, h in product(BITS, range(3), BITS, BITS):
                P, B, U, _N = potential(m, left, t, s, e)
                E = R - 2 * B
                require(E == w + c - b - 2 * delta, "F signed formula", z, m, st)
                if E < 0:
                    require((c, b, w, delta) == (1, 3, 2, 1) and f and sr + er and sl + el,
                            "negative F", z, m, st)
                if E == 0:
                    require(sum(right[1:]) or not sr + er, "zero F, empty right", z, m, st)
                    if k == 3 and sl + el:
                        require(sum(right) == 4 and sr + er, "zero F, bonus", z, m, st)
                # The proof uses F's own detector only for E<0 at three shapes. Left
                # detectors enter only for E<0 or E=0 with the bonus.
                M = int(t + h + f == 1) if E < 0 and norm(v) in (0x17, 0x47, 0x53) else 0
                if E < 0 or (E == 0 and U and not (sl or el)):
                    M += int(s + sl == 1) + int(e + el == 1)
                Q = middle(right, sr, er, h)
                require(R + M - P >= Q, "F inequality", z, m, st, t, s, e, h)
                count += 1
                exact += int(R + M - P == Q)
    print("F inequality", count, "tight", exact)


def check_i():
    table = closure(True, extra_rows=((2, 4),))
    count = exact = 0
    for z, x, y, mi, m in product(range(256), BITS, BITS, BITS, BITS):
        Z = bits(z)
        n = 1 ^ x ^ y
        right = (Z[4], Z[6], x, y)
        left = (Z[5], Z[7], x, y)
        v = z ^ (mi * 3 + 60 + n * 192)
        claim = int(mi == 0 and Z[1] == 0 and (m == 0 or Z[3] == 0))
        for st, w in table[norm(v)].items():
            h, t, j, first_square = bits(st)[:4]
            R = w + sum(Z[::2]) - sum(Z[1::2])
            for sr, er in product(BITS, BITS):
                P, B, _U, N = potential(m, left, t, sr + j, er)
                Q = middle(right, sr, er, h)
                E = R - 2 * claim + 2 * B
                require(E >= 0, "nonnegative I", z, x, y, mi, m, st)
                if N:
                    q = bits(norm(v))
                    c = q[0] + q[1] + q[3] + q[5]
                    J = c - q[2] - q[4] - q[6]
                    require(q[5] == q[7] == 0 and E >= w + (1 if B else -1) * J,
                            "I subtraction", z, x, y, mi, m, st)
                    require(E or (sum(right[1:]) == 0 and j == 0), "I subtraction exception", z, st)
                if sum(right) == 4:
                    q = bits(v)
                    c = q[0] + q[1] + q[3] + q[5]
                    J = q[2] - q[7] - c + 2 * (c > 0)
                    require(E >= w - J >= h + j, "I all ones", z, mi, m, st)
                    if Z[2] == 1 and first_square and not h:
                        require(E >= 2, "I extra unit for first square", z, mi, m, st)
                require(R - 2 * claim + P >= -Q, "I inequality", z, x, y, mi, m, st, sr, er)
                count += 1
                exact += int(R - 2 * claim + P == -Q)
    print("I inequality", count, "tight", exact)


def check_first_block():
    """Check omitted 4 and 6 without a self charge at F_0.

    This enumerates the only branch that could need the removed charge.
    True price two forces two unit weak triples. The initial variables are
    then x=m=n=0, u+v=1, t=0 and r=1111. If an exterior zero bit arose
    from a positive even multiplicity, its surplus pays the missing unit.
    """
    count = 0
    for omit in (4, 6):
        compatible = {0, 1, 2, 4, 6} - {omit}
        for chosen, other in product(combinations(sorted(compatible), 2), (3, 5, 7)):
            pair = set(chosen)
            pulses = (pair | {other}, (compatible - pair) | {other})
            left = (1, 0, int(omit == 4), int(omit == 6))
            right = (1, 1, 1, 1)
            # The weak triple XOR is complementary to the aggregate v
            # with negative E. m=0 toggles bits 0,1 in the z formula.
            z = 255 ^ mask(*compatible) ^ 3
            require(bits(z)[::2] == left and bits(z)[1::2] == right, "first block bits", z)
            R = 2 + sum(left) - sum(right)
            P = potential(0, left, 0, 0, 0)[0]

            def active(i, j, pulses=pulses):
                return int(any(len({i, j} & p) == 1 for p in pulses))

            # The left H is always exempt. The left S is exempt iff u=1.
            square = int(not left[2] and active(2, 4))
            B = active(0, 2)
            sigma = active(3, 5) or active(5, 7)
            require(sigma and R == 0 and P == 2, "two weak pulses", z)
            for h, Z2, active_i in product(BITS, repeat=3):
                Q = middle(right, sigma, 0, h)
                if not Z2:
                    # The uncharged penalty on I.2 paired to B_(L-2).7.
                    extra = 2
                elif active_i:
                    # The strengthened inequality is tested by check_i.
                    extra = int(not h)
                else:
                    # No other block can activate this square.
                    extra = active(0, 1)
                require(R + square + B + extra - P >= Q,
                        "first block without self", omit, pulses, h, Z2, active_i)
                count += 1
    print("extra first-block checks", count)


def check_ends():
    for x, m, u, v, s, e in product(BITS, repeat=6):
        n = 1 ^ u ^ v
        left = (1 - x, x ^ n, u, v)
        P = potential(m, left, 0, s, e)[0]
        # An incoming count without a net ordinary point at the
        # corresponding sites needs an even positive multiplicity.
        repeated = (s and not (u or x ^ n)) or (e and not (u or v))
        require(P + 2 * int(repeated) >= 2 * (x == m == 0), "left endpoint")
    for x, u, v, sr, er, d2, d4, d6 in product(BITS, repeat=8):
        n = 1 ^ u ^ v
        right = (1, n, u, v)
        Q = middle(right, sr, er, 0)
        signs = 2 * (1 - x) * (n + u + v - 1)
        # Each d_i allows an extra cancelling pair at the corresponding site.
        q2, q4, q6 = (x ^ n) + 2 * d2, (x ^ u) + 2 * d4, (x ^ v) + 2 * d6
        cost = 2 * (d2 + d4 + d6)
        cost += int(sr and not q2 + q4) + int(er and not q4 + q6)
        require(Q + signs + cost >= 0, "right endpoint")
    print("endpoint checks", 64 + 256)


if __name__ == "__main__":
    check_f()
    check_i()
    check_ends()
    check_first_block()
