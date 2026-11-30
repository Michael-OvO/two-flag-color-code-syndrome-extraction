"""The 4.8.8 color codes of distance 3, 5, 7, 9 and 11.

A code is given by its check supports.  All codes are self-dual CSS codes:
the same supports serve as X and Z checks.  Every check has even weight and
``n`` is odd, so the all-ones vector is a logical operator, and for ``k = 1``
the parity of a zero-syndrome error identifies its logical class.

*Local index* ``i`` of a check means ``support[i]`` in the order listed
here; a data order ``pi`` of a schedule refers to this order.  The supports,
the row order and the order inside each weight-8 check are those of the
earlier C++ search (``src/lib/flags.h`` and
``src/experiments/fingerprint_config_check.cpp`` at git tag
``archive/pre-cleanup``).  The ``baseline/`` release in this tree does not
contain them.

Distance 3 is the Steane code written as the d = 3 triangle of the family:
the D5 patch truncated to qubits 0..6, i.e. rows 0 and 1 of D5 plus the first
half ``{2, 3, 5, 6}`` of the D5 weight-8 check.  It has no weight-8 check,
so no two-flag schedule applies to it.

Distance 11 (``[[71, 1, 11]]``, 35 checks, 10 of weight 8) continues the
family.  Its table is the output of ``twoflag.family.rows(11)``, written out
here as a literal (as the others are); ``tests/twoflag/test_family.py`` checks
that the generator reproduces D3-D9 above exactly and D11, and that every
weight-8 row lists its octagon's vertices in the same geometric order.  The
``twoflag`` sweep itself (``twoflag/cpp/twoflag.cpp`` and the Python tables)
supports only ``SWEEP_DISTANCES``: its dense tables over 2^(r+1) syndrome
values do not fit at d = 11 (2^36 entries).  D11 is used by the checker
(``certify/certcheck.cpp`` has its own literal copy) and by the tests.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property

import numpy as np

_D3_ROWS = ((0, 1, 2, 3), (0, 2, 4, 5), (2, 3, 5, 6))

_D5_ROWS = (
    (0, 1, 2, 3), (0, 2, 4, 5), (4, 5, 8, 9), (8, 9, 12, 13), (7, 11, 15, 16),
    (6, 7, 10, 11), (10, 11, 14, 15), (2, 3, 5, 6, 9, 10, 13, 14),
)

_D7_ROWS = (
    (0, 1, 2, 3), (0, 2, 4, 5), (2, 3, 5, 6, 9, 10, 14, 15), (4, 5, 8, 9),
    (8, 9, 13, 14, 19, 20, 26, 27), (6, 7, 10, 11), (10, 11, 15, 16, 21, 22, 28, 29),
    (7, 11, 16, 17), (14, 15, 20, 21), (12, 13, 18, 19), (12, 18, 24, 25),
    (16, 17, 22, 23), (18, 19, 25, 26), (20, 21, 27, 28), (22, 23, 29, 30),
)

# The D9 patch extends the D7 patch: its first 12 rows are those of D7.
_D9_ROWS = _D7_ROWS[:12] + (
    (18, 19, 25, 26, 33, 34, 41, 42), (20, 21, 27, 28, 35, 36, 43, 44),
    (22, 23, 29, 30, 37, 38, 45, 46), (24, 25, 32, 33), (28, 29, 36, 37),
    (26, 27, 34, 35), (30, 31, 38, 39), (32, 33, 40, 41), (36, 37, 44, 45),
    (34, 35, 42, 43), (38, 39, 46, 47), (31, 39, 47, 48),
)

# The D11 patch extends the D9 patch in the same way: its first 24 rows are the
# faces of D9 in D9's order (rows 0-11 equal those of D7 and D9; the four
# hypotenuse half octagons of D9 are full octagons here, rows 19-22, so the
# qubits of the last layers are renumbered), then the 11 new faces.
_D11_ROWS = _D7_ROWS[:12] + (
    (18, 19, 25, 26, 33, 34, 42, 43), (20, 21, 27, 28, 35, 36, 44, 45),
    (22, 23, 29, 30, 37, 38, 46, 47), (24, 25, 32, 33), (28, 29, 36, 37),
    (26, 27, 34, 35), (30, 31, 38, 39), (32, 33, 41, 42, 51, 52, 62, 63),
    (36, 37, 45, 46, 55, 56, 66, 67), (34, 35, 43, 44, 53, 54, 64, 65),
    (38, 39, 47, 48, 57, 58, 68, 69), (31, 39, 48, 49), (40, 41, 50, 51),
    (42, 43, 52, 53), (44, 45, 54, 55), (46, 47, 56, 57), (48, 49, 58, 59),
    (40, 50, 60, 61), (50, 51, 61, 62), (52, 53, 63, 64), (54, 55, 65, 66),
    (56, 57, 67, 68), (58, 59, 69, 70),
)

# distance -> (number of qubits, check supports)
SUPPORTS: dict[int, tuple[int, tuple[tuple[int, ...], ...]]] = {
    3: (7, _D3_ROWS),
    5: (17, _D5_ROWS),
    7: (31, _D7_ROWS),
    9: (49, _D9_ROWS),
    11: (71, _D11_ROWS),
}

# Every distance with a check table.
ALL_DISTANCES = tuple(sorted(SUPPORTS))
# The distances the twoflag sweep (Python tables and twoflag/cpp/twoflag.cpp)
# supports; its command line offers only these.
DISTANCES = (3, 5, 7, 9)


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
        """Each check support as a qubit bitmask."""
        return tuple(sum(1 << q for q in support) for support in self.checks)

    @cached_property
    def weight8(self) -> tuple[int, ...]:
        """Row indices of the weight-8 checks (the two-flag blocks), in row order."""
        return tuple(row for row, support in enumerate(self.checks) if len(support) == 8)

    @cached_property
    def weight4(self) -> tuple[int, ...]:
        """Row indices of the weight-4 checks (fixed single-flag gadgets), in row order."""
        return tuple(row for row, support in enumerate(self.checks) if len(support) == 4)

    @property
    def n_flags(self) -> int:
        """One flag per weight-4 check plus two per weight-8 check."""
        return len(self.weight4) + 2 * len(self.weight8)

    def syndrome(self, data_mask: int) -> int:
        """Syndrome bits (bit i = check i) of an X error given as a qubit bitmask."""
        syndrome = 0
        for row, mask in enumerate(self.check_masks):
            syndrome |= ((data_mask & mask).bit_count() & 1) << row
        return syndrome

    def embed(self, check: int, local_mask: int) -> int:
        """Qubit bitmask of a pattern over the local indices of ``check``."""
        qubits = 0
        for i, q in enumerate(self.checks[check]):
            if local_mask >> i & 1:
                qubits |= 1 << q
        return qubits


def get_code(distance: int) -> ColorCode:
    if distance not in SUPPORTS:
        raise ValueError(f"unsupported distance {distance}; choose from {DISTANCES}")
    n, rows = SUPPORTS[distance]
    return ColorCode(distance=distance, n=n, checks=rows)


# ---------------------------------------------------------------- GF(2) tools
def gf2_rank(rows: list[int]) -> int:
    """Rank of a list of bitmask row vectors over GF(2)."""
    basis: dict[int, int] = {}  # leading bit -> basis vector
    for v in rows:
        while v:
            lead = v.bit_length() - 1
            if lead not in basis:
                basis[lead] = v
                break
            v ^= basis[lead]
    return len(basis)


def gf2_nullspace(rows: list[int], n: int) -> list[int]:
    """Basis (as bitmasks) of ``{x in F_2^n : <row, x> = 0 for every row}``."""
    pivots: dict[int, int] = {}  # pivot column -> fully reduced row
    for v in rows:
        for column, reduced in pivots.items():
            if v >> column & 1:
                v ^= reduced
        if not v:
            continue
        new_column = (v & -v).bit_length() - 1
        for column in list(pivots):
            if pivots[column] >> new_column & 1:
                pivots[column] ^= v
        pivots[new_column] = v
    basis = []
    for free in (c for c in range(n) if c not in pivots):
        x = 1 << free
        for column, reduced in pivots.items():
            if reduced >> free & 1:
                x |= 1 << column
        basis.append(x)
    return basis


def _span(vectors: list[int]) -> np.ndarray:
    """All 2^len(vectors) GF(2) combinations of the vectors."""
    span = np.zeros(1, dtype=np.uint64)
    for v in vectors:
        span = np.concatenate([span, span ^ np.uint64(v)])
    return span


# Number of pairwise XORs evaluated per numpy batch in exact_distance (16 MB of uint64).
_XORS_PER_BATCH = 1 << 21


# Kernels of larger dimension are not enumerated; exact_distance uses
# _distance_by_meet_in_the_middle instead (D11 has a kernel of dimension 36).
_MAX_ENUMERATED_KERNEL_DIM = 30


def exact_distance(code: ColorCode) -> int:
    """Exact minimum weight of a nontrivial logical X operator.

    Logicals are kernel vectors of H outside the row space.  Every check has
    even weight, so the row space is even-weight, and for k = 1 the other
    coset contains the all-ones vector (odd weight): the logicals are exactly
    the odd-weight kernel vectors.  The kernel (dimension n - rank) is
    enumerated completely by meet-in-the-middle: every vector is the XOR of
    one element from the span of each half of a kernel basis.
    """
    kernel_basis = gf2_nullspace(list(code.check_masks), code.n)
    if len(kernel_basis) > _MAX_ENUMERATED_KERNEL_DIM:
        return _distance_by_meet_in_the_middle(code, max_half=(code.distance - 1) // 2)
    half = len(kernel_basis) // 2
    left = _span(kernel_basis[:half])
    right = _span(kernel_basis[half:])
    best = code.n + 1
    batch = max(1, _XORS_PER_BATCH // len(right))
    for start in range(0, len(left), batch):
        weights = np.bitwise_count(left[start:start + batch, None] ^ right[None, :])
        odd = weights[(weights & 1) == 1]
        if odd.size:
            best = min(best, int(odd.min()))
    return best


def _subset_xors(keys: np.ndarray, max_size: int) -> list[tuple[np.ndarray, np.ndarray]]:
    """Per size s = 0..max_size: (XORs, smallest index) of all s-subsets of ``keys``."""
    n = len(keys)
    levels = [(np.zeros(1, dtype=np.uint64), np.full(1, n, dtype=np.int16))]
    for _ in range(max_size):
        values, first = levels[-1]
        new_values, new_first = [], []
        for i in range(n):  # prepend index i to every subset whose indices are all larger than i
            sel = first > i
            new_values.append(values[sel] ^ keys[i])
            new_first.append(np.full(int(sel.sum()), i, dtype=np.int16))
        levels.append((np.concatenate(new_values), np.concatenate(new_first)))
    return levels


def _distance_by_meet_in_the_middle(code: ColorCode, max_half: int) -> int:
    """Exact distance by meet in the middle on the data-qubit keys (for large kernels).

    The key of qubit q is ``parity | syndrome << 1`` of the error X_q.  A set of
    qubits is a nontrivial logical iff its keys XOR to 1 (zero syndrome, odd
    weight; see exact_distance).  A smallest such set has distinct qubits and
    splits into parts A, B with |A| <= ceil(w/2), |B| <= floor(w/2).  So, with
    m(v) = the least size of a subset with XOR v (among subsets of size <= h),
    the minimum weight, if at most 2h, is min over v of m(v) + m(v ^ 1): a
    meeting gives the logical A xor B of at most m(v) + m(v ^ 1) qubits, and
    a smallest logical gives a meeting of exactly its weight.  If there is no
    logical of weight <= 2h, one of weight 2h + 1 is looked for as a set A of
    h + 1 qubits (taken by smallest index, which stops at the first hit) and
    a set B of <= h with xor(A) ^ xor(B) = 1.  Raises if neither exists.
    """
    if code.r + 1 > 63:
        raise ValueError("keys do not fit in 63 bits")
    keys = np.array([(1 | code.syndrome(1 << q) << 1) for q in range(code.n)], dtype=np.uint64)
    levels = _subset_xors(keys, max_half)
    values = np.concatenate([v for v, _ in levels])
    sizes = np.concatenate([np.full(len(v), s, dtype=np.int8) for s, (v, _) in enumerate(levels)])
    order = np.lexsort((sizes, values))
    values, sizes = values[order], sizes[order]
    first = np.ones(len(values), dtype=bool)
    first[1:] = values[1:] != values[:-1]
    values, sizes = values[first], sizes[first]           # each XOR value once, with its least size
    partner = values ^ np.uint64(1)
    pos = np.minimum(np.searchsorted(values, partner), len(values) - 1)
    meets = values[pos] == partner
    if meets.any():
        return int((sizes[meets] + sizes[pos[meets]]).min())
    top_values, top_first = levels[max_half]
    for i in range(code.n):  # A = {i} plus a max_half-subset of larger indices
        candidates = (top_values[top_first > i] ^ keys[i]) ^ np.uint64(1)
        pos = np.minimum(np.searchsorted(values, candidates), len(values) - 1)
        if (values[pos] == candidates).any():
            return 2 * max_half + 1
    raise ValueError(f"no logical of weight <= {2 * max_half + 1}")


@dataclass(frozen=True)
class CodeReport:
    """Result of :func:`validate_code`; ``ok`` is the conjunction that must hold."""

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
    masks = code.check_masks
    rank = gf2_rank(list(masks))
    return CodeReport(
        distance=code.distance, n=code.n, r=code.r, rank=rank, k=code.n - 2 * rank,
        commute=all((a & b).bit_count() % 2 == 0 for a in masks for b in masks),
        even_weights=all(len(support) % 2 == 0 for support in code.checks),
        n_odd=code.n % 2 == 1, exact_distance=exact_distance(code),
        weight8_rows=code.weight8, n_weight4=len(code.weight4),
    )
