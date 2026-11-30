"""The 4.8.8 colour codes D_3, D_5, D_7, D_9 and GF(2) linear algebra.

Conventions (the same as in the proof):
  * a set of qubits (a pattern, an error, a check support) is a Python int
    used as a bit mask, bit q = qubit q;
  * the *state key* of a data error x is ``(H x) << 1 | (|x| mod 2)``:
    its syndrome, with its weight parity in bit 0.  By the logical-parity
    lemma, key 1 (zero syndrome, odd weight) means "nontrivial logical";
  * a *local pattern* E of a check is a mask over the listed positions of its
    support: bit i = the i-th listed qubit of the check.
"""
from __future__ import annotations

import numpy as np

LOGICAL_KEY = 1         # zero syndrome, odd weight: the state key of a nontrivial logical

# Check supports: row order and the listed order inside each check are part of the model
# (Assumption as:code).  code_properties.py compares them with twoflag/codes.py.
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
# SUPPORTS[d] = (number of qubits, check supports)
SUPPORTS = {
    3: (7, ((0, 1, 2, 3), (0, 2, 4, 5), (2, 3, 5, 6))),
    5: (17, ((0, 1, 2, 3), (0, 2, 4, 5), (4, 5, 8, 9), (8, 9, 12, 13), (7, 11, 15, 16),
             (6, 7, 10, 11), (10, 11, 14, 15), (2, 3, 5, 6, 9, 10, 13, 14))),
    7: (31, _D7_ROWS),
    9: (49, _D9_ROWS),
}


class Code:
    """The self-dual CSS code D_d: the same supports serve as X and Z checks.

    Attributes: ``n`` qubits, ``r`` checks, ``checks`` (supports as tuples),
    ``masks`` (supports as bit masks), ``w8`` / ``w4`` (row indices of the
    weight-8 checks, the *blocks*, and of the weight-4 checks), ``n_flags``
    (one flag per weight-4 check, two per block)."""

    def __init__(self, d: int):
        n, rows = SUPPORTS[d]
        self.d = d
        self.n = n
        self.checks = tuple(tuple(support) for support in rows)
        self.r = len(rows)
        self.masks = tuple(sum(1 << q for q in support) for support in rows)
        self.w8 = tuple(row for row, support in enumerate(rows) if len(support) == 8)
        self.w4 = tuple(row for row, support in enumerate(rows) if len(support) == 4)
        self.n_flags = len(self.w4) + 2 * len(self.w8)
        self._block_keys: dict[int, np.ndarray] = {}

    def syndrome(self, mask: int) -> int:
        """H x as a bit mask over the checks."""
        out = 0
        for row, check in enumerate(self.masks):
            out |= ((mask & check).bit_count() & 1) << row
        return out

    def key(self, mask: int) -> int:
        """State key ``(H x) << 1 | (|x| mod 2)`` of the data error ``mask``."""
        return (self.syndrome(mask) << 1) | (mask.bit_count() & 1)

    def embed(self, row: int, local: int) -> int:
        """The qubit mask of the local pattern ``local`` of check ``row``."""
        out = 0
        for i, q in enumerate(self.checks[row]):
            if local >> i & 1:
                out |= 1 << q
        return out

    def block_keys(self, row: int) -> np.ndarray:
        """key_b(E): the state key of every local pattern E of check ``row`` (index = E)."""
        if row not in self._block_keys:
            n_patterns = 1 << len(self.checks[row])
            self._block_keys[row] = np.array([self.key(self.embed(row, E)) for E in range(n_patterns)],
                                             dtype=np.int64)
        return self._block_keys[row]


# ------------------------------------------------------------------ GF(2), vectors as bit masks
def gf2_rank(rows) -> int:
    """Rank of the given vectors."""
    basis: dict[int, int] = {}          # leading bit -> basis vector
    for v in rows:
        v = int(v)
        while v:
            lead = v.bit_length() - 1
            if lead not in basis:
                basis[lead] = v
                break
            v ^= basis[lead]
    return len(basis)


def gf2_in_span(rows, v: int) -> bool:
    return gf2_rank(list(rows) + [v]) == gf2_rank(rows)


def gf2_nullspace(rows, n: int) -> list[int]:
    """A basis of {x in F_2^n : <row, x> = 0 for all rows}."""
    pivots: dict[int, int] = {}         # pivot column -> fully reduced row
    for v in rows:
        v = int(v)
        for column, reduced in pivots.items():
            if v >> column & 1:
                v ^= reduced
        if not v:
            continue
        column = (v & -v).bit_length() - 1
        for other in list(pivots):
            if pivots[other] >> column & 1:
                pivots[other] ^= v
        pivots[column] = v
    basis = []
    for free in range(n):
        if free in pivots:
            continue
        x = 1 << free
        for column, reduced in pivots.items():
            if reduced >> free & 1:
                x |= 1 << column
        basis.append(x)
    return basis


def span_array(vectors) -> np.ndarray:
    """All 2^k linear combinations of k vectors, as a uint64 array."""
    out = np.zeros(1, dtype=np.uint64)
    for v in vectors:
        out = np.concatenate([out, out ^ np.uint64(v)])
    return out


def exact_code_distance(code: Code) -> int:
    """Minimum weight of an odd-weight vector of ker H, exhaustively over ker H.

    ker H is enumerated as (span of half the basis) + (span of the other half),
    in chunks that bound the memory of the pairwise table."""
    kernel = gf2_nullspace(code.masks, code.n)
    half = len(kernel) // 2
    A = span_array(kernel[:half])
    B = span_array(kernel[half:])
    pairs_per_chunk = 1 << 21
    chunk = max(1, pairs_per_chunk // len(B))
    best = code.n + 1
    for start in range(0, len(A), chunk):
        weights = np.bitwise_count(A[start:start + chunk, None] ^ B[None, :])
        odd = weights[(weights & 1) == 1]
        if odd.size:
            best = min(best, int(odd.min()))
    return best
