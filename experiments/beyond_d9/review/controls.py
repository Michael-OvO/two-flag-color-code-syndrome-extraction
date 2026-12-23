"""Negative controls with the referee evaluator: lower ONE toll by one at assorted (block, pattern); expect d-1.
Also: raise nothing / lower a zero-saving pattern is impossible (toll 0)."""
import sys, subprocess, random
import numpy as np
from mycode import build
d = int(sys.argv[1]); nctl = int(sys.argv[2]); random.seed(1000 + d)
C = build(d); tab = {int(l.split()[0]): np.array(l.split()[1:], dtype=int) for l in open(f"tab_{d}_A.txt")}
L = C["L"]
def run(mods):
    out = subprocess.run(["./t1", f"code_{d}_A.txt", f"tab_{d}_A.txt", "4", "0", "0"] + [str(x) for m in mods for x in m], capture_output=True, text=True).stdout
    return int(out.split("result=")[1].split()[0])
# choose blocks: corner blocks, hyp-adjacent, bulk, leg; patterns of each toll value 1..4
blocks = C["blocks"]
pos = {C["centres"][t]: t for t in blocks}
special = [pos[(0, 0)]] + [pos[p] for p in pos if -(p[0] + p[1]) == L - 1 and (p[0] == 0 or p[1] == 0)]
picks = list(dict.fromkeys(special + random.sample(blocks, min(len(blocks), nctl))))[:nctl]
res = []
for i, t in enumerate(picks):
    want = 1 + i % 4
    Es = [E for E in range(1, 255) if tab[t][E] == want] or [E for E in range(1, 255) if tab[t][E] >= 1]
    E = random.choice(Es)
    w = run([(t, E, -1)])
    res.append((C["centres"][t], E, int(tab[t][E]), w))
    print(f"d={d} block {C['centres'][t]} E={E:08b} toll {tab[t][E]}->{tab[t][E]-1}: result {w} {'OK' if w == d - 1 else 'UNEXPECTED'}", flush=True)
# raising tolls must not lower: raise 5 random tolls by one
mods = [(random.choice(blocks), random.randrange(1, 255), 1) for _ in range(5)]
print(f"d={d} five tolls raised by 1: result {run(mods)} (expect {d})")
print("ALL_OK", all(r[3] == d - 1 for r in res), len(res))
