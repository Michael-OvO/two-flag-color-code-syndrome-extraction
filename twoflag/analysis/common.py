"""Shared helpers for the analysis layer.

Conventions (inherited from :mod:`twoflag`)
  * A *local pattern* ``E`` is an 8-bit mask over the local indices of a
    weight-8 check (local index i = ``support[i]`` in listed order).
  * A *time pattern* ``T`` is an 8-bit mask over the time slots of the data
    CNOTs; schedule ``(pi, P)`` touches local index ``pi[g]`` at slot ``g``, so
    ``T_g = E_{pi[g]}`` and ``kappa_{pi,P}(E) = kappa_{id,P}(T)``.
  * Permutations of ``0..7`` are indexed by their Lehmer rank, the row index
    of :data:`PERMS` (lexicographic order, identical to the legacy index).
  * A relabelling ``sigma`` acts on local patterns by moving bit ``i`` to bit
    ``sigma[i]`` and on schedules by ``(pi, P) -> (sigma o pi, P)``.

Danger profile
  ``m_d^b(E) = M_d(H e_b(E), 1 + |E|)`` for block ``b``.  Because the fixed
  weight-4 gadget never adds a cheaper move than plain data errors (checked in
  :func:`fixed_table_is_pure_data`), ``M_d`` is the coset-leader weight of the
  code, so ``m_d^b(E)`` is the Hamming distance from the local error ``E`` to
  the nearest nontrivial logical operator: the number of extra data errors that
  turn ``E`` into an undetectable logical.  A block alone is safe iff
  ``kappa_S(E) + m_d^b(E) >= d`` for every ``E``.

Data-closed toll table
  ``hat_kappa(E) = min_{E'} kappa(E') + |E + E'|``, also minimised over the
  complement ``E + 1^8``.  Within one block, ``E`` and its complement have the
  same (syndrome, parity) key, and adding a data error to a block move is
  always available in the fixed part, so the exact verdict at every distance
  depends on a schedule only through ``hat_kappa`` (see
  :func:`closed_table`).  This is the coarsest schedule invariant used here.
"""
from __future__ import annotations

import gzip
import itertools
from functools import lru_cache
from pathlib import Path

import numpy as np

from ..codes import ColorCode, get_code
from ..schedule import all_placements
from ..tables import base_kappa, block_keys, fixed_cost_table, fixed_generators

RESULTS = Path(__file__).resolve().parents[1] / "results"
N_PLACEMENTS = 954
N_PERMS = 40320
PATTERNS = np.arange(256, dtype=np.int64)

#: All permutations of 0..7, row index = Lehmer rank.
PERMS: np.ndarray = np.array(list(itertools.permutations(range(8))), dtype=np.int8)

#: Cyclic order of the local labels around the octagon (listed-support convention).
OCTAGON_CYCLE: tuple[int, ...] = (0, 1, 3, 5, 7, 6, 4, 2)


# ------------------------------------------------------------- permutations
_FACT = np.array([5040, 720, 120, 24, 6, 2, 1, 1], dtype=np.int64)


def perm_rank(perms) -> np.ndarray:
    """Lehmer ranks of an ``(N, 8)`` array (or a single permutation)."""
    p = np.atleast_2d(np.asarray(perms, dtype=np.int64))
    smaller = (p[:, None, :] < p[:, :, None])  # smaller[n, i, j] = p[j] < p[i]
    upper = np.triu(np.ones((8, 8), dtype=bool), 1)
    counts = (smaller & upper).sum(axis=2)
    r = counts @ _FACT
    return r if np.ndim(perms) == 2 else r[0]


def compose(a, b) -> tuple[int, ...]:
    """``(a o b)[g] = a[b[g]]``."""
    return tuple(int(a[x]) for x in b)


def pattern_action(sigma) -> np.ndarray:
    """Index array ``a`` with ``a[E] = sigma E`` (bit i of E moved to bit sigma[i])."""
    out = np.zeros(256, dtype=np.int64)
    for i, s in enumerate(sigma):
        out |= ((PATTERNS >> i) & 1) << int(s)
    return out


@lru_cache(maxsize=1)
def local_to_time_all() -> np.ndarray:
    """``(40320, 256)`` uint8: row r maps a local pattern E to its time pattern under PERMS[r]."""
    out = np.zeros((N_PERMS, 256), dtype=np.uint8)
    for g in range(8):
        out |= (((PATTERNS[None, :] >> PERMS[:, g:g + 1].astype(np.int64)) & 1) << g).astype(np.uint8)
    return out


def complement_index() -> np.ndarray:
    return 255 - PATTERNS


