"""Property MW: is eta(e) always attained by a MINIMUM-weight logical?  Single blocks at d = 5, 7, 9 and
all tuples at d = 7 (exhaustive), sampled tuples at d = 9."""
import numpy as np, sys, time
from family import get
from strip_exhaustive import all_odd_kernel
from t1dp import mu_table, block_keys
rng = np.random.default_rng(3)
for d in (5, 7, 9):
    C = get(d)
    Lg = all_odd_kernel(C)
    w = np.bitwise_count(Lg)
    hist = {int(a): int(b) for a, b in zip(*np.unique(w, return_counts=True))}
    M = Lg[w == d]; M2 = Lg[w <= d + 2]
    print(f"d={d}: logical weight histogram (first entries) {dict(list(hist.items())[:4])}; #min-weight = {len(M)}")
    mu = mu_table(d); lgc = 1 << C.r
    bk = block_keys(d)
    # single blocks
    for pos, t in C.block_pos.items():
        es = np.array([C.embed(t, E) for E in range(256)], dtype=np.uint64)
        eta = mu[bk[pos] ^ lgc].astype(np.int64)
        etaM = np.bitwise_count(es[:, None] ^ M[None, :]).min(axis=1).astype(np.int64)
        etaM2 = np.bitwise_count(es[:, None] ^ M2[None, :]).min(axis=1).astype(np.int64)
        print(f"   block {pos}: #patterns where min-weight logicals are not optimal: {int((etaM > eta).sum())}; with weight <= d+2 allowed: {int((etaM2 > eta).sum())}")
    if d == 7:
        pos = list(C.block_pos)
        es = [np.array([C.embed(C.block_pos[p], E) for E in range(256)], dtype=np.uint64) for p in pos]
        ks = [bk[p] for p in pos]
        bad = 0; bad2 = 0; tot = 0; worst = 0
        t0 = time.time()
        for E0 in range(256):
            e12 = (es[1][:, None] ^ es[2][None, :]).ravel() ^ es[0][E0]
            k12 = (ks[1][:, None] ^ ks[2][None, :]).ravel() ^ ks[0][E0]
            eta = mu[k12 ^ lgc].astype(np.int64)
            etaM = np.full(len(e12), 99, dtype=np.int64)
            for chunk in np.array_split(M, max(1, len(M) // 64)):
                etaM = np.minimum(etaM, np.bitwise_count(e12[:, None] ^ chunk[None, :]).min(axis=1))
            bad += int((etaM > eta).sum()); tot += len(e12); worst = max(worst, int((etaM - eta).max()))
        print(f"   d=7 ALL {tot} tuples: min-weight logicals not optimal for {bad} tuples (max excess {worst})  [{time.time()-t0:.0f}s]")
