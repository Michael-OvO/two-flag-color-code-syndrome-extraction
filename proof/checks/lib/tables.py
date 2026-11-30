"""Tables over the state keys of a code: mu_d and the fixed-part table M_d.

mu_d(key) is the least weight of a data error with that state key.  M_d(key)
is the least number of *fixed* columns (data errors and the columns of the
weight-4 gadgets) that produce the key with all weight-4 flags clear.  The
weight-4 neutrality lemma says M_d = mu_d; w4_neutral.py checks it with the
two independent constructions of M_d below, and every other script then
uses ``mu_table`` as the fixed-part table.

All tables are dense arrays indexed by the state key and capped: entries
that would reach ``cap`` are stored as ``cap``.
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np

from .codes import Code
from .columns import W4_EVENTS, suffix_columns, w4_kappa


@lru_cache(maxsize=None)
def mu_table(d: int, cap: int) -> np.ndarray:
    """mu_d capped at ``cap``: breadth-first search from key 0, one data column per step."""
    code = Code(d)
    dist = np.full(1 << (code.r + 1), cap, dtype=np.uint8)
    dist[0] = 0
    data_columns = [code.key(1 << q) for q in range(code.n)]
    frontier = np.array([0], dtype=np.int64)
    for level in range(1, cap):
        for column in data_columns:
            reached = frontier ^ column
            dist[reached[dist[reached] == cap]] = level
        frontier = np.flatnonzero(dist == level)
        if frontier.size == 0:
            break
    dist.setflags(write=False)
    return dist


def m_table_w4(code: Code, cap: int) -> np.ndarray:
    """M_d as a shortest-path table: data columns cost 1, and for every weight-4
    check j and local pattern E != 0 the move key_j(E) costs kappa_w4(E).

    Bellman-Ford relaxation over the dense key space until nothing changes;
    for codes with at most 15 checks."""
    move_cost: dict[int, int] = {}
    for q in range(code.n):
        move_cost[code.key(1 << q)] = 1
    for row in code.w4:
        keys = code.block_keys(row)
        for E in range(1, 16):
            key, cost = int(keys[E]), int(w4_kappa()[E])
            if key and cost < move_cost.get(key, cap):
                move_cost[key] = cost
    size = 1 << (code.r + 1)
    dist = np.full(size, cap, dtype=np.int64)
    dist[0] = 0
    states = np.arange(size)
    for _ in range(cap):
        relaxed = dist.copy()
        for key, cost in move_cost.items():
            np.minimum(relaxed, dist[states ^ key] + cost, out=relaxed)
        relaxed = np.minimum(relaxed, cap)
        if np.array_equal(relaxed, dist):
            break
        dist = relaxed
    return dist


def m_table_explicit(code: Code, cap: int) -> dict[int, int]:
    """M_d literally: breadth-first search over (state key, weight-4 flag bits)
    with every fixed column as one step (a data error, a weight-4 location
    column, a weight-4 flag measurement).

    Returns {key: cost} for the keys reached with cost < cap and all flags clear."""
    n_flags = len(code.w4)
    steps = {code.key(1 << q) << n_flags for q in range(code.n)}
    steps |= {1 << flag for flag in range(n_flags)}
    for flag, row in enumerate(code.w4):
        for data_mask, flag_mask in suffix_columns(W4_EVENTS):
            step = (code.key(code.embed(row, data_mask)) << n_flags) | ((flag_mask & 1) << flag)
            if step:
                steps.add(step)
    dist = {0: 0}
    frontier = [0]
    for level in range(1, cap):
        reached = []
        for state in frontier:
            for step in steps:
                nxt = state ^ step
                if nxt not in dist:
                    dist[nxt] = level
                    reached.append(nxt)
        frontier = reached
    flags_clear = (1 << n_flags) - 1
    out: dict[int, int] = {}
    for state, cost in dist.items():
        if state & flags_clear == 0:
            out[state >> n_flags] = min(out.get(state >> n_flags, cap), cost)
    return out
