"""An explicit minimum bad set of a schedule, read off the reduction theorem.

The witness is a list of column labels of ``bruteforce.column_list``: for
every block the location columns of a cheapest subset for the chosen
pattern, the flag columns for the flags that subset leaves raised, and a
minimum-weight data error for the fixed part.  A caller verifies it by
XOR-ing the independently built columns.
"""
from __future__ import annotations

import numpy as np

from .codes import LOGICAL_KEY, Code
from .columns import UNREACHABLE, events, subset_sums, suffix_columns
from .tables import mu_table


def kappa_with_witness(cols, nbits: int = 8):
    """(kappa table, for every pattern the subset mask of a cheapest column subset).

    Among the cheapest subsets the one with the smallest mask is taken."""
    data, flags, size = subset_sums(cols)
    cost = size + np.bitwise_count(flags.astype(np.uint64)).astype(np.int64)
    cheapest_first = np.argsort(cost, kind="stable")
    patterns, first = np.unique(data[cheapest_first], return_index=True)
    table = np.full(1 << nbits, UNREACHABLE, dtype=np.int64)
    subset = np.full(1 << nbits, -1, dtype=np.int64)
    table[patterns] = cost[cheapest_first][first]
    subset[patterns] = cheapest_first[first]
    return table, subset


def data_realisation(code: Code, state: int, mu: np.ndarray) -> list[int]:
    """Qubits of a minimum-weight data error with key ``state``.

    Greedy descent in ``mu``, which must be exact (not capped) along the way."""
    qubits = []
    data_columns = [code.key(1 << q) for q in range(code.n)]
    while state:
        here = int(mu[state])
        for q, column in enumerate(data_columns):
            if int(mu[state ^ column]) == here - 1:
                qubits.append(q)
                state ^= column
                break
        else:
            raise ValueError("mu table not exact at this state")
    return qubits


def _cheapest_pattern_per_key(code: Code, row: int, table: np.ndarray, mu: np.ndarray, cap: int) -> dict:
    """{key: (toll, pattern)} over the nonzero patterns of a block with toll < cap
    that are not dominated by a data error (toll < mu[key])."""
    keys = code.block_keys(row)
    best: dict[int, tuple[int, int]] = {}
    for E in range(1, 256):
        toll, key = int(table[E]), int(keys[E])
        if toll < cap and toll < int(mu[key]) and toll < best.get(key, (cap, 0))[0]:
            best[key] = (toll, E)
    return best


def dp_witness(code: Code, pi, seq: str, cap: int):
    """(labels of a minimum bad set, its size w*).  ``cap`` must exceed w*:
    partial tolls of ``cap`` or more are dropped."""
    mu = mu_table(code.d, max(cap, code.d) + 2)
    location_columns = suffix_columns(events(pi, seq)) if code.w8 else []
    if code.w8:
        table, cheapest_subset = kappa_with_witness(location_columns)

    # forward: layers[b][state] = (least toll, (state before block b, pattern chosen on block b))
    layers = []
    states = {0: (0, None)}
    for row in code.w8:
        moves = _cheapest_pattern_per_key(code, row, table, mu, cap)
        reached = {state: (toll, (state, 0)) for state, (toll, _) in states.items()}
        for state, (toll, _) in states.items():
            for key, (move_toll, E) in moves.items():
                total = toll + move_toll
                if total < cap and total < reached.get(state ^ key, (cap, None))[0]:
                    reached[state ^ key] = (total, (state, E))
        layers.append(reached)
        states = reached

    final_state, size = None, None
    for state, (toll, _) in states.items():
        total = toll + int(mu[state ^ LOGICAL_KEY])
        if size is None or total < size:
            final_state, size = state, total

    # backward: collect the columns of the chosen pattern of every block
    labels = []
    state = final_state
    for block in range(len(code.w8) - 1, -1, -1):
        _, (previous, E) = layers[block][state]
        if E:
            row = code.w8[block]
            raised = 0
            for k, (_, flag_mask) in enumerate(location_columns):
                if int(cheapest_subset[E]) >> k & 1:
                    labels.append(f"w8[{row}]loc{k}")
                    raised ^= flag_mask
            first_flag = len(code.w4) + 2 * block
            labels += [f"flag{first_flag + f}" for f in range(2) if raised >> f & 1]
        state = previous
    labels += [f"data{q}" for q in data_realisation(code, final_state ^ LOGICAL_KEY, mu)]
    return labels, size
