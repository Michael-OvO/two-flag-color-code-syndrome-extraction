"""Exact evaluation of Theorem T1 at any distance by a frontier DP in key space.

  w*(tables) = min over data errors x and block patterns (E_b) with  x + sum_b iota_b(E_b)  a nontrivial logical
               of  wt(x) + sum_b table_b(E_b).

Items, processed in a fixed order: every data qubit (binary choice, cost 1, toggles the checks containing it
and the parity) and every block (choice of a local pattern E, cost table_b(E), toggles the checks according to
the syndrome of iota_b(E) and the parity by |E|).  The DP state is the parity of every open check (a check
between its first and its last item) and the overall parity; a check is closed, with parity 0, after its last
item.  No dense table over the whole key space is needed, so d = 11, 13, 15, ... are cheap.
"""
from __future__ import annotations
import numpy as np


class FrontierT1:
    def __init__(self, C, place=4):
        self.C = C
        n = C.n
        # item order: qubits in index order; the block item right after the `place`-th qubit of its octagon
        after = {}
        for t in C.blocks:
            qs = sorted(C.checks[t])
            after.setdefault(qs[place - 1], []).append(t)
        items = []
        for q in range(n):
            items.append(("q", q))
            for t in after.get(q, []):
                items.append(("b", t))
        self.items = items
        # checks touched by each item
        self.block_syn = {}
        touch = []
        for kind, x in items:
            if kind == "q":
                touch.append(set(C.qfaces[x]))
            else:
                syn = np.zeros(256, dtype=object)
                tset = set()
                for E in range(256):
                    s = C.syndrome(C.embed(x, E))
                    syn[E] = s
                    tt = 0
                    while s:
                        if s & 1: tset.add(tt)
                        s >>= 1; tt += 1
                self.block_syn[x] = syn
                touch.append(tset)
        self.touch = touch
        first = {}; last = {}
        for i, ts in enumerate(touch):
            for t in ts:
                first.setdefault(t, i); last[t] = i
        assert len(first) == C.r
        # simulate to get bit positions
        open_list = []
        self.plan = []
        maxbits = 0
        for i, (kind, x) in enumerate(items):
            opened = [t for t in sorted(touch[i]) if first[t] == i]
            open_list.extend(opened)
            pos = {t: 1 + open_list.index(t) for t in touch[i]}
            snapshot = dict(pos)
            closing = [t for t in sorted(touch[i]) if last[t] == i]
            closes = [1 + open_list.index(t) for t in closing]      # positions before any removal
            maxbits = max(maxbits, len(open_list) + 1)
            for t in closing:
                open_list.remove(t)
            self.plan.append((kind, x, len(opened), snapshot, closes))
        assert not open_list
        self.maxbits = maxbits

    def wstar(self, tables, cap):
        """tables: dict check index of block -> length-256 integer array; returns min(w*, cap)."""
        C = self.C
        INF = np.uint8(cap)
        arr = np.full(2, INF, dtype=np.uint8); arr[0] = 0
        for kind, x, nopen, pos, closes in self.plan:
            for _ in range(nopen):
                arr = np.concatenate([arr, np.full_like(arr, INF)])
            size = arr.size
            idx = np.arange(size, dtype=np.int64)
            if kind == "q":
                mask = 1
                for t, p in pos.items(): mask |= 1 << p
                a1 = arr[idx ^ mask].astype(np.int16) + 1
                arr = np.minimum(arr, np.minimum(a1, cap).astype(np.uint8))
            else:
                tab = tables[x]; syn = self.block_syn[x]
                best = {}
                for E in range(1, 256):
                    c = int(tab[E])
                    if c >= cap: continue
                    s = int(syn[E]); k = bin(E).count("1") & 1
                    tt = 0
                    while s:
                        if s & 1: k |= 1 << pos[tt]
                        s >>= 1; tt += 1
                    if k == 0: continue
                    if c < best.get(k, cap): best[k] = c
                new = arr.copy()
                for k, c in best.items():
                    cand = arr[idx ^ k].astype(np.int16) + c
                    np.minimum(new, np.minimum(cand, cap).astype(np.uint8), out=new)
                arr = new
            for p in sorted(closes, reverse=True):
                size = arr.size
                arr = arr.reshape(size >> (p + 1), 2, 1 << p)[:, 0, :].reshape(size >> 1)
        assert arr.size == 2
        return int(arr[1])
