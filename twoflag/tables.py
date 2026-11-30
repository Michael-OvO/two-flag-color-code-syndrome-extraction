"""Local toll tables: kappa (one gadget) and M (the fixed part).

kappa(E)
    For a gadget with location columns ``(data_i, flags_i)`` over its local
    indices, ``kappa(E) = min |Y| + wt(sum_{i in Y} flags_i)`` over the sets Y
    of locations with ``sum_{i in Y} data_i = E``.  The flag term counts the
    flag-measurement columns needed to cancel the residual flags.
    ``kappa(0) = 0``.  Values are capped at ``cap``.

    For a schedule ``(pi, P)`` the table over *local* patterns is the base
    table of ``P`` (the table for ``pi = identity``, indexed by the *time*
    positions of the data CNOTs) read through ``pi``:
    ``kappa_{pi,P}(E) = kappa_{id,P}(T)`` with ``T_g = E_{pi[g]}``.

M_d(sigma, ell)
    Minimum number of *fixed* columns (data columns, weight-4 location
    columns, weight-4 flag columns) whose data error has syndrome sigma and
    parity ell and whose weight-4 flags all cancel.  The flag of a weight-4
    gadget is touched only by that gadget's location columns and its own
    flag column, so this is the shortest path from 0 to ``(sigma, ell)`` in
    the Cayley graph of ``F_2^{r+1}`` whose generators are the data columns
    (cost 1) and, for each weight-4 gadget j and local pattern E != 0, the
    move ``(H e_E, |E|)`` of cost ``kappa_j(E)``.  Reusing a generator never
    helps because kappa is subadditive.  :func:`fixed_cost_table_explicit`
    evaluates the literal definition with explicit weight-4 flag bits; the
    tests confirm that the two agree.

A state ``(syndrome, parity)`` is indexed by its key ``(syndrome << 1) | parity``.
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np

from .codes import ColorCode
from .columns import gadget_location_columns
from .permutations import IDENTITY
from .placements import N_DATA
from .schedule import W4_EVENTS, Schedule, block_events

# A cap that no kappa value of these gadgets reaches: the largest value over
# all 954 placements is 8.  kappa_table verifies this whenever it is given
# this cap, so a table computed with it holds the exact values.
KAPPA_UNCAPPED = 13

N_PATTERNS = 1 << N_DATA  # local data patterns of a weight-8 check


# ---------------------------------------------------------------- kappa
def kappa_table(location_columns, n_local: int, cap: int) -> np.ndarray:
    """kappa over all 2^n_local local data patterns, by enumerating every set of locations."""
    data = np.zeros(1, dtype=np.int64)
    flags = np.zeros(1, dtype=np.int64)
    size = np.zeros(1, dtype=np.int64)
    for location_data, location_flags in location_columns:
        data = np.concatenate([data, data ^ location_data])
        flags = np.concatenate([flags, flags ^ location_flags])
        size = np.concatenate([size, size + 1])
    cost = size + np.bitwise_count(flags.astype(np.uint64)).astype(np.int64)
    table = np.full(1 << n_local, cap, dtype=np.int64)
    np.minimum.at(table, data, cost)
    if cap == KAPPA_UNCAPPED:
        assert table.max() < cap, "KAPPA_UNCAPPED is too small for this gadget"
    return table.astype(np.uint8)


@lru_cache(maxsize=None)
def _base_kappa(placement: str, cap: int) -> np.ndarray:
    return kappa_table(gadget_location_columns(block_events(IDENTITY, placement)), N_DATA, cap)


def base_kappa(placement: str, cap: int) -> np.ndarray:
    """kappa_{id,P} over time-position patterns, capped at ``cap``."""
    return _base_kappa(placement, cap).copy()


@lru_cache(maxsize=None)
def _local_to_time(pi: tuple[int, ...]) -> np.ndarray:
    """For every local pattern E, the time pattern T with ``T_g = E_{pi[g]}``."""
    local_patterns = np.arange(N_PATTERNS)
    time_patterns = np.zeros(N_PATTERNS, dtype=np.int64)
    for g, local_index in enumerate(pi):
        time_patterns |= ((local_patterns >> local_index) & 1) << g
    return time_patterns


def permute_table(base: np.ndarray, pi) -> np.ndarray:
    """Local-pattern table of schedule ``(pi, P)`` from the base table of P."""
    return base[_local_to_time(tuple(pi))]


def schedule_kappa(schedule: Schedule, cap: int) -> np.ndarray:
    """kappa_S over local patterns, from the base table of the placement and pi."""
    return permute_table(_base_kappa(schedule.placement, cap), schedule.pi)


def schedule_kappa_direct(schedule: Schedule, cap: int) -> np.ndarray:
    """kappa_S computed from the schedule's own columns, without the base table (for tests)."""
    return kappa_table(gadget_location_columns(schedule.events()), N_DATA, cap)


