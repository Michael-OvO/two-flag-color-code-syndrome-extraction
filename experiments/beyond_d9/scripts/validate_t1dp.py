"""Validate t1dp.wstar (family codes, own mu table, per-key recursion) against the repo verifier on real schedules."""
import gzip, random, sys, time
import numpy as np
from pathlib import Path
from t1dp import wstar
from twoflag.schedule import Schedule
from twoflag.tables import schedule_kappa
from twoflag.verify import Verifier
root = Path(sys.argv[1])
random.seed(11)
def load(d):
    rows = gzip.decompress((root / f"certify/results/d{d}_valid.txt.gz").read_bytes()).decode().split()
    return list(zip(rows[0::2], rows[1::2]))
V5, V7, V9 = load(5), load(7), load(9)
s9 = set(V9); s7 = set(V7)
gap = [s for s in V7 if s not in s9]
only5 = [s for s in V5 if s not in s7]
from twoflag.schedule import all_placements
pl = all_placements()
rand = [(random.choice(pl), "".join(map(str, random.sample(range(8), 8)))) for _ in range(6)]
samples = [("V9", s) for s in random.sample(V9, 3)] + [("V7\\V9", s) for s in random.sample(gap, 3)] + \
          [("V5\\V7", s) for s in random.sample(only5, 3)] + [("random", s) for s in rand]
ver = {d: Verifier.for_distance(d) for d in (5, 7, 9)}
ok = True
for d in (5, 7, 9):
    t0 = time.time()
    for tag, (P, pi) in (samples if d < 9 else samples[:9]):
        S = Schedule(tuple(int(c) for c in pi), P)
        kap = schedule_kappa(S, 13).astype(np.int16)
        mine = wstar(d, kap, cap=d)           # min(w*, d)
        ref = min(ver[d].min_bad_weight(S), d)
        ok &= (mine == ref)
        print(f"d={d} {tag:7s} {P} {pi}: t1dp {mine}  repo {ref}  {'ok' if mine == ref else 'MISMATCH'}")
    print(f"   [{time.time()-t0:.0f}s]", flush=True)
print("ALL AGREE" if ok else "MISMATCH FOUND")
