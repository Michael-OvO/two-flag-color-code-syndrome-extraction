"""Deliberately simple exact checker, used only for cross-validation.

It uses no decomposition and shares no column code with the rest of the
package: the columns are rebuilt here by propagating a single ancilla X fault
through each gadget, CNOT by CNOT, and the minimum bad-set weight is found by
meet-in-the-middle over all sets of at most ``ceil((d-1)/2)`` distinct
columns.

Why the meet-in-the-middle is exact.  Columns are deduplicated on their key
(two equal columns cancel mod 2) and zero columns are dropped.  If a bad set
of size w <= d - 1 exists, split it into halves of sizes ceil(w/2) and
floor(w/2); both are within the enumerated size, and their XORs have the same
signature and opposite parity, i.e. keys k and k ^ 1.  Conversely two sets
with keys k and k ^ 1 give a bad set (their symmetric difference) no larger
than their sizes combined.
"""
from __future__ import annotations

import numpy as np

from .codes import ColorCode

# Two column sets form a bad set iff their keys differ exactly in the parity bit.
_PARITY_BIT = np.uint64(1)


def _propagate(events, start: int) -> tuple[set, set]:
    """X fault on the ancilla just before event ``start``: the (data qubits, flags) it flips."""
    data, flags = set(), set()
    for kind, target in events[start:]:
        # A CNOT ancilla -> target copies the ancilla's X onto the target.
        (data if kind == "d" else flags).symmetric_difference_update({target})
    return data, flags


def column_keys(code: ColorCode, pi=None, placement: str | None = None) -> list[int]:
    """Packed keys ``((syndrome | flags << r) << 1) | parity`` of every column.

    Order: data qubits, flag measurements, then the ancilla locations of the
    weight-4 gadgets and of the weight-8 gadgets.
    """
    checks = [set(support) for support in code.checks]
    w4_rows = [row for row, support in enumerate(code.checks) if len(support) == 4]
    w8_rows = [row for row, support in enumerate(code.checks) if len(support) == 8]
    n_flags = len(w4_rows) + 2 * len(w8_rows)

    def key(qubits, flag_ids) -> int:
        signature = 0
        for row, support in enumerate(checks):
            if len(qubits & support) % 2:
                signature |= 1 << row
        for flag in flag_ids:
            signature ^= 1 << (code.r + flag)
        return (signature << 1) | (len(qubits) % 2)

    gadgets = []  # event lists over qubit indices and global flag indices
    for j, row in enumerate(w4_rows):
        q = code.checks[row]
        gadgets.append([("d", q[0]), ("f", j), ("d", q[1]), ("d", q[2]), ("f", j), ("d", q[3])])
    for block, row in enumerate(w8_rows):
        q = code.checks[row]
        events = []
        data_cnots_done = 0
        for ch in placement:
            if ch == "D":
                events.append(("d", q[pi[data_cnots_done]]))
                data_cnots_done += 1
            else:
                events.append(("f", len(w4_rows) + 2 * block + int(ch) - 1))
        gadgets.append(events)

    keys = [key({q}, ()) for q in range(code.n)]
    keys += [key(set(), (flag,)) for flag in range(n_flags)]
    for events in gadgets:
        keys += [key(*_propagate(events, start)) for start in range(len(events))]
    return keys


def _sorted_unique(values: np.ndarray) -> np.ndarray:
    """The distinct values in increasing order.

    Same result as ``np.unique``, which is several times slower on these
    arrays (numpy 2.4 deduplicates through a hash table before sorting).
    """
    values = np.sort(values)
    is_first = np.ones(len(values), dtype=bool)
    is_first[1:] = values[1:] != values[:-1]
    return values[is_first]


def _subset_xors(columns: np.ndarray, max_size: int) -> list[np.ndarray]:
    """For each size t = 0..max_size: the distinct XORs of t distinct columns, sorted."""
    xors = [np.zeros(1, dtype=np.uint64)]  # the empty set
    # Largest column index in each set; extending only by larger indices builds every set once.
    last_index = [np.full(1, -1, dtype=np.int64)]
    for _ in range(max_size):
        smaller_xors, smaller_last = xors[-1], last_index[-1]
        new_xors, new_last = [], []
        for j, column in enumerate(columns):
            extendable = smaller_last < j
            if extendable.any():
                new_xors.append(smaller_xors[extendable] ^ column)
                new_last.append(np.full(int(extendable.sum()), j, dtype=np.int64))
        xors.append(np.concatenate(new_xors) if new_xors else np.zeros(0, dtype=np.uint64))
        last_index.append(np.concatenate(new_last) if new_last else np.zeros(0, dtype=np.int64))
    return [_sorted_unique(x) for x in xors]


def min_bad_weight_keys(keys, bound: int) -> int:
    """Smallest size of a bad set if it is at most ``bound``, else ``bound + 1``."""
    columns = np.array(sorted({int(k) for k in keys if k}), dtype=np.uint64)
    half = (bound + 1) // 2
    xors = _subset_xors(columns, half)
    for weight in range(1, bound + 1):
        for small in range(0, min(half, weight) + 1):
            large = weight - small
            if large < small or large > half:
                continue
            if np.isin(xors[small] ^ _PARITY_BIT, xors[large], assume_unique=True).any():
                return weight
    return bound + 1


def min_bad_weight(code: ColorCode, pi=None, placement: str | None = None, d: int | None = None) -> int:
    """Exact minimum bad-set weight, capped at d (default: the code distance)."""
    d = code.distance if d is None else d
    return min(min_bad_weight_keys(column_keys(code, pi, placement), d - 1), d)
