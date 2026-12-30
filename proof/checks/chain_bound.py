"""Theorem T10 (simultaneous bound) of 09_sufficiency.tex: every step of its proof, from the coordinates of the patch.

  1. Lemma (spins): the faces are independent, the stated faces and squares cover the patch, exactly d qubits lie
     outside the squares, and the two octagons of a qubit have rows and local indices of opposite parity.
  2. Lemma (octagon costs): all masks, both row parities, all four tables (exhaustive).
  3. The regrouped sum, the boundary term, and the chains (disjoint; each pays for its side face) on random
     logical operators and random patterns on all octagons at once, d = 5..61.
  4. The chain bound for all chain lengths: exact minimum over all masks, spins and squares by a min-plus transfer
     that is iterated until its state vectors repeat.

The bound itself is checked exactly for d = 5, 7, 9 in critical_patterns.py and for odd d <= 33 under
experiments/beyond_d9; both evaluations use the reduction theorem and none of the steps above."""
from itertools import combinations

from common import Report, gf2_rank, rng

OFFSET = ((5, 2), (2, 5), (5, -2), (-2, 5), (2, -5), (-5, 2), (-2, -5), (-5, -2))
SQUARE = ((2, 5), (5, 2), (8, 5), (5, 8))
INF = 10**9


def tables() -> list[list[int]]:
    """T_0..T_3 of Theorem T9."""
    tau, rho = {6: 7, 7: 6}, {k: k ^ 1 for k in range(8)}
    base = [set(c) for c in combinations((0, 1, 2, 4, 6), 4)]
    wide = base + [{tau.get(k, k) for k in y} for y in base]
    out = []
    for sets in (base, wide, [{rho[k] for k in y} for y in base], [{rho[k] for k in y} for y in wide]):
        masks = [sum(1 << k for k in y) for y in sets]
        masks += [255 ^ m for m in masks]
        out.append([max(2 * (y & e).bit_count() - e.bit_count() for y in masks) for e in range(256)])
    return out


T = tables()


def table(row: int, last: bool) -> list[int]:
    return T[2 * (row % 2) + (0 if last else 1)]


