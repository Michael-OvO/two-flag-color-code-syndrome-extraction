"""Independent local audit for fixed_order.tex. Python >= 3.10, no dependencies.

Construct the cheapest aggregate pulses by Dijkstra search with no limit
on their number. Test each inequality directly, including both endpoints.
There is no distance parameter, precomputed potential vector or global DP.
"""
from heapq import heappop, heappush
from itertools import combinations, product

BITS = (0, 1)


def require(ok, where, *args):
    if not ok:
        raise AssertionError((where, *args))


def mask(*indices):
    return sum(1 << i for i in indices)


def norm(v):
    return min(v, v ^ 255)


def bits(z):
    return tuple(z >> i & 1 for i in range(8))


def costs(interior):
    shapes = []
    bases = ((0, 1, 3, 5, 6), (0, 1, 3, 5, 7)) if interior else ((0, 1, 2, 4, 6),)
    for base in bases:
        for group in combinations(base, 4):
            shapes.extend((mask(*group), 255 ^ mask(*group)))
    toll = [max(2 * (v & y).bit_count() - v.bit_count() for y in shapes)
            for v in range(128)]
    price = toll.copy()
    if interior:
        units = {norm(mask(i)) for i in range(8)}
        units |= {norm(mask(i, 6, 7)) for i in (0, 1, 3, 5)}
        for v in range(1, 128):
            if v not in units:
                price[v] = max(2, toll[v])
    return toll, price


def closure(interior, *, extra_rows=()):
    """One pulse accumulates via OR. A datum can reset each affected status."""
    toll, price = costs(interior)
    rows = ((4, 6), (5, 7), (6, 7)) if interior else (
        tuple(range(8)), (2, 4), (4, 6), (3, 5), (5, 7))
    tests = [mask(*indices) for indices in rows + extra_rows]

    def activate(v):
        return sum(((v & group).bit_count() % 2) << i for i, group in enumerate(tests))

    moves = [(v, -1, activate(v), price[v]) for v in range(1, 128)]
    if not interior:
        for i in range(8):
            v = norm(1 << i)
            touched = activate(v)
            for status in range(1 << len(tests)):
                if status & ~touched == 0:
                    moves.append((v, ~touched, status, 1))

    dist = [{} for _ in range(128)]
    dist[0][0] = 0
    queue = [(0, 0, 0)]
    while queue:
        d, v, status = heappop(queue)
        if dist[v][status] != d:
            continue
        for w, keep, add, cost in moves:
            u = v ^ w
            new = (status & keep) | add
            if new not in dist[u] or d + cost < dist[u][new]:
                dist[u][new] = d + cost
                heappush(queue, (d + cost, u, new))
    for v, states in enumerate(dist):
        require(bool(states), "unreachable mask", v)
        if interior:
            require(min(states.values()) >= toll[v], "interior toll", v)
        else:
            require(all((w - v.bit_count()) % 2 == 0 for w in states.values()),
                    "last-row parity", v)
    print("I" if interior else "F", "reachable local states", sum(map(len, dist)))
    return dist


def potential(m, left, t, s, e):
    a, *tail = left
    k = sum(tail)
    p = 2 * s + e
    B = int(m == 0 and a == 1 and k > 0)
    U = int(k == 3 and 0 < p < 4)
    N = int(t == 1 and p > 0 and (sum(left) == 0 or (B == 1 and k == 1)))
    return 2 * B + U - N, B, U, N


def middle(right, s_plus, e_plus, h):
    if not (s_plus or e_plus):
        return 0
    return int(sum(right) == 0) - (1 + h) * int(sum(right) == 4)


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
                    require(sum(right) or not sr + er, "zero F, empty right", z, m, st)
                    if k == 3 and sl + el:
                        require(sum(right) == 4 and sr + er, "zero F, bonus", z, m, st)
                # The proof uses F's own detector only for E<0. Left
                # detectors enter only for E<0 or E=0 with the bonus.
                M = int(t + h + f == 1) if E < 0 else 0
                if E < 0 or (E == 0 and U and not (sl or el)):
                    M += int(s + sl == 1) + int(e + el == 1)
                Q = middle(right, sr, er, h)
                require(R + M - P >= Q, "F inequality", z, m, st, t, s, e, h)
                count += 1
                exact += int(R + M - P == Q)
    print("F inequality", count, "tight", exact)


def check_i():
    table = closure(True)
    count = exact = 0
    for z, x, y, mi, m in product(range(256), BITS, BITS, BITS, BITS):
        Z = bits(z)
        n = 1 ^ x ^ y
        right = (Z[4], Z[6], x, y)
        left = (Z[5], Z[7], x, y)
        v = z ^ (mi * 3 + 60 + n * 192)
        claim = int(mi == 0 and Z[1] == 0 and (m == 0 or Z[3] == 0))
        for st, w in table[norm(v)].items():
            h, t, j = bits(st)[:3]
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
                    require(E or (sum(right) == 0 and j == 0), "I subtraction exception", z, st)
                if sum(right) == 4:
                    q = bits(v)
                    c = q[0] + q[1] + q[3] + q[5]
                    J = q[2] - q[7] - c + 2 * (c > 0)
                    require(E >= w - J >= h + j, "I all ones", z, mi, m, st)
                require(R - 2 * claim + P >= -Q, "I inequality", z, x, y, mi, m, st, sr, er)
                count += 1
                exact += int(R - 2 * claim + P == -Q)
    print("I inequality", count, "tight", exact)


def check_ends():
    for x, m, u, v, s, e in product(BITS, repeat=6):
        n = 1 ^ u ^ v
        left = (1 - x, x ^ n, u, v)
        P = potential(m, left, 0, s, e)[0]
        require(P >= 2 * (x == m == 0), "left endpoint")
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
