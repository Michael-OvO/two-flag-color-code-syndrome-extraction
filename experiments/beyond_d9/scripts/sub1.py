"""Is single-block sufficiency a property of the code alone?  Test the 'universal minimal toll'
c(E) = max(1, max over the block types present at d of the savings T(E)) (E != 0), c(0) = 0.
If w*(c) >= d then EVERY toll table that satisfies the single-block conditions (and kappa >= 1 off 0)
is valid at d.  Also the exact per-block version c_b(E) = max(1, s_d(E; b))."""
import sys, pickle, numpy as np, time
from t1dp import wstar, mu_table, block_keys
from family import get
P = pickle.load(open("profiles_15.pkl", "rb"))
for d in (5, 7, 9):
    t0 = time.time()
    C = get(d)
    per_block = {}
    for pos in C.block_pos:
        s = P["table"][(d, pos)].astype(np.int16)
        c = np.maximum(s, 1); c[0] = 0
        per_block[pos] = c
    uni = np.max(np.stack(list(per_block.values())), axis=0)
    w_block = wstar(d, per_block, cap=d + 1)
    w_uni = wstar(d, uni, cap=d + 1)
    print(f"d={d}: w*(per-block minimal toll c_b) = {w_block};  w*(uniform minimal toll max_b c_b) = {w_uni}   [{time.time()-t0:.1f}s]")