class Patch:
    """Faces of D_d in the coordinates (a, b) = (-i, -j); octagon (a, b) has row a + b."""

    def __init__(self, d: int):
        self.d, self.L = d, (d - 3) // 2
        L = self.L
        self.blocks = [(a, b) for a in range(L) for b in range(L - a)]
        self.sides = [(a, -1) for a in range(1, L + 1, 2)] + [(-1, b) for b in range(0, L + 1, 2)]
        index = {f: range(8) for f in self.blocks}
        index.update({(a, L - a): (0, 1, 2, 3) for a in range(L + 1)})
        index.update({f: (2, 4, 6, 7) if f[1] == -1 else (3, 5, 6, 7) for f in self.sides})
        self.octagons = {f: [self.point(f, k) for k in ks] for f, ks in index.items()}
        self.squares = {(a, b): [(x - 10 * a, y - 10 * b) for x, y in SQUARE] for a in range(L + 1) for b in range(L + 1 - a)}
        self.qubits = sorted({q for f in (*self.octagons.values(), *self.squares.values()) for q in f})
        self.square_of = {q: s for s, points in self.squares.items() for q in points}
        # both octagons of the infinite tiling at a qubit, found by search
        self.incident = {q: [((((x - q[0]) // 10), ((y - q[1]) // 10)), k) for k, (x, y) in enumerate(OFFSET)
                             if (x - q[0]) % 10 == 0 == (y - q[1]) % 10] for q in self.qubits}

    @staticmethod
    def point(f, k):
        return OFFSET[k][0] - 10 * f[0], OFFSET[k][1] - 10 * f[1]

    def structure(self) -> bool:
        n, faces = len(self.qubits), [*self.octagons.values(), *self.squares.values()]
        number = {q: i for i, q in enumerate(self.qubits)}
        rows = [sum(1 << number[q] for q in f) for f in faces]
        opposite = all((f[0] + f[1] + g[0] + g[1]) % 2 == 1 and (k + j) % 2 == 1 and
                       (k in (0, 1, 6, 7)) != (j in (0, 1, 6, 7)) for (f, k), (g, j) in self.incident.values())
        return (n == (self.d**2 + 2 * self.d - 1) // 2 and len(faces) == (n - 1) // 2
                and gf2_rank(rows) == len(faces) and all(len(v) == 2 for v in self.incident.values()) and opposite
                and sum(map(len, self.squares.values())) == len(self.square_of) == n - self.d)

    def chain(self, side):
        """The faces after ``side`` and the qubits of its chain."""
        faces = [side]
        while sum(faces[-1]) < self.L:
            a, b = faces[-1]
            faces.append((a, b + 1) if (a + b) % 2 == 0 else (a + 1, b))
        qubits = [self.point(side, 2 if side[1] == -1 else 3)]
        for f in faces[:-1]:
            qubits += [self.point(f, k) for k in ((4, 6) if sum(f) % 2 == 0 else (5, 7))]
        return faces[1:-1], qubits

    def terms(self, spin, square, pattern):
        """(left side of the bound, octagon costs R, qubit costs P) for one logical operator and one choice of patterns."""
        error = {q: 1 for q in self.qubits}
        for f, points in self.octagons.items():
            for q in points:
                error[q] ^= spin[f]
        for s, points in self.squares.items():
            for q in points:
                error[q] ^= square[s]
        assert sum(error.values()) % 2 == 1
        for f in self.blocks:
            for k in range(8):
                error[self.point(f, k)] ^= pattern[f] >> k & 1
        cost = {f: table(sum(f), sum(f) == self.L - 1)[pattern[f]] for f in self.blocks}
        left = sum(error.values()) + sum(cost.values())
        R, P = dict(cost), {}
        for q in self.qubits:
            delta = 1 ^ square[self.square_of[q]] if q in self.square_of else 1
            z = [0, 0]
            for f, k in self.incident[q]:
                beta = sum(f) % 2 ^ (1 ^ delta if k in (0, 1, 6, 7) else 0)
                z[k % 2] = spin.get(f, 0) ^ pattern.get(f, 0) >> k & 1 ^ beta
                R[f] = R.get(f, 0) + (z[k % 2] if k % 2 == 0 else -z[k % 2])
            assert z[0] ^ z[1] == error[q]
            P[q] = 2 * z[1] * (1 - z[0])
        return left, R, P


def random_instances(d: int, count: int, random) -> bool:
    patch, ok = Patch(d), True
    chains = {side: patch.chain(side) for side in patch.sides}
    blocks, qubits = [f for c in chains.values() for f in c[0]], [q for c in chains.values() for q in c[1]]
    ok &= len(set(blocks)) == len(blocks) and set(blocks) <= set(patch.blocks)
    ok &= len(set(qubits)) == len(qubits) and set(qubits) <= set(patch.qubits)
    for _ in range(count):
        density = random.choice([0.0, 0.2, 1.0])
        spin = {f: int(random.integers(2)) for f in patch.octagons}
        square = {s: int(random.integers(2)) for s in patch.squares}
        pattern = {f: int(random.integers(256)) if random.random() < density else 0 for f in patch.blocks}
        left, R, P = patch.terms(spin, square, pattern)
        ok &= left == sum(R.values()) + sum(P.values()) and left >= d
        ok &= all(R[f] >= 0 and R[f] % 2 == 0 for f in patch.blocks)
        ok &= sum(v for f, v in R.items() if f not in pattern) == 1 + 2 * sum(spin[f] for f in patch.sides)
        ok &= all(sum(R[f] for f in c[0]) + sum(P[q] for q in c[1]) >= 2 * (1 - spin[side]) for side, c in chains.items())
    return bool(ok)


def bits(value: int, parity: int, m: int, n: int) -> list[int]:
    """z_0..z_7 of an octagon in a row of this parity; m, n are the values delta of its squares at 0, 1 and at 6, 7."""
    return [value >> k & 1 ^ parity ^ (1 ^ m if k in (0, 1) else 1 ^ n if k in (6, 7) else 0) for k in range(8)]


def octagon_costs() -> bool:
    ok = True
    for parity in (0, 1):
        for last in (False, True):
            toll = table(parity, last)
            for m in (0, 1):
                for n in (1,) if last else (0, 1):
                    for value in range(256):
                        z = bits(value, parity, m, n)
                        R = toll[value] + sum(z[0::2]) - sum(z[1::2])
                        ok &= R >= 0 and R % 2 == 0 and toll[value] == toll[255 ^ value]
                        if m == 0 == R and parity == 0 and z[0] == 1:
                            ok &= z[2] == z[4] == 0 and (n == 0 or z[6] == 0)
                        if m == 0 == R and parity == 1 and z[1] == 0:
                            ok &= z[3] == z[5] == 1 and (n == 0 or z[7] == 1)
    return bool(ok)


def link(parity: int, z: list[int], p: int, q: int) -> int:
    """Qubit costs between an octagon with outgoing bits p, q and the next one, whose row has this parity."""
    odd_even = ((z[1], p), (z[3], q)) if parity == 1 else ((p, z[0]), (q, z[2]))
    return sum(2 * o * (1 - e) for o, e in odd_even)


def outgoing(parity: int, z: list[int]) -> tuple[int, int]:
    return (z[4], z[6]) if parity == 0 else (z[5], z[7])


def advance(states: dict, parity: int, last: bool) -> dict:
    """One full octagon.  State: outgoing bits, delta of the square before the next face and of the one after it."""
    out = {}
    for (p, q, m, later), cost in states.items():
        for n in (1,) if last else (0, 1):
            for value in range(256):
                z = bits(value, parity, m, n)
                total = cost + table(parity, last)[value] + sum(z[0::2]) - sum(z[1::2]) + link(parity, z, p, q)
                key = (*outgoing(parity, z), later, n)
                out[key] = min(out.get(key, INF), total)
    return out


def close(states: dict, parity: int) -> int:
    """The face on the diagonal side: mask zero, and the qubits 6, 7 of the preceding octagon lie outside the squares."""
    return min((cost + link(parity, bits(255 * x, parity, m, 1), p, q)
                for (p, q, m, later), cost in states.items() if later == 1 for x in (0, 1)), default=INF)


def chain_minimum(kind: str, spin: int) -> tuple[int, int]:
    """(minimum cost over all chains from a side face with this spin, number of lengths until the states repeat)."""
    parity, states = (0 if kind == "top" else 1), {}
    for m in (0, 1):
        for n in (0, 1):
            z, before = bits(255 * spin, parity, 0, n), bits(0, 1 - parity, 0, m)
            odd, even = (before[7], z[2]) if kind == "top" else (z[3], before[6])
            key = (*outgoing(parity, z), m, n)
            states[key] = min(states.get(key, INF), 2 * odd * (1 - even))
    lowest, seen = close(states, 1 - parity), set()                       # no full octagon on the chain
    while (parity, tuple(sorted(states.items()))) not in seen:
        seen.add((parity, tuple(sorted(states.items()))))
        lowest = min(lowest, close(advance(states, 1 - parity, True), parity))
        parity = 1 - parity
        states = advance(states, parity, False)
    return lowest, len(seen)


def main() -> int:
    report, random = Report("chain_bound"), rng(20261230)
    distances = range(5, 32, 2)
    report.check("patch, squares, rank, incidences (d = 5..31)", all(Patch(d).structure() for d in distances))
    report.check("octagon costs: every mask, square value, parity and table", octagon_costs())
    count = {d: 150 if d < 20 else 20 for d in (*distances, 41, 61)}
    report.check("regrouping, boundary term and chains on random instances (d = 5..61)",
                 all(random_instances(d, k, random) for d, k in count.items()), f"{sum(count.values())} instances")
    for kind in ("top", "right"):
        for spin in (0, 1):
            lowest, steps = chain_minimum(kind, spin)
            report.check(f"chains from a {kind} side face with x = {spin}: exact minimum over all lengths",
                         lowest == 2 * (1 - spin), f"minimum {lowest}; the states repeat after {steps} octagons")
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
