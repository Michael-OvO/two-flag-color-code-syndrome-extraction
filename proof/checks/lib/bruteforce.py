"""w*(S) by brute force: the least number of columns whose keys sum to LOGICAL_KEY.

Independent of the reduction theorem and of ``columns.suffix_columns``: the
columns are rebuilt here by explicit propagation of an ancilla fault, and
the minimum is found by an exhaustive meet in the middle over column sets.

The search itself (:func:`mitm_min_bad`) works on any list of 64-bit keys in
which bit 0 marks "flips the logical".  It serves the column model and the
Pauli-frame circuits (lib/frames.py).  The Stim-based checks do not use it:
stimlib.py has its own search over the symptoms of a detector error model
(``stimlib.min_weight``), so that the two brute forces of reduction.py are
separate routines.
"""
from __future__ import annotations

import numpy as np

from .codes import LOGICAL_KEY, Code
from .columns import W4_EVENTS, events


def column_list(code: Code, pi=None, seq: str | None = None, w4_events=W4_EVENTS):
    """Every column of the X-sector model as (label, data mask, flag mask).

    Labels: ``data{q}``, ``flag{f}``, ``w4[{row}]loc{k}``, ``w8[{row}]loc{k}``.
    Flag numbering: the weight-4 flags first (in row order), then flags
    2b, 2b + 1 of the b-th weight-8 block (after the weight-4 flags)."""
    cols = [(f"data{q}", 1 << q, 0) for q in range(code.n)]
    cols += [(f"flag{f}", 0, 1 << f) for f in range(code.n_flags)]

    def add_location_columns(gadget_events, label):
        """An X on the ancilla just before event k reaches every later target."""
        for k in range(len(gadget_events)):
            data = flags = 0
            for kind, target in gadget_events[k:]:
                if kind == "d":
                    data ^= 1 << target
                else:
                    flags ^= 1 << target
            cols.append((f"{label}loc{k}", data, flags))

    for flag, row in enumerate(code.w4):
        support = code.checks[row]
        add_location_columns([("d", support[x]) if kind == "d" else ("f", flag) for kind, x in w4_events],
                             f"w4[{row}]")
    for block, row in enumerate(code.w8):
        support = code.checks[row]
        first_flag = len(code.w4) + 2 * block
        add_location_columns([("d", support[x]) if kind == "d" else ("f", first_flag + x)
                              for kind, x in events(pi, seq)], f"w8[{row}]")
    return cols


def column_keys(code: Code, pi=None, seq: str | None = None, w4_events=W4_EVENTS) -> list[int]:
    """The key ``((syndrome | flags << r) << 1) | parity`` of every column.

    A set of columns is bad iff its keys sum to LOGICAL_KEY: zero syndrome,
    all flags clear, odd data weight."""
    return [((code.syndrome(data) | (flags << code.r)) << 1) | (data.bit_count() & 1)
            for _, data, flags in column_list(code, pi, seq, w4_events)]


# -------------------------------------------------------------- meet in the middle
def sorted_distinct(values: np.ndarray) -> np.ndarray:
    """The distinct values in increasing order.  Sorts ``values`` in place."""
    values.sort()
    keep = np.ones(len(values), dtype=bool)
    keep[1:] = values[1:] != values[:-1]
    return values[keep]


class SubsetXors:
    """The XORs of s distinct elements of a list of 64-bit values, s = 0 .. max_size.

    ``level(s)`` is the sorted array of the distinct XORs of exactly s
    elements.  Levels are built on demand, each from the one before it."""

    def __init__(self, values, max_size: int):
        self.values = np.array(sorted({int(v) for v in values}), dtype=np.uint64)
        self.max_size = max_size
        self._levels = [np.zeros(1, dtype=np.uint64)]
        # The XORs of the newest level, one per subset, grouped by the largest element index of the
        # subset in increasing order; the first _extendable[j] of them use only elements below index j.
        self._newest = np.zeros(1, dtype=np.uint64)
        self._extendable = np.ones(len(self.values), dtype=np.int64)

    def level(self, size: int) -> np.ndarray:
        if size > self.max_size:
            raise ValueError(f"level {size} requested, max_size is {self.max_size}")
        while len(self._levels) <= size:
            self._add_level()
        return self._levels[size]

    def _add_level(self) -> None:
        """Add element j to every subset of the newest level that lies below j."""
        group_start = np.concatenate([[0], np.cumsum(self._extendable)])
        xors = np.empty(group_start[-1], dtype=np.uint64)
        for j, value in enumerate(self.values):
            np.bitwise_xor(self._newest[:self._extendable[j]], value, out=xors[group_start[j]:group_start[j + 1]])
        if len(self._levels) == self.max_size:      # the last level: its generation order is not needed again
            self._newest = None
            self._levels.append(sorted_distinct(xors))
        else:
            self._newest, self._extendable = xors, group_start[:-1]
            self._levels.append(sorted_distinct(xors.copy()))


def subset_xor_levels(values, max_size: int) -> list[np.ndarray]:
    """levels[s] = sorted distinct XORs of exactly s distinct elements of ``values``, s = 0 .. max_size."""
    xors = SubsetXors(values, max_size)
    return [xors.level(size) for size in range(max_size + 1)]


def some_pair_differs_in_bit0(level_a: np.ndarray, level_b: np.ndarray) -> bool:
    """Is there u in level_a with u ^ 1 in level_b?  Both sorted and distinct."""
    if level_a is level_b:
        # u and u ^ 1 differ only in the lowest bit, so they are neighbours in the sorted array
        return bool(np.any(level_a[1:] ^ level_a[:-1] == 1))
    if len(level_b) == 0:
        return False
    partners = level_a ^ np.uint64(1)
    position = np.searchsorted(level_b, partners)
    position[position == len(level_b)] = 0
    return bool(np.any(level_b[position] == partners))


def mitm_min_bad(keys, bound: int) -> int:
    """The least number of distinct keys whose XOR is LOGICAL_KEY (= 1), if it is
    at most ``bound``; otherwise ``bound + 1``.

    Exhaustive meet in the middle.  A set of w keys with XOR 1 splits into
    halves of sizes floor(w/2) and ceil(w/2) whose XORs differ exactly in
    bit 0.  Conversely two subsets of sizes a and b whose XORs differ exactly
    in bit 0 have a symmetric difference of at most a + b keys with XOR 1.
    So the first w for which the two half-levels contain such a pair is the
    minimum."""
    assert LOGICAL_KEY == 1
    xors = SubsetXors([key for key in keys if key], (bound + 1) // 2)
    for size in range(1, bound + 1):
        small_half = size // 2
        if some_pair_differs_in_bit0(xors.level(small_half), xors.level(size - small_half)):
            return size
    return bound + 1