# ------------------------------------------------------------- valid sets
@lru_cache(maxsize=None)
def load_valid(d: int) -> tuple[np.ndarray, np.ndarray]:
    """``(placement_ids, perm_ranks)`` of every valid schedule in ``results/d{d}_valid.csv.gz``."""
    raw = gzip.decompress((RESULTS / f"d{d}_valid.csv.gz").read_bytes()).decode().split("\n")[1:]
    rows = [line.split(",") for line in raw if line]
    pids = np.array([int(r[0]) for r in rows], dtype=np.int64)
    pis = np.frombuffer("".join(r[2] for r in rows).encode(), dtype=np.uint8).reshape(-1, 8) - ord("0")
    return pids, perm_rank(pis)


def valid_matrix(d: int) -> np.ndarray:
    """Boolean ``(954, 40320)`` matrix: entry ``[P, rank(pi)]`` is True iff valid at distance d."""
    V = np.zeros((N_PLACEMENTS, N_PERMS), dtype=bool)
    pids, ranks = load_valid(d)
    V[pids, ranks] = True
    return V


# ------------------------------------------------------------- toll tables
@lru_cache(maxsize=None)
def base_tables(cap: int = 13) -> np.ndarray:
    """``(954, 256)`` int16 base toll tables kappa_{id,P} over time patterns (cap 13 = uncapped)."""
    return np.array([base_kappa(s, cap) for s in all_placements()], dtype=np.int16)


def closed_table(table: np.ndarray) -> np.ndarray:
    """Data-closed, complement-reduced toll table(s) ``hat_kappa`` (last axis = 256 patterns).

    ``hat_kappa(E) = min(min_{E'} kappa(E') + |E + E'|, same for complement)``.
    The exact verdict depends on kappa only through ``hat_kappa``: a block move
    E' followed by data errors E + E' costs at least as much in the global
    minimisation (data columns are generators of M_d), and E, E + 1^8 have the
    same key.
    """
    t = np.minimum(table, table[..., 255 - PATTERNS]).astype(np.int16)
    while True:
        old = t
        for b in range(8):
            t = np.minimum(t, t[..., PATTERNS ^ (1 << b)] + 1)
        if np.array_equal(t, old):
            return t


@lru_cache(maxsize=None)
def closed_base_tables() -> np.ndarray:
    """``hat_kappa`` of every placement's base table, ``(954, 256)``."""
    return closed_table(base_tables())


def local_tables(table_rows: np.ndarray, pids: np.ndarray, ranks: np.ndarray) -> np.ndarray:
    """Local-pattern tables (uint8) of schedules ``(pids[i], PERMS[ranks[i]])`` from per-placement time tables."""
    l2t = local_to_time_all()
    out = np.empty((len(pids), 256), dtype=np.uint8)
    step = 65536
    for a in range(0, len(pids), step):
        b = min(a + step, len(pids))
        out[a:b] = table_rows[pids[a:b, None], l2t[ranks[a:b]].astype(np.intp)]
    return out


# ------------------------------------------------------------- danger profiles
def fixed_table_is_pure_data(code: ColorCode, cap: int) -> bool:
    """True iff the weight-4 gadget moves never beat plain data errors in M (so M = coset weight)."""
    pure = fixed_cost_table_data_only(code, cap)
    moves_ok = all(int(pure[k]) <= c for k, c in fixed_generators(code, cap).items())
    return moves_ok and np.array_equal(pure, fixed_cost_table(code, cap))


def fixed_cost_table_data_only(code: ColorCode, cap: int) -> np.ndarray:
    """Coset-leader weight table over states ``(syndrome << 1) | parity`` (data columns only)."""
    size = 1 << (code.r + 1)
    dist = np.full(size, cap, dtype=np.uint8)
    dist[0] = 0
    gens = np.array([(code.syndrome(1 << q) << 1) | 1 for q in range(code.n)], dtype=np.int64)
    for level in range(cap - 1):
        frontier = np.flatnonzero(dist == level)
        for g in gens:
            idx = frontier ^ g
            sel = idx[dist[idx] > level + 1]
            dist[sel] = level + 1
    return dist


@lru_cache(maxsize=None)
def _fixed(d: int) -> np.ndarray:
    return fixed_cost_table(get_code(d), d)


def danger_profile(d: int, block: int) -> np.ndarray:
    """``m_d(E)`` for every local pattern of weight-8 block ``block`` (row order of code.weight8)."""
    code = get_code(d)
    return _fixed(d)[block_keys(code, code.weight8[block]) ^ 1].astype(np.int16)


def danger_profiles(d: int) -> list[np.ndarray]:
    return [danger_profile(d, b) for b in range(len(get_code(d).weight8))]


def popcount8(x) -> np.ndarray:
    return np.bitwise_count(np.asarray(x, dtype=np.uint64)).astype(np.int64)
