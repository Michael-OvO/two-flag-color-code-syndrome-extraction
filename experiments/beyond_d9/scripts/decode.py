"""Exact distance from an error pattern to the set of nontrivial logicals, by a frontier DP.

eta(C, e) = min{ wt(y + e) : y in ker H, wt(y) odd }   (= mu_d(key(e) + lgc) in the notation of the proof).
The DP runs over the qubits in index order; its state is the parity of every "open" check (a check with
both processed and unprocessed qubits) and the parity of wt(y).  Costs may be given per qubit (c0[q] for
y_q = 0, c1[q] for y_q = 1), so the same routine minimises wt(y + e) + (any qubit-local penalty).
A batch axis handles many patterns at once.
"""
from __future__ import annotations
import numpy as np

INF = 10 ** 4


def plan(C):
    first = [min(c) for c in C.checks]
    last = [max(c) for c in C.checks]
    return first, last


def eta_batch(C, c0, c1, want_parity=1, extra_checks=(), return_argmin=False):
    """c0, c1: int arrays of shape (B, n).  Returns the minimum over y in ker H (plus the supports in
    extra_checks, given as qubit tuples, which must also have even overlap) with wt(y) = want_parity mod 2
    of sum_q (c1 if y_q else c0).  With return_argmin, also returns one minimiser per batch row (as int)."""
    c0 = np.asarray(c0, dtype=np.int32)
    c1 = np.asarray(c1, dtype=np.int32)
    B, n = c0.shape
    checks = list(C.checks) + [tuple(x) for x in extra_checks]
    first = [min(c) for c in checks]
    last = [max(c) for c in checks]
    opens_at = [[] for _ in range(n)]
    closes_at = [[] for _ in range(n)]
    for t in range(len(checks)):
        opens_at[first[t]].append(t)
        closes_at[last[t]].append(t)
    qchecks = [[] for _ in range(n)]
    for t, c in enumerate(checks):
        for q in c:
            qchecks[q].append(t)
    open_list = []  # bit position 1 + idx
    arr = np.full((B, 2), INF, dtype=np.int32)
    arr[:, 0] = 0
    back = []  # per qubit: (choice array, bookkeeping) for argmin
    for q in range(n):
        for t in opens_at[q]:
            open_list.append(t)
            arr = np.concatenate([arr, np.full_like(arr, INF)], axis=1)
        mask = 1
        for t in qchecks[q]:
            mask |= 1 << (1 + open_list.index(t))
        idx = np.arange(arr.shape[1]) ^ mask
        a0 = arr + c0[:, q:q + 1]
        a1 = arr[:, idx] + c1[:, q:q + 1]
        choice = a1 < a0
        arr = np.where(choice, a1, a0)
        np.minimum(arr, INF, out=arr)
        closed = []
        for t in closes_at[q]:
            pos = 1 + open_list.index(t)
            size = arr.shape[1]
            arr = arr.reshape(B, size >> (pos + 1), 2, 1 << pos)[:, :, 0, :].reshape(B, size >> 1)
            closed.append(pos)
            open_list.remove(t)
        if return_argmin:
            back.append((choice, mask, closed))
    assert not open_list and arr.shape[1] == 2
    val = arr[:, want_parity].copy()
    if not return_argmin:
        return val
    ys = []
    for b in range(B):
        state = want_parity
        y = 0
        for q in range(n - 1, -1, -1):
            choice, mask, closed = back[q]
            for pos in reversed(closed):  # re-insert the removed (zero) bits
                lo = state & ((1 << pos) - 1)
                state = ((state >> pos) << (pos + 1)) | lo
            if choice[b, state]:
                y |= 1 << q
                state ^= mask
            # undo openings: newly opened bits are the top bits and must be zero
        ys.append(y)
    return val, ys


def eta(C, e_list, **kw):
    """eta for a list of patterns e (qubit bitmasks)."""
    n = C.n
    E = np.array([[(e >> q) & 1 for q in range(n)] for e in e_list], dtype=np.int32)
    return eta_batch(C, E, 1 - E, **kw)


def block_profile(C, block_check):
    """eta_d(E; b) for all 256 patterns of the weight-8 check with index block_check."""
    return eta(C, [C.embed(block_check, E) for E in range(256)])
