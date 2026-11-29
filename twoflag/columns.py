"""Fault columns of the one-noisy-round ("aligned syndromes") model.

Model (X sector; the Z sector is its exact dual).  X-check gadgets: ancilla
in |+>, CNOTs ancilla->data and ancilla->flag, flags prepared in |0> and read
in Z.  The detectors are the flag outcomes of the noisy round and the perfect
Z-type syndrome of the residual data error (equivalently a noiseless round,
the noisy round and a noiseless round, with X-check flags paired to Z-check
syndromes).  The logical is the all-ones vector, so its value on a
zero-syndrome error is the data parity.

Columns (each of weight 1):
  * data      -- X on one data qubit (any time in the round);
  * flag      -- one flipped flag measurement (also covers flag prep errors and
                 X on a flag after its CNOT);
  * location  -- per gadget and per event index k, an X on the syndrome ancilla
                 just before event k.  It propagates to every later event, so
                 the column is the XOR of events k..end (the *suffix*).  An
                 X_anc X_target fault after event k equals location k; X_anc
                 alone after event k equals location k+1.  Location 0 is the
                 whole stabiliser with every flag hit twice (data part 1_8, a stabiliser,
                 hence zero in key space).

A column is stored as ``(syndrome, flags, parity)``; the packed signature is
``syndrome | flags << r`` and the packed key is ``signature << 1 | parity``.
Flag numbering: one flag per weight-4 check (row order of ``code.weight4``),
then ``2b, 2b+1`` after that for weight-8 block number b (row order of
``code.weight8``).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .codes import ColorCode
from .schedule import W4_EVENTS, Schedule


def gadget_location_columns(events) -> list[tuple[int, int]]:
    """Suffix columns of a gadget: [(local data mask, local flag mask)] for k = 0..m-1.

    ``events`` is a time-ordered sequence of ``('d', local_index)`` /
    ``('f', flag_index)`` tuples.
    """
    out = []
    data = flags = 0
    for kind, x in reversed(events):
        if kind == "d":
            data ^= 1 << x
        elif kind == "f":
            flags ^= 1 << x
        else:
            raise ValueError(kind)
        out.append((data, flags))
    out.reverse()
    return out


@dataclass(frozen=True)
class ColumnSet:
    code: ColorCode
    syndrome: tuple[int, ...]
    flags: tuple[int, ...]
    parity: tuple[int, ...]
    labels: tuple[str, ...]

    @property
    def r(self) -> int:
        return self.code.r

    def signatures(self) -> np.ndarray:
        r = self.code.r
        return np.array([s | (f << r) for s, f in zip(self.syndrome, self.flags)], dtype=np.uint64)

    def keys(self) -> np.ndarray:
        r = self.code.r
        return np.array([((s | (f << r)) << 1) | p for s, f, p in zip(self.syndrome, self.flags, self.parity)],
                        dtype=np.uint64)

    def nonzero_key_set(self) -> frozenset[int]:
        return frozenset(int(k) for k in self.keys() if k)

    def __len__(self) -> int:
        return len(self.syndrome)


def build_columns(code: ColorCode, schedule: Schedule | None) -> ColumnSet:
    """All columns for ``code`` with ``schedule`` on every weight-8 check."""
    if code.weight8 and schedule is None:
        raise ValueError("this code has weight-8 checks: a schedule is required")
    syn, fl, par, lab = [], [], [], []

    def add(data_mask, flag_mask, label):
        syn.append(code.syndrome(data_mask))
        fl.append(flag_mask)
        par.append(data_mask.bit_count() & 1)
        lab.append(label)

    for q in range(code.n):
        add(1 << q, 0, f"data{q}")
    for f in range(code.n_flags):
        add(0, 1 << f, f"flag{f}")
    for j, row in enumerate(code.weight4):
        for k, (dm, fm) in enumerate(gadget_location_columns(W4_EVENTS)):
            add(code.embed(row, dm), (fm << j) if fm else 0, f"w4[{row}]loc{k}")
    if code.weight8:
        events = schedule.events()
        base = len(code.weight4)
        for b, row in enumerate(code.weight8):
            for k, (dm, fm) in enumerate(gadget_location_columns(events)):
                add(code.embed(row, dm), fm << (base + 2 * b), f"w8[{row}]loc{k}")
    return ColumnSet(code, tuple(syn), tuple(fl), tuple(par), tuple(lab))
