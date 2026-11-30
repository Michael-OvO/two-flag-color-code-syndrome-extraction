"""Exact w* at d = 11, 13 (frontier DP) for sample schedules of V9 and of V7 minus V9."""
import gzip, random, sys, time
import numpy as np
from pathlib import Path
from family import get
from frontier_t1 import FrontierT1
from twoflag.schedule import Schedule
from twoflag.tables import schedule_kappa
root = Path(sys.argv[1]); n9, ngap = int(sys.argv[2]), int(sys.argv[3])
random.seed(77)
def load(d):
    rows = gzip.decompress((root / f"certify/results/d{d}_valid.txt.gz").read_bytes()).decode().split()
    return list(zip(rows[0::2], rows[1::2]))
V7, V9 = load(7), load(9); s9 = set(V9)
gap = [s for s in V7 if s not in s9]
for d, k9, kg in ((11, n9, ngap), (13, max(1, n9 // 8), max(1, ngap // 8))):
    C = get(d, False); F = FrontierT1(C, 4)
    t0 = time.time(); res9 = {}; resg = {}
    for P, pi in random.sample(V9, k9):
        kap = schedule_kappa(Schedule(tuple(int(c) for c in pi), P), 13).astype(np.int64)
        w = F.wstar({t: kap for t in C.blocks}, d + 1); res9[w] = res9.get(w, 0) + 1
    for P, pi in random.sample(gap, kg):
        kap = schedule_kappa(Schedule(tuple(int(c) for c in pi), P), 13).astype(np.int64)
        w = F.wstar({t: kap for t in C.blocks}, d + 1); resg[w] = resg.get(w, 0) + 1
    print(f"d={d}: w* histogram over {k9} random schedules of V9: {res9};  over {kg} random schedules of V7\\V9: {resg}   [{time.time()-t0:.0f}s]", flush=True)
