"""Deliberately simple exact checker, used only for cross-validation.

No decomposition and no shared column code: the columns are rebuilt here by
propagating a single ancilla X fault through each gadget, CNOT by CNOT, and
the minimum bad-set weight is found by meet-in-the-middle over all subsets
of at most ceil((d-1)/2) distinct columns.

Correctness of the MITM: columns are deduplicated on their key
``(signature, parity)`` (a duplicate never helps mod 2) and zero columns are
dropped.  If a bad set B with |B| = w <= d-1 exists, split it into halves of
sizes ceil(w/2), floor(w/2) <= h; both halves have the same signature and
opposite parity, so they appear as keys k and k ^ 1 in the subset tables.
Conversely two subsets with keys k, k ^ 1 give a bad set (their symmetric
difference) of size <= their size sum.  The weight-1 case is the empty set
paired with a zero-signature odd-parity column, the weight-2 case is two
equal-signature columns of opposite parity.
"""
from __future__ import annotations

import numpy as np

from .codes import ColorCode


def _propagate(events, start: int):
    """X fault on the ancilla before event ``start``: return (data set, flag set)."""
    anc_x = True
    data, flags = set(), set()
    for k, (kind, target) in enumerate(events):
        if k < start:
            continue
        # CNOT ancilla -> target copies the ancilla's X onto the target.
        if anc_x:
            (data if kind == "d" else flags).symmetric_difference_update({target})
    return data, flags


def column_keys(code: ColorCode, pi=None, placement: str | None = None) -> list[int]:
    """Packed keys ``(syndrome | flags << r) << 1 | parity`` of every column."""
    r = code.r
    checks = [set(s) for s in code.checks]
    w4 = [i for i, s in enumerate(code.checks) if len(s) == 4]
    w8 = [i for i, s in enumerate(code.checks) if len(s) == 8]
    nflags = len(w4) + 2 * len(w8)

    def key(qubits, flag_ids):
        syn = 0
        for i, s in enumerate(checks):
            if len(qubits & s) % 2:
                syn |= 1 << i
        sig = syn
        for f in flag_ids:
            sig ^= 1 << (r + f)
        return (sig << 1) | (len(qubits) % 2)

    keys = [key({q}, ()) for q in range(code.n)]
    keys += [key(set(), (f,)) for f in range(nflags)]
    for j, row in enumerate(w4):
        sup = code.checks[row]
        ev = [("d", sup[0]), ("f", j), ("d", sup[1]), ("d", sup[2]), ("f", j), ("d", sup[3])]
        for k in range(len(ev)):
            dq, fq = _propagate(ev, k)
            keys.append(key(dq, fq))
    if w8:
        for b, row in enumerate(w8):
            sup = code.checks[row]
            ev, g = [], 0
            for ch in placement:
                if ch == "D":
                    ev.append(("d", sup[pi[g]]))
                    g += 1
                else:
                    ev.append(("f", len(w4) + 2 * b + int(ch) - 1))
            for k in range(len(ev)):
                dq, fq = _propagate(ev, k)
                keys.append(key(dq, fq))
    return keys


def min_bad_weight_keys(keys, bound: int) -> int:
    """Smallest size of a bad set if <= bound, else bound + 1."""
    uniq = np.array(sorted({int(k) for k in keys if k}), dtype=np.uint64)
    h = (bound + 1) // 2
    levels = [np.zeros(1, dtype=np.uint64)]
    last = [np.full(1, -1, dtype=np.int64)]
    for _t in range(h):
        xs, ls = [], []
        px, pl = levels[-1], last[-1]
        for j in range(len(uniq)):
            sel = pl < j
            if sel.any():
                xs.append(px[sel] ^ uniq[j])
                ls.append(np.full(int(sel.sum()), j, dtype=np.int64))
        levels.append(np.concatenate(xs) if xs else np.zeros(0, dtype=np.uint64))
        last.append(np.concatenate(ls) if ls else np.zeros(0, dtype=np.int64))
    sets = [np.unique(x) for x in levels]
    one = np.uint64(1)
    for w in range(1, bound + 1):
        for a in range(0, min(h, w) + 1):
            b = w - a
            if b < a or b > h:
                continue
            if np.isin(sets[a] ^ one, sets[b], assume_unique=True).any():
                return w
    return bound + 1


def min_bad_weight(code: ColorCode, pi=None, placement: str | None = None, d: int | None = None) -> int:
    """Exact minimum bad-set weight, capped at d (= code distance by default)."""
    d = code.distance if d is None else d
    return min(min_bad_weight_keys(column_keys(code, pi, placement), d - 1), d)
