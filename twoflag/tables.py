"""Local toll tables: kappa (per weight-8 block) and M (fixed part).

kappa_S(E)
    For a gadget with location columns ``(data_i, flags_i)`` over its local
    indices, ``kappa(E) = min_{Y : sum_{i in Y} data_i = E} |Y| + wt(sum_{i in Y} flags_i)``.
    The flag term is the number of flag-measurement columns needed to cancel
    the residual flags.  ``kappa(0) = 0``.  Values are capped at ``cap``.

    For a schedule ``(pi, P)`` the table over *local* patterns is the base
    table of ``P`` (computed with ``pi = id``, i.e. over *time* positions of
    the data CNOTs) read through the relabelling ``pi``:
    ``kappa_{pi,P}(E) = kappa_{id,P}(T)`` with ``T_g = E_{pi[g]}``
    (``T = pi^{-1} E``).  See :func:`permute_table`.

M_d(sigma, ell)
    Minimum cost of a set of *fixed* columns (data columns, weight-4 gadget
    location columns, weight-4 flag-measurement columns) whose data error has
    syndrome sigma and parity ell and whose weight-4 flags all cancel, where
    flag-measurement columns are counted through ``popcount`` of the residual
    weight-4 flags.  Because the flag of weight-4 gadget j is touched only by
    that gadget's location columns and its own flag-measurement column, this
    equals the shortest path from 0 to ``(sigma, ell)`` in the Cayley graph of
    ``F_2^{r+1}`` whose generators are the data columns (cost 1) and, for each
    weight-4 gadget j and local pattern E != 0, the move ``(H e_E, |E|)`` with
    cost ``kappa_j(E)``.  (Reusing a generator never helps: kappa is
    subadditive, kappa(E1 + E2) <= kappa(E1) + kappa(E2), by symmetric
    difference of the realising subsets.)  :func:`fixed_cost_table_explicit`
    computes the literal definition with explicit weight-4 flag bits and is
    used in the tests to confirm the two agree.

State index convention: ``(syndrome << 1) | parity``.
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np

from .codes import ColorCode
from .columns import gadget_location_columns
from .schedule import W4_EVENTS, Schedule, block_events

IDENTITY = tuple(range(8))


def kappa_table(loc_columns, nbits: int, cap: int) -> np.ndarray:
    """kappa over all 2^nbits local data patterns, by enumerating all subsets."""
    data = np.zeros(1, dtype=np.int64)
    flags = np.zeros(1, dtype=np.int64)
    size = np.zeros(1, dtype=np.int64)
    for dm, fm in loc_columns:
        data = np.concatenate([data, data ^ dm])
        flags = np.concatenate([flags, flags ^ fm])
        size = np.concatenate([size, size + 1])
    cost = size + np.bitwise_count(flags.astype(np.uint64)).astype(np.int64)
    table = np.full(1 << nbits, cap, dtype=np.int64)
    np.minimum.at(table, data, cost)
    return np.minimum(table, cap).astype(np.uint8)


@lru_cache(maxsize=None)
def _base_kappa_cached(placement: str, cap: int) -> bytes:
    cols = gadget_location_columns(block_events(IDENTITY, placement))
    return kappa_table(cols, 8, cap).tobytes()


def base_kappa(placement: str, cap: int) -> np.ndarray:
    """kappa_{id,P} over time-position patterns, capped at ``cap``."""
    return np.frombuffer(_base_kappa_cached(placement, cap), dtype=np.uint8).copy()


@lru_cache(maxsize=None)
def _local_to_time(pi: tuple[int, ...]) -> np.ndarray:
    E = np.arange(256)
    T = np.zeros(256, dtype=np.int64)
    for g, loc in enumerate(pi):
        T |= ((E >> loc) & 1) << g
    return T


def permute_table(base: np.ndarray, pi) -> np.ndarray:
    """Local-pattern table of schedule (pi, P) from the base table of P."""
    return base[_local_to_time(tuple(pi))]


def schedule_kappa(schedule: Schedule, cap: int) -> np.ndarray:
    """kappa_S over local patterns, via the base table and pi."""
    return permute_table(base_kappa(schedule.placement, cap), schedule.pi)


def schedule_kappa_direct(schedule: Schedule, cap: int) -> np.ndarray:
    """kappa_S computed directly from the schedule's own columns (for tests)."""
    return kappa_table(gadget_location_columns(schedule.events()), 8, cap)


