"""4.8.8 color codes used by the two-flag verifier.

The supports (qubit indices, row order and the order of qubits inside each
weight-8 check) are exactly those of the legacy C++ code
(``baseline/src/lib/flags.h``; also the removed ``fingerprint_config_check.cpp``,
kept in git tag ``archive/pre-cleanup``).  For a weight-8
check, *local index* ``i`` means ``support[i]`` in the listed order; a CNOT
order ``pi`` over local indices therefore refers to this order.

Distance 3 is the Steane code written as the d=3 triangle of the 4.8.8
family: it is the d=5 patch truncated to qubits 0..6, i.e. rows 0 and 1 of
D5 plus the first half ``{2,3,5,6}`` of the D5 weight-8 check.  It has only
weight-4 checks, so the two-flag schedule is irrelevant for it.

All codes are self-dual CSS codes (the same supports serve as X and Z
checks), every check has even weight and ``n`` is odd, so the all-ones
vector is a logical operator and, for ``k = 1``, the parity of a zero-
syndrome error identifies its logical class.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property

import numpy as np

_D7_ROWS = (
    (0, 1, 2, 3), (0, 2, 4, 5), (2, 3, 5, 6, 9, 10, 14, 15), (4, 5, 8, 9),
    (8, 9, 13, 14, 19, 20, 26, 27), (6, 7, 10, 11), (10, 11, 15, 16, 21, 22, 28, 29),
    (7, 11, 16, 17), (14, 15, 20, 21), (12, 13, 18, 19), (12, 18, 24, 25),
    (16, 17, 22, 23), (18, 19, 25, 26), (20, 21, 27, 28), (22, 23, 29, 30),
)

_D9_ROWS = _D7_ROWS[:12] + (
    (18, 19, 25, 26, 33, 34, 41, 42), (20, 21, 27, 28, 35, 36, 43, 44),
    (22, 23, 29, 30, 37, 38, 45, 46), (24, 25, 32, 33), (28, 29, 36, 37),
    (26, 27, 34, 35), (30, 31, 38, 39), (32, 33, 40, 41), (36, 37, 44, 45),
    (34, 35, 42, 43), (38, 39, 46, 47), (31, 39, 47, 48),
)

SUPPORTS: dict[int, tuple[int, tuple[tuple[int, ...], ...]]] = {
    3: (7, ((0, 1, 2, 3), (0, 2, 4, 5), (2, 3, 5, 6))),
    5: (17, ((0, 1, 2, 3), (0, 2, 4, 5), (4, 5, 8, 9), (8, 9, 12, 13), (7, 11, 15, 16),
             (6, 7, 10, 11), (10, 11, 14, 15), (2, 3, 5, 6, 9, 10, 13, 14))),
    7: (31, _D7_ROWS),
    9: (49, _D9_ROWS),
}

DISTANCES = tuple(sorted(SUPPORTS))


def popcount(x: int) -> int:
    return int(x).bit_count()


@dataclass(frozen=True)
class ColorCode:
    """A self-dual CSS color code given by its check supports."""

    distance: int
    n: int
    checks: tuple[tuple[int, ...], ...]

    @property
    def r(self) -> int:
        """Number of checks (= syndrome bits per sector)."""
        return len(self.checks)

    @cached_property
    def check_masks(self) -> tuple[int, ...]:
        return tuple(sum(1 << q for q in s) for s in self.checks)

    @cached_property
    def weight8(self) -> tuple[int, ...]:
        """Row indices of the weight-8 checks (two-flag blocks), in row order."""
        return tuple(i for i, s in enumerate(self.checks) if len(s) == 8)

    @cached_property
    def weight4(self) -> tuple[int, ...]:
        """Row indices of the weight-4 checks (fixed single-flag gadgets)."""
        return tuple(i for i, s in enumerate(self.checks) if len(s) == 4)

    @property
    def n_flags(self) -> int:
        """One flag per weight-4 check plus two per weight-8 check."""
        return len(self.weight4) + 2 * len(self.weight8)

    def syndrome(self, data_mask: int) -> int:
        """Syndrome bits (bit i = check i) of an X error given as a qubit bitmask."""
        s = 0
        for i, m in enumerate(self.check_masks):
            s |= ((data_mask & m).bit_count() & 1) << i
        return s

    def embed(self, check: int, local_mask: int) -> int:
        """Map a pattern over the local indices of ``check`` to a qubit bitmask."""
        sup = self.checks[check]
        out = 0
        for i, q in enumerate(sup):
            if local_mask >> i & 1:
                out |= 1 << q
        return out

    def parity_check_matrix(self) -> np.ndarray:
        H = np.zeros((self.r, self.n), dtype=np.uint8)
        for i, s in enumerate(self.checks):
            H[i, list(s)] = 1
        return H


def get_code(distance: int) -> ColorCode:
    if distance not in SUPPORTS:
        raise ValueError(f"unsupported distance {distance}; choose from {DISTANCES}")
    n, rows = SUPPORTS[distance]
    return ColorCode(distance=distance, n=n, checks=rows)


# ---------------------------------------------------------------- GF(2) tools
def gf2_rank(rows: list[int]) -> int:
    """Rank of a list of bitmask row vectors over GF(2)."""
    basis: dict[int, int] = {}
    for v in rows:
        while v:
            h = v.bit_length() - 1
            if h in basis:
                v ^= basis[h]
            else:
                basis[h] = v
                break
    return len(basis)


def gf2_nullspace(rows: list[int], n: int) -> list[int]:
    """Basis (as bitmasks) of {x in F_2^n : <row, x> = 0 for every row}."""
    pivots: dict[int, int] = {}  # pivot column -> fully reduced row
    for v in rows:
        for c, rv in pivots.items():
            if v >> c & 1:
                v ^= rv
        if not v:
            continue
        c = (v & -v).bit_length() - 1
        for c2 in list(pivots):
            if pivots[c2] >> c & 1:
                pivots[c2] ^= v
        pivots[c] = v
    free = [c for c in range(n) if c not in pivots]
    basis = []
    for f in free:
        x = 1 << f
        for c, rv in pivots.items():
            if rv >> f & 1:
                x |= 1 << c
        basis.append(x)
    return basis


def _span(vectors: list[int]) -> np.ndarray:
    out = np.zeros(1, dtype=np.uint64)
    for v in vectors:
        out = np.concatenate([out, out ^ np.uint64(v)])
    return out


def exact_distance(code: ColorCode) -> int:
    """Exact minimum weight of a nontrivial logical X operator.

    Logicals are kernel vectors of H outside the row space.  Because every
    check has even weight the row space is even-weight, and for k = 1 the
    other coset contains the all-ones vector (odd weight), so the logicals are
    exactly the odd-weight kernel vectors.  The kernel (dimension n - rank) is
    enumerated completely by meet-in-the-middle: all spans of the two halves
    of a kernel basis are combined with vectorised XOR + popcount.
    """
    ker = gf2_nullspace(list(code.check_masks), code.n)
    half = len(ker) // 2
    A = _span(ker[:half])
    B = _span(ker[half:])
    best = code.n + 1
    chunk = max(1, (1 << 21) // len(B))
    for i in range(0, len(A), chunk):
        x = A[i:i + chunk, None] ^ B[None, :]
        w = np.bitwise_count(x)
        odd = w[(w & 1) == 1]
        if odd.size:
            best = min(best, int(odd.min()))
    return best


@dataclass(frozen=True)
class CodeReport:
    distance: int
    n: int
    r: int
    rank: int
    k: int
    commute: bool
    even_weights: bool
    n_odd: bool
    exact_distance: int
    weight8_rows: tuple[int, ...]
    n_weight4: int

    @property
    def ok(self) -> bool:
        return (self.commute and self.even_weights and self.n_odd and self.k == 1
                and self.exact_distance == self.distance)


def validate_code(code: ColorCode) -> CodeReport:
    """Commutation (even overlaps), rank, k = n - 2 rank and exact distance."""
    m = code.check_masks
    commute = all((a & b).bit_count() % 2 == 0 for a in m for b in m)
    rank = gf2_rank(list(m))
    return CodeReport(
        distance=code.distance, n=code.n, r=code.r, rank=rank, k=code.n - 2 * rank,
        commute=commute, even_weights=all(len(s) % 2 == 0 for s in code.checks),
        n_odd=code.n % 2 == 1, exact_distance=exact_distance(code),
        weight8_rows=code.weight8, n_weight4=len(code.weight4),
    )
