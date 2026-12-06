"""Frontier-DP plan for Theorem T1 with an arbitrary qubit order (same items and semantics as frontier_t1.py /
ft1.cpp; only the processing order differs).  Orders: 'row' (original: anti-diagonal rows), 'hyp' (sweep ALONG the
hypotenuse: sort by x - y, cuts perpendicular to the hypotenuse), 'col' (sort by x)."""
import sys
import numpy as np
from family import get
from phi import T
from profile_induction_types import expected_type

ORDERS = {
    "row": lambda p: (-(p[0] + p[1]), -p[0]),
    "hyp": lambda p: (p[0] - p[1], p[0] + p[1]),
    "hyp2": lambda p: (p[0] - p[1], -(p[0] + p[1])),
    "col": lambda p: (p[0], p[1]),
}

class Plan:
    def __init__(self, C, order="hyp", place=4):
        self.C = C
        qorder = sorted(range(C.n), key=lambda q: ORDERS[order](C.xy[q]))
        rank = {q: i for i, q in enumerate(qorder)}
        after = {}
        for t in C.blocks:
            qs = sorted(C.checks[t], key=lambda q: rank[q])
            after.setdefault(qs[place - 1], []).append(t)
        items = []
        for q in qorder:
            items.append(("q", q))
            for t in after.get(q, []): items.append(("b", t))
        self.items = items
        self.block_syn = {}; touch = []
        for kind, x in items:
            if kind == "q": touch.append(set(C.qfaces[x]))
            else:
                syn = [C.syndrome(C.embed(x, E)) for E in range(256)]
                self.block_syn[x] = syn
                tset = set()
                for s in syn:
                    tt = 0
                    while s:
                        if s & 1: tset.add(tt)
                        s >>= 1; tt += 1
                touch.append(tset)
        first = {}; last = {}
        for i, ts in enumerate(touch):
            for t in ts: first.setdefault(t, i); last[t] = i
        assert len(first) == C.r
        open_list = []; self.plan = []; maxbits = 0
        for i, (kind, x) in enumerate(items):
            opened = [t for t in sorted(touch[i]) if first[t] == i]
            open_list.extend(opened)
            pos = {t: 1 + open_list.index(t) for t in touch[i]}
            closing = [t for t in sorted(touch[i]) if last[t] == i]
            closes = [1 + open_list.index(t) for t in closing]
            maxbits = max(maxbits, len(open_list) + 1)
            for t in closing: open_list.remove(t)
            self.plan.append((kind, x, len(opened), dict(pos), closes))
        assert not open_list
        self.maxbits = maxbits

    def export(self, out, mode="sub", mirror=False):
        C = self.C; d = C.d; cap = d + 1
        tabs = {t: T[expected_type(mirror, d, pos)].copy() for pos, t in C.block_pos.items()}
        if mode == "ctrl":
            t0 = C.blocks[len(C.blocks) // 2]; E0 = int(np.flatnonzero(tabs[t0] == 4)[0]); tabs[t0][E0] -= 1
        pc = [bin(x).count("1") for x in range(256)]
        with open(out, "w") as f:
            f.write(f"{cap}\n")
            for kind, x, nopen, pos, closes in self.plan:
                if nopen: f.write(f"O {nopen}\n")
                if kind == "q":
                    mask = 1
                    for t, p in pos.items(): mask |= 1 << p
                    f.write(f"Q {mask}\n")
                else:
                    tab = tabs[x]; syn = self.block_syn[x]; best = {}
                    for E in range(1, 256):
                        c = int(tab[E])
                        if c >= cap: continue
                        if mode != "all" and c >= min(pc[E], 8 - pc[E]): continue
                        s = int(syn[E]); k = pc[E] & 1; tt = 0
                        while s:
                            if s & 1: k |= 1 << pos[tt]
                            s >>= 1; tt += 1
                        if k and c < best.get(k, cap): best[k] = c
                    f.write(f"B {len(best)} " + " ".join(f"{k} {c}" for k, c in best.items()) + "\n")
                if closes:
                    f.write(f"C {len(closes)} " + " ".join(str(p) for p in sorted(closes, reverse=True)) + "\n")

if __name__ == "__main__":
    if sys.argv[1] == "bits":
        for d in range(int(sys.argv[2]), int(sys.argv[3]) + 1, 2):
            C = get(d, False)
            print(d, {o: min(Plan(C, o, pl).maxbits for pl in (3, 4, 5, 6)) for o in ORDERS}, flush=True)
    else:
        d, order, place, mode, out = int(sys.argv[2]), sys.argv[3], int(sys.argv[4]), sys.argv[5], sys.argv[6]
        P = Plan(get(d, False), order, place); P.export(out, mode)
        print(f"d={d} order={order} place={place} mode={mode}: state bits {P.maxbits}")
