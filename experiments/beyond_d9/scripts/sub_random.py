"""SUB(d), randomised: random tuples of non-dominated patterns on random sets of k blocks (k = kmin..kmax).
usage: sub_random.py d nsamples seed [kmin kmax]"""
import sys, time
import numpy as np
from family import get
from fastdp import Plan
from decode import eta_batch
from profile_induction_types import expected_type
d, ns, seed = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
T = np.load("T.npy").astype(np.int64)
C = get(d); P = Plan(C); n = C.n
blocks = sorted(C.block_pos.items())
kmin = int(sys.argv[4]) if len(sys.argv) > 4 else 2
kmax = int(sys.argv[5]) if len(sys.argv) > 5 else len(blocks)
rng = np.random.default_rng(seed)
opts = []
for pos, t in blocks:
    s = T[expected_type(False, d, pos)]
    es = [C.embed(t, E) for E in range(256)]
    Eb = np.array([[(e >> q) & 1 for q in range(n)] for e in es], dtype=np.int32)
    w = eta_batch(C, Eb, 1 - Eb, want_parity=0)
    keep = [E for E in range(1, 255) if s[E] < w[E]]
    opts.append((Eb[keep].astype(np.uint8), s[keep]))
t0 = time.time(); worst = {}; cnt = {}; tight = {}
B = 512
done = 0
while done < ns:
    bits = np.zeros((B, n), dtype=np.uint8); cost = np.zeros(B, dtype=np.int64); ks = rng.integers(kmin, kmax + 1, size=B)
    for i in range(B):
        for b in rng.choice(len(blocks), size=ks[i], replace=False):
            j = rng.integers(len(opts[b][1]))
            bits[i] ^= opts[b][0][j]; cost[i] += opts[b][1][j]
    val = cost + P.eta(bits).astype(np.int64)
    for k in np.unique(ks):
        v = val[ks == k]
        worst[int(k)] = min(worst.get(int(k), 99), int(v.min())); cnt[int(k)] = cnt.get(int(k), 0) + len(v); tight[int(k)] = tight.get(int(k), 0) + int((v == d).sum())
    if val.min() < d:
        i = int(np.argmin(val)); print("VIOLATION value", int(val[i]), "k", int(ks[i]), "bits", bits[i].tolist(), flush=True)
    done += B
print(f"d={d} seed={seed}: {done} random tuples; per number of active blocks k: (samples, min of sum s_b + eta, #tight) = "
      f"{ {k: (cnt[k], worst[k], tight[k]) for k in sorted(cnt)} }; all >= {d}: {all(w >= d for w in worst.values())}  [{time.time()-t0:.0f}s]")