@lru_cache(maxsize=None)
def w4_kappa(cap: int) -> np.ndarray:
    """kappa of the fixed weight-4 single-flag gadget over its 16 local patterns."""
    return kappa_table(gadget_location_columns(W4_EVENTS), 4, cap)


def block_keys(code: ColorCode, row: int) -> np.ndarray:
    """State key ``(H e_E) << 1 | |E| mod 2`` of every local pattern E of check ``row``."""
    nb = len(code.checks[row])
    out = np.zeros(1 << nb, dtype=np.int64)
    for E in range(1 << nb):
        out[E] = (code.syndrome(code.embed(row, E)) << 1) | (E.bit_count() & 1)
    return out


def fixed_generators(code: ColorCode, cap: int) -> dict[int, int]:
    """Generators (state key -> cost) of the fixed part's Cayley graph."""
    gens: dict[int, int] = {}

    def add(key, cost):
        if key and cost < cap and cost < gens.get(key, cap):
            gens[key] = cost

    for q in range(code.n):
        add((code.syndrome(1 << q) << 1) | 1, 1)
    k4 = w4_kappa(cap)
    for row in code.weight4:
        keys = block_keys(code, row)
        for E in range(1, 16):
            add(int(keys[E]), int(k4[E]))
    return gens


def fixed_cost_table(code: ColorCode, cap: int) -> np.ndarray:
    """Dense M over all 2^(r+1) states, capped at ``cap`` (Dial's algorithm)."""
    size = 1 << (code.r + 1)
    dist = np.full(size, cap, dtype=np.uint8)
    dist[0] = 0
    gens = fixed_generators(code, cap)
    by_cost: dict[int, np.ndarray] = {}
    for key, c in gens.items():
        by_cost.setdefault(c, []).append(key)
    by_cost = {c: np.array(v, dtype=np.int64) for c, v in by_cost.items()}
    for level in range(cap - 1):
        frontier = np.flatnonzero(dist == level).astype(np.int64)
        if frontier.size == 0:
            continue
        for c, keys in by_cost.items():
            val = level + c
            if val >= cap:
                continue
            for g in keys:
                idx = frontier ^ g
                sel = idx[dist[idx] > val]
                dist[sel] = val
    return dist


def fixed_cost_table_explicit(code: ColorCode, cap: int) -> dict[int, int]:
    """Literal M: BFS over (syndrome, weight-4 flags, parity) with every fixed column.

    Returns {state key: cost} for reachable states with cost < cap.  Only
    practical for small codes; used to validate :func:`fixed_cost_table`.
    """
    nf = len(code.weight4)
    gens = set()
    for q in range(code.n):
        gens.add(((code.syndrome(1 << q) << 1) | 1) << nf)
    for j in range(nf):
        gens.add(1 << j)
    for j, row in enumerate(code.weight4):
        for dm, fm in gadget_location_columns(W4_EVENTS):
            e = code.embed(row, dm)
            key = (code.syndrome(e) << 1) | (e.bit_count() & 1)
            g = (key << nf) | (fm << j if fm else 0)
            if g:
                gens.add(g)
    dist = {0: 0}
    frontier = [0]
    for level in range(1, cap):
        nxt = []
        for s in frontier:
            for g in gens:
                t = s ^ g
                if t not in dist:
                    dist[t] = level
                    nxt.append(t)
        frontier = nxt
    mask = (1 << nf) - 1
    out: dict[int, int] = {}
    for s, c in dist.items():
        if s & mask == 0:
            k = s >> nf
            out[k] = min(out.get(k, cap), c)
    return out
