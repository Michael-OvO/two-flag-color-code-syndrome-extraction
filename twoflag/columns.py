"""Fault columns of the one-noisy-round model.

Model (X sector; the Z sector is its exact dual).  X-check gadgets: ancilla
in |+>, CNOTs ancilla->data and ancilla->flag, flags prepared in |0> and read
in Z.  The detectors are the flag outcomes of the noisy round and the perfect
Z-type syndrome of the residual data error.  The logical is the all-ones
vector, so its value on a zero-syndrome error is the data parity.

Every fault is one *column* of weight 1.  The labels are the fault names of
the witness stream (``certify/README.md``):

``q<i>``
    X on data qubit i, at any time in the round.
``f<row>.<k>``
    One flipped measurement of flag k of check ``row`` (k = 0 for a weight-4
    check; k = 0 / 1 for the flag labelled ``'1'`` / ``'2'`` of a weight-8
    check).  It also covers a flag preparation error and an X on the flag
    after its CNOT.
``g<row>.<p>``
    X on the syndrome ancilla of check ``row`` just before event p of its
    gadget.  The fault propagates through every later CNOT, so the column is
    the XOR of events p..end (a *suffix*).  An X_anc X_target fault after
    event p equals location p; X_anc alone after event p equals location
    p + 1.  Location 0 hits the whole support and every flag twice; its data
    part is a stabiliser, so its key is zero.

A column is stored as ``(syndrome, flags, parity)``.  Its packed key is
``((syndrome | flags << r) << 1) | parity``.  Flag bits: one per weight-4
check (in the order of ``code.weight4``), then two per weight-8 check (in the
order of ``code.weight8``).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import NamedTuple

import numpy as np

from .codes import ColorCode
from .schedule import W4_EVENTS, Schedule


def gadget_location_columns(events) -> list[tuple[int, int]]:
    """Suffix columns of a gadget: ``(local data mask, local flag mask)`` for each event index.

    ``events`` is a time-ordered sequence of ``('d', local index)`` and
    ``('f', flag index)`` tuples.
    """
    suffixes = []
    data = flags = 0
    for kind, index in reversed(events):
        if kind == "d":
            data ^= 1 << index
        elif kind == "f":
            flags ^= 1 << index
        else:
            raise ValueError(kind)
        suffixes.append((data, flags))
    suffixes.reverse()
    return suffixes


@dataclass(frozen=True)
class ColumnSet:
    """All columns of a code and schedule, as parallel tuples."""

    code: ColorCode
    syndrome: tuple[int, ...]
    flags: tuple[int, ...]
    parity: tuple[int, ...]
    labels: tuple[str, ...]

    def keys(self) -> np.ndarray:
        r = self.code.r
        return np.array([((s | (f << r)) << 1) | p for s, f, p in zip(self.syndrome, self.flags, self.parity)],
                        dtype=np.uint64)

    def nonzero_key_set(self) -> frozenset[int]:
        return frozenset(int(k) for k in self.keys() if k)

    def __len__(self) -> int:
        return len(self.syndrome)


class _Gadget(NamedTuple):
    """The gadget of one check and where its flags sit in the flag bitmask."""

    row: int
    events: tuple
    n_flags: int
    first_flag_bit: int


def _gadgets(code: ColorCode, schedule: Schedule | None) -> list[_Gadget]:
    """Gadgets in flag-bit order: the weight-4 checks, then the weight-8 checks."""
    per_check = [(row, W4_EVENTS, 1) for row in code.weight4]
    if code.weight8:
        per_check += [(row, schedule.events(), 2) for row in code.weight8]
    gadgets = []
    first_flag_bit = 0
    for row, events, n_flags in per_check:
        gadgets.append(_Gadget(row, events, n_flags, first_flag_bit))
        first_flag_bit += n_flags
    return gadgets


def build_columns(code: ColorCode, schedule: Schedule | None) -> ColumnSet:
    """All columns for ``code`` with ``schedule`` on every weight-8 check."""
    if code.weight8 and schedule is None:
        raise ValueError("this code has weight-8 checks: a schedule is required")
    syndromes, flag_masks, parities, labels = [], [], [], []

    def add(data_mask: int, flag_mask: int, label: str) -> None:
        syndromes.append(code.syndrome(data_mask))
        flag_masks.append(flag_mask)
        parities.append(data_mask.bit_count() & 1)
        labels.append(label)

    gadgets = _gadgets(code, schedule)
    for q in range(code.n):
        add(1 << q, 0, f"q{q}")
    for gadget in gadgets:
        for k in range(gadget.n_flags):
            add(0, 1 << (gadget.first_flag_bit + k), f"f{gadget.row}.{k}")
    for gadget in gadgets:
        for p, (local_data, local_flags) in enumerate(gadget_location_columns(gadget.events)):
            add(code.embed(gadget.row, local_data), local_flags << gadget.first_flag_bit, f"g{gadget.row}.{p}")
    return ColumnSet(code, tuple(syndromes), tuple(flag_masks), tuple(parities), tuple(labels))