@lru_cache(maxsize=None)
def w4_kappa(cap: int) -> np.ndarray:
    """kappa of the fixed weight-4 gadget over its 16 local patterns."""
    return kappa_table(gadget_location_columns(W4_EVENTS), 4, cap)


# ---------------------------------------------------------------- state keys
def data_error_key(code: ColorCode, data_mask: int) -> int:
    """State key ``(syndrome << 1) | parity`` of an X error given as a qubit bitmask."""
    return (code.syndrome(data_mask) << 1) | (data_mask.bit_count() & 1)


def block_keys(code: ColorCode, row: int) -> np.ndarray:
    """State key of every local pattern E of check ``row``: ``(H e_E, |E| mod 2)``."""
    n_patterns = 1 << len(code.checks[row])
    keys = np.zeros(n_patterns, dtype=np.int64)
    for pattern in range(n_patterns):
        keys[pattern] = data_error_key(code, code.embed(row, pattern))
    return keys


# ---------------------------------------------------------------- fixed part M
def fixed_generators(code: ColorCode, cap: int) -> dict[int, int]:
    """Generators (state key -> cost) of the fixed part's Cayley graph, with costs below ``cap``."""
    generators: dict[int, int] = {}

    def add(key: int, cost: int) -> None:
        if key and cost < cap and cost < generators.get(key, cap):
            generators[key] = cost

    for q in range(code.n):
        add(data_error_key(code, 1 << q), 1)
    w4_cost = w4_kappa(cap)
    for row in code.weight4:
        keys = block_keys(code, row)
        for pattern in range(1, len(keys)):
            add(int(keys[pattern]), int(w4_cost[pattern]))
    return generators


def fixed_cost_table(code: ColorCode, cap: int, generators: dict[int, int] | None = None) -> np.ndarray:
    """M over all 2^(r+1) states, capped at ``cap``.

    Shortest paths from state 0, settled one cost level at a time (Dial's
    algorithm).  ``generators`` (state key -> cost) defaults to
    :func:`fixed_generators`; with the data columns alone the result is the
    coset-weight table of the code.
    """
    if generators is None:
        generators = fixed_generators(code, cap)
    keys_by_cost: dict[int, list[int]] = {}
    for key, cost in generators.items():
        keys_by_cost.setdefault(cost, []).append(key)
    cost_of = np.full(1 << (code.r + 1), cap, dtype=np.uint8)
    cost_of[0] = 0
    for level in range(cap - 1):
        frontier = np.flatnonzero(cost_of == level)
        for step_cost, keys in keys_by_cost.items():
            reached_cost = level + step_cost
            if reached_cost >= cap:
                continue
            for key in keys:
                targets = frontier ^ key
                cost_of[targets[cost_of[targets] > reached_cost]] = reached_cost
    return cost_of


def fixed_cost_table_explicit(code: ColorCode, cap: int) -> dict[int, int]:
    """M from its literal definition, for small codes.

    Breadth-first search over ``(state key, weight-4 flag bits)`` with every
    fixed column as a step.  Returns ``{state key: cost}`` for the states
    reachable with cost below ``cap``.  The tests use it to validate
    :func:`fixed_cost_table`.
    """
    n_w4 = len(code.weight4)
    columns = set()  # each packed as (state key << n_w4) | weight-4 flag bits
    for q in range(code.n):
        columns.add(data_error_key(code, 1 << q) << n_w4)
    for j in range(n_w4):
        columns.add(1 << j)
    for j, row in enumerate(code.weight4):
        for local_data, local_flag in gadget_location_columns(W4_EVENTS):
            column = (data_error_key(code, code.embed(row, local_data)) << n_w4) | (local_flag << j)
            if column:
                columns.add(column)
    cost_of = {0: 0}
    frontier = [0]
    for level in range(1, cap):
        next_frontier = []
        for state in frontier:
            for column in columns:
                target = state ^ column
                if target not in cost_of:
                    cost_of[target] = level
                    next_frontier.append(target)
        frontier = next_frontier
    flag_bits = (1 << n_w4) - 1
    return {state >> n_w4: cost for state, cost in cost_of.items() if state & flag_bits == 0}
