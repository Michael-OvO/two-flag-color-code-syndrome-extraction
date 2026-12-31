"""Check the explicit logical operators in report/proof/08_alldistances.tex.

Run with Python and NumPy from any directory.  The default --max-d 43 checks
35,616 constructions, including the complementary patterns and both ways of
reaching blocks off the axes.  This is a finite check of the construction.
The lower bound on completion weights is the separate statement of T10.
"""

from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "proof" / "checks"))
from all_distances import faces, listed_order

Point = tuple[int, int]
OFFSETS = ((5, 2), (2, 5), (5, -2), (-2, 5), (2, -5), (-5, 2), (-2, -5), (-5, -2))
SQUARE = ((2, 5), (5, 2), (8, 5), (5, 8))
C = {0, 1, 2, 4, 6}


def vertex(a: int, b: int, k: int) -> Point:
    x, y = OFFSETS[k]
    return x - 10 * a, y - 10 * b


class Witness(NamedTuple):
    points: frozenset[Point]
    alpha: int
    gamma: int
    u: int
    v: int


def seeds() -> list[Witness]:
    """Omit one label from C and supply the fifth qubit off the origin."""
    return [
        Witness(frozenset(vertex(0, 0, i) for i in C - {k}) | {p}, 0, gamma, u, v)
        for k, p, gamma, u, v in (
            (0, (8, 5), -1, 1, 1),
            (1, (5, 8), -1, 1, 1),
            (2, (8, -5), 1, 1, 1),
            (4, (5, -8), 1, 1, 1),
            (6, (5, -12), 1, 0, 2),
        )
    ]


def diagonal(w: Witness, exchange: bool = False) -> Witness:
    points, alpha, gamma, u, v = w
    assert v > 0
    points |= {vertex(u, v, 1), vertex(u, v, 3)}
    if exchange:
        square = {(x - 10, y - 10) for x, y in SQUARE}
        assert points & square == {vertex(0, 0, 6), vertex(1, 1, 1)}
        points ^= square
    return Witness(points, alpha, gamma, u + 1, v)


def first(w: Witness) -> Witness:
    points, alpha, gamma, u, v = w
    moved = frozenset((y - 10, x) for x, y in points)
    moved |= {vertex(-1, alpha, k) for k in (6, 7)}
    return Witness(moved, gamma + 1, alpha + 1, v + 1, u)


def second(w: Witness) -> Witness:
    points, alpha, gamma, u, v = w
    moved = frozenset((y, x - 10) for x, y in points)
    moved |= {vertex(gamma, -1, k) for k in (6, 7)}
    return Witness(moved, gamma + 1, alpha + 1, v, u + 1)


def expected(L: int, a: int, b: int) -> set[frozenset[int]]:
    """The four-subsets in T9 before taking complements."""
    sources = [C] if a + b == L - 1 else [C, C - {6} | {7}]
    flip = (a + b) % 2
    return {frozenset(k ^ flip for k in y) for s in sources for y in combinations(s, 4)}


class Patch:
    def __init__(self, L: int):
        self.L = L
        # Compare the full tiling at each qubit against the original patch
        # definition, which uses the opposite signs for the two indices.
        actual = {
            ("S" if kind == "sq" else "O", -i, -j): support
            for (kind, i, j), support in faces(2 * L + 3).items()
        }
        self.qubits = set().union(*actual.values())
        self.incidence = defaultdict(set)
        for a in range(-1, L + 2):
            for b in range(-1, L + 2):
                for k in range(8):
                    self.incidence[vertex(a, b, k)].add(("O", a, b))
                for x, y in SQUARE:
                    self.incidence[x - 10 * a, y - 10 * b].add(("S", a, b))
        induced = defaultdict(set)
        for p in self.qubits:
            assert len(self.incidence[p]) == 3, (L, p)
            for face in self.incidence[p]:
                if face in actual:
                    induced[face].add(p)
        assert induced == actual, L
        self.checks = set(actual)

    def verify(self, w: Witness, a: int, b: int) -> frozenset[int]:
        """Check weight, physical support, the three odd faces and intersection."""
        points, alpha, gamma, u, v = w
        L = self.L
        assert len(points) == 2 * L + 3 and points <= self.qubits, (L, a, b, w)
        assert 0 <= alpha <= L and alpha % 2 == 0
        assert -1 <= gamma <= L and gamma % 2 == 1
        assert min(u, v) >= 0 and u + v == L + 1
        odd = set()
        for p in points:
            odd ^= self.incidence[p]
        wanted = {("O", alpha, -1), ("O", -1, gamma), ("S", u, v)}
        assert odd == wanted, (L, a, b, w, odd)
        assert odd.isdisjoint(self.checks)
        hit = frozenset(k for k in range(8) if vertex(a, b, k) in points)
        assert len(hit) == 4, (L, a, b, w, hit)
        return hit


def check(max_d: int) -> None:
    for d in range(3, 12, 2):
        listed_order(d)
    print("PASS  Listed supports and octagon order at d = 3, 5, 7, 9, 11")
    previous = {}
    blocks = total = 0
    for L in range(1, (max_d - 3) // 2 + 1):
        patch = Patch(L)
        current = {}
        for a in range(L):
            for b in range(L - a):
                if a:
                    witnesses = [first(w) for w in previous[b, a - 1]]
                elif b:
                    witnesses = [second(w) for w in previous[b - 1, a]]
                elif L == 1:
                    witnesses = seeds()
                else:
                    witnesses = [diagonal(w) for w in previous[0, 0]]
                    if L == 2:
                        witnesses += [
                            diagonal(w, True) for w in previous[0, 0] if w.u == 1
                        ]
                current[a, b] = witnesses
                wanted = expected(L, a, b)
                assert {patch.verify(w, a, b) for w in witnesses} == wanted, (L, a, b)
                block = {vertex(a, b, k) for k in range(8)}
                complements = [w._replace(points=w.points ^ block) for w in witnesses]
                assert {patch.verify(w, a, b) for w in complements} == {
                    frozenset(range(8)) - y for y in wanted
                }
                total += 2 * len(witnesses)
                if a and b:
                    # Test the other predecessor without multiplying later paths.
                    alternate = [second(w) for w in previous[b - 1, a]]
                    hits = {patch.verify(w, a, b) for w in alternate}
                    assert hits == wanted, (L, a, b)
                    total += len(alternate)
                blocks += 1
        previous = current
    print(f"PASS  {total:,} constructions over {blocks:,} blocks, odd d = 5..{max_d}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-d", type=int, default=43)
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run without -O so the checks are active.")
    if args.max_d < 5 or args.max_d % 2 == 0:
        parser.error("--max-d must be an odd integer of at least 5")
    check(args.max_d)
