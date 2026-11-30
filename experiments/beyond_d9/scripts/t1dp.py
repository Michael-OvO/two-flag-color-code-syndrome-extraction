"""Theorem T1 for an arbitrary toll table (not necessarily that of a schedule), on the family codes.

keys: state index = syndrome | parity << r   (r syndrome bits, then the parity bit).
mu[t] = min weight of a data error with key t (BFS over the 2^(r+1) keys; d <= 9).
wstar(table) = min over tuples of sum_b table[E_b] + mu[lgc + sum_b key_b(E_b)], computed by the per-key
recursion (Lemma perkey): R <- min_E R[t ^ key_b(E)] + table[E], block by block.
"""
from __future__ import annotations
import numpy as np
from functools import lru_cache
from family import get


@lru_cache(maxsize=None)
def mu_table(d, cap=None):
    C = get(d)
    cap = cap or d + 1
    size = 1 << (C.r + 1)
    dist = np.full(size, cap, dtype=np.uint8)
    dist[0] = 0
    gens = [C.syndrome(1 << q) | (1 << C.r) for q in range(C.n)]
    frontier = np.array([0], dtype=np.int64)
    for level in range(1, cap):
        nxt = []
        for g in gens:
            idx = frontier ^ g
            sel = idx[dist[idx] > level]
            dist[sel] = level
            nxt.append(sel)
        frontier = np.unique(np.concatenate(nxt))
        if frontier.size == 0:
            break
    return dist


@lru_cache(maxsize=None)
def block_keys(d):
    C = get(d)
    out = {}
    for pos, t in C.block_pos.items():
        ks = np.zeros(256, dtype=np.int64)
        for E in range(256):
            x = C.embed(t, E)
            ks[E] = C.syndrome(x) | ((E.bit_count() & 1) << C.r)
        out[pos] = ks
    return out


def wstar(d, table_of, cap=None, return_R=False):
    """table_of: dict block position -> length-256 integer array (toll of each local pattern), or one array."""
    C = get(d)
    cap = cap or d
    mu = mu_table(d)
    size = mu.size
    R = np.full(size, cap, dtype=np.uint8)
    R[0] = 0
    idx = np.arange(size, dtype=np.int64)
    for pos, ks in block_keys(d).items():
        tab = table_of[pos] if isinstance(table_of, dict) else table_of
        best = {}
        for E in range(1, 256):
            k = int(ks[E]); c = int(tab[E])
            if k == 0 or c >= cap:
                continue
            if c < best.get(k, cap):
                best[k] = c
        new = R.copy()
        for k, c in best.items():
            cand = R[idx ^ k].astype(np.int16) + c
            np.minimum(new, np.minimum(cand, cap).astype(np.uint8), out=new)
        R = new
    lgc = 1 << C.r
    tot = R.astype(np.int16) + mu[idx ^ lgc].astype(np.int16)
    w = int(tot.min())
    return (w, R) if return_R else w
