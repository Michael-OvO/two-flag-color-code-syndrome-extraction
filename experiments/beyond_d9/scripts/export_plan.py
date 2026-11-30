"""Write the frontier-DP plan of FrontierT1 for ft1.cpp.  usage: export_plan.py d mode out.txt
mode: sub      -> block tables = savings profiles (SUB(D_d)); dominated options (c >= min(|E|, 8-|E|)) dropped
      ctrl     -> the same with one toll lowered by one (must give d-1)
      all      -> sub without dropping dominated options (cross-check of the pruning)"""
import sys
import numpy as np
from family import get
from frontier_t1 import FrontierT1
from profile_induction_types import expected_type
d, mode, out = int(sys.argv[1]), sys.argv[2], sys.argv[3]
T = np.load("T.npy").astype(np.int64)
C = get(d, False); F = FrontierT1(C, 4)
cap = d + 1
types = {t: expected_type(False, d, pos) for pos, t in C.block_pos.items()}
tabs = {t: T[types[t]].copy() for t in C.blocks}
if mode == "ctrl":
    t0 = C.blocks[len(C.blocks) // 2]; E0 = int(np.flatnonzero(tabs[t0] == 4)[0]); tabs[t0][E0] -= 1
pc = [bin(x).count("1") for x in range(256)]
with open(out, "w") as f:
    f.write(f"{cap}\n")
    for kind, x, nopen, pos, closes in F.plan:
        if nopen: f.write(f"O {nopen}\n")
        if kind == "q":
            mask = 1
            for t, p in pos.items(): mask |= 1 << p
            f.write(f"Q {mask}\n")
        else:
            tab = tabs[x]; syn = F.block_syn[x]; best = {}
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
print(f"d={d} mode={mode}: plan written, state bits {F.maxbits}")
