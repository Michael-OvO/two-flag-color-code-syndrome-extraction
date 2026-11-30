"""SUB(D_d), exhaustive, for any d: one exact evaluation of T1 (frontier DP in key space) with the minimal
block-dependent toll tables c_b = savings profile of block b (Profile Theorem).  w* = d  <=>  SUB(D_d).
Also the uniform table max(T1, T3) (resp. the max over the types present) and, as a control, tables lowered
by one on a single pattern (must give w* = d - 1).
usage: sub_frontier.py d [d ...]"""
import sys, time
import numpy as np
from family import get
from frontier_t1 import FrontierT1
from profile_induction_types import expected_type
T = np.load("T.npy").astype(np.int64)
for d in [int(x) for x in sys.argv[1:]]:
    for mirror in (False,):
        C = get(d, mirror)
        t0 = time.time()
        F = FrontierT1(C, 4)
        types = {t: expected_type(mirror, d, pos) for pos, t in C.block_pos.items()}
        per_block = {t: T[types[t]] for t in C.blocks}
        w = F.wstar(per_block, d + 1)
        t1 = time.time()
        uni = np.max(np.stack([T[m] for m in set(types.values())]), axis=0)
        wu = F.wstar({t: uni for t in C.blocks}, d + 1)
        # control: lower the toll of one savings-4 pattern of the first block by one
        t_first = C.blocks[0]
        ctrl = {t: per_block[t].copy() for t in C.blocks}
        E0 = int(np.flatnonzero(per_block[t_first] == 4)[0]); ctrl[t_first][E0] -= 1
        wc = F.wstar(ctrl, d + 1)
        print(f"d={d}: {len(C.blocks)} blocks, n={C.n}, state bits {F.maxbits}: w*(c_b = profile of b) = {w}  -> SUB(D_{d}): {w == d};  "
              f"w*(uniform max of the types present) = {wu};  control (one toll lowered by 1): {wc}   [{t1-t0:.0f}s + {time.time()-t1:.0f}s]", flush=True)
