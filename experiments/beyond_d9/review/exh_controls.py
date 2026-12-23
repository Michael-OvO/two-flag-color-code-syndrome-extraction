"""Exhaustive single-toll negative controls: every (block, E) with T_b(E) >= 1 lowered by one must give d-1,
with the referee evaluator and with the repo pipeline (frontier2 plan, mode sub, + ft1.cpp)."""
import sys, subprocess, numpy as np
R = "../.."
sys.path[:0] = [R + "/scripts", R + "/r5"]
import frontier2
from family import get
from mycode import build
d = int(sys.argv[1]); do_repo = len(sys.argv) < 3
C = build(d); RC = get(d, False); P = frontier2.Plan(RC, "hyp", 4)
true = {int(l.split()[0]): np.array(l.split()[1:], dtype=int) for l in open(f"tab_{d}_A.txt")}
order = list(RC.block_pos.items()); cent2t = {C["centres"][t]: t for t in C["blocks"]}
lookup = {pos: i for i, (pos, _) in enumerate(order)}
frontier2.expected_type = lambda mirror, dd, pos: lookup[pos]
base = np.array([true[cent2t[pos]] for pos, _ in order])
n = 0; badm = 0; badr = 0; vals_m = {}; vals_r = {}
for bi, (pos, _) in enumerate(order):
    t = cent2t[pos]
    for E in range(1, 255):
        if true[t][E] < 1: continue
        n += 1
        o = subprocess.run(["./t1", f"code_{d}_A.txt", f"tab_{d}_A.txt", "2", "0", "0", str(t), str(E), "-1"], capture_output=True, text=True).stdout
        m = int(o.split("result=")[1].split()[0]); vals_m[m] = vals_m.get(m, 0) + 1; badm += m != d - 1
        if do_repo:
            T2 = base.copy(); T2[bi, E] -= 1; frontier2.T = T2
            P.export(f"xc_{d}.txt", "sub")
            rr = int(subprocess.run(["./ft1_repo", f"xc_{d}.txt", "2"], capture_output=True, text=True).stdout.split("result")[1])
            vals_r[rr] = vals_r.get(rr, 0) + 1; badr += rr != d - 1
print(f"d={d}: {n} controls; referee results {vals_m} (not d-1: {badm}); repo results {vals_r} (not d-1: {badr})")
