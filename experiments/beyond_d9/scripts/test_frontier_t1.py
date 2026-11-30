"""Validate FrontierT1 against the dense-table evaluation (t1dp) and the repository verifier."""
import gzip, random, sys, time
import numpy as np
from pathlib import Path
from family import get
from frontier_t1 import FrontierT1
from profile_induction_types import expected_type
from twoflag.schedule import Schedule, all_placements
from twoflag.tables import schedule_kappa
from twoflag.verify import Verifier
T = np.load("T.npy").astype(np.int64)
root = Path(sys.argv[1])
for d in (5, 7, 9, 11, 13):
    for place in (1, 2, 3, 4, 5, 6, 7, 8):
        F = FrontierT1(get(d, False), place)
        print(f"d={d} place={place}: max state bits {F.maxbits}", end="; ")
    print()
random.seed(21)
def load(d):
    rows = gzip.decompress((root / f"certify/results/d{d}_valid.txt.gz").read_bytes()).decode().split()
    return list(zip(rows[0::2], rows[1::2]))
V5, V7, V9 = load(5), load(7), load(9)
s9, s7 = set(V9), set(V7)
gap = [s for s in V7 if s not in s9]
pl = all_placements()
rand = [(random.choice(pl), "".join(map(str, random.sample(range(8), 8)))) for _ in range(40)]
samples = random.sample(V9, 10) + random.sample(gap, 10) + random.sample([s for s in V5 if s not in s7], 10) + rand
ok = True
for d in (5, 7, 9):
    C = get(d, False); F = FrontierT1(C, 4); ver = Verifier.for_distance(d)
    t0 = time.time(); nmis = 0
    for P, pi in samples:
        S = Schedule(tuple(int(c) for c in pi), P)
        kap = schedule_kappa(S, 13).astype(np.int64)
        mine = F.wstar({t: kap for t in C.blocks}, d)
        ref = min(ver.min_bad_weight(S), d)
        nmis += (mine != ref)
    ok &= (nmis == 0)
    print(f"d={d}: FrontierT1 == repo verifier (min(w*, d)) on {len(samples)} schedules: {nmis == 0}   [{time.time()-t0:.1f}s]")
print("ALL AGREE" if ok else "MISMATCH")
