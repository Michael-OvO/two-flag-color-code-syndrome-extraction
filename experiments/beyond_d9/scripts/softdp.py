"""Frontier DP with hard checks and 'soft' groups.

minimise  K * wt(y + e) + (number of soft groups with odd overlap with y)   over y in L(C)
(each soft group g is handled by a virtual variable t_g with cost 1 in the hard check g + {t_g}).
"""
from __future__ import annotations
import numpy as np

INF = 10 ** 6


def soft_min(C, e_list, groups, K=64, want_parity=1, return_argmin=False):
    n = C.n
    groups = [sorted(g) for g in groups]
    # processing order: qubits in index order, virtual variable of a group right after its last qubit
    after = {}
    for gi, g in enumerate(groups):
        after.setdefault(g[-1], []).append(gi)
    order = []            # entries ('q', q) or ('t', gi)
    for q in range(n):
        order.append(("q", q))
        for gi in after.get(q, []):
            order.append(("t", gi))
    var_of = {v: i for i, v in enumerate(order)}
    nv = len(order)
    checks = [[var_of[("q", q)] for q in c] for c in C.checks]
    for gi, g in enumerate(groups):
        checks.append([var_of[("q", q)] for q in g] + [var_of[("t", gi)]])
    B = len(e_list)
    c0 = np.zeros((B, nv), dtype=np.int64)
    c1 = np.zeros((B, nv), dtype=np.int64)
    par = np.zeros(nv, dtype=bool)
    for i, (kind, x) in enumerate(order):
        if kind == "q":
            bit = np.array([(e >> x) & 1 for e in e_list], dtype=np.int64)
            c0[:, i] = K * bit
            c1[:, i] = K * (1 - bit)
            par[i] = True
        else:
            c1[:, i] = 1
    first = [min(c) for c in checks]
    last = [max(c) for c in checks]
    opens_at = [[] for _ in range(nv)]
    closes_at = [[] for _ in range(nv)]
    vchecks = [[] for _ in range(nv)]
    for t, c in enumerate(checks):
        opens_at[first[t]].append(t)
        closes_at[last[t]].append(t)
        for v in c:
            vchecks[v].append(t)
    open_list = []
    arr = np.full((B, 2), INF, dtype=np.int64)
    arr[:, 0] = 0
    back = []
    for v in range(nv):
        for t in opens_at[v]:
            open_list.append(t)
            arr = np.concatenate([arr, np.full_like(arr, INF)], axis=1)
        mask = 1 if par[v] else 0
        for t in vchecks[v]:
            mask |= 1 << (1 + open_list.index(t))
        idx = np.arange(arr.shape[1]) ^ mask
        a0 = arr + c0[:, v:v + 1]
        a1 = arr[:, idx] + c1[:, v:v + 1]
        choice = a1 < a0
        arr = np.minimum(np.where(choice, a1, a0), INF)
        closed = []
        for t in closes_at[v]:
            pos = 1 + open_list.index(t)
            size = arr.shape[1]
            arr = arr.reshape(B, size >> (pos + 1), 2, 1 << pos)[:, :, 0, :].reshape(B, size >> 1)
            closed.append(pos)
            open_list.remove(t)
        if return_argmin:
            back.append((choice, mask, closed))
    assert not open_list
    val = arr[:, want_parity].copy()
    if not return_argmin:
        return val
    ys = []
    for b in range(B):
        state = want_parity
        y = 0
        for v in range(nv - 1, -1, -1):
            choice, mask, closed = back[v]
            for pos in reversed(closed):
                lo = state & ((1 << pos) - 1)
                state = ((state >> pos) << (pos + 1)) | lo
            if choice[b, state]:
                if order[v][0] == "q":
                    y |= 1 << order[v][1]
                state ^= mask
        ys.append(y)
    return val, ys
