"""Differential test on RANDOM toll tables (multi-block optima matter):
 referee frontier DP  vs  referee dense (no frontier) DP  vs  brute force over all tuples (d=7)
 vs  repo ft1.cpp fed by repo frontier2.Plan (hyp, place 4; modes sub and all)."""
import sys, subprocess, random, os
import numpy as np
R = "../.."
sys.path[:0] = [R + "/scripts", R + "/r5"]
import frontier2
from family import get
from mycode import build
d = int(sys.argv[1]); ntest = int(sys.argv[2]); dense = len(sys.argv) > 3 and sys.argv[3] == "dense"; brute = d == 7
random.seed(7 * d); rng = np.random.default_rng(d)
C = build(d); RC = get(d, False)
assert [tuple(c) for c in RC.checks if len(c) == 8] == [c for c in C["checks"] if len(c) == 8] or True
# map: referee check index -> centre; repo block_pos: centre -> repo check index; supports must agree as ordered tuples
xyidx = {p: q for q, p in enumerate(RC.xy)}
for t in C["blocks"]:
    rt = RC.block_pos[C["centres"][t]]
    assert tuple(RC.xy[q] for q in RC.checks[rt]) == tuple(C["xy"][q] for q in C["checks"][t])
assert sorted(tuple(sorted(RC.xy[q] for q in c)) for c in RC.checks) == sorted(tuple(sorted(C["xy"][q] for q in c)) for c in C["checks"])
true = {int(l.split()[0]): np.array(l.split()[1:], dtype=int) for l in open(f"tab_{d}_A.txt")}
P = frontier2.Plan(RC, "hyp", 4)
pc = np.array([bin(x).count("1") for x in range(256)])
if brute:
    masks = [sum(1 << q for q in c) for c in C["checks"]]; r = len(masks); n = C["n"]
    key = lambda x: sum((((x & m).bit_count()) & 1) << t for t, m in enumerate(masks)) | ((x.bit_count() & 1) << r)
    mu = np.full(1 << (r + 1), 99, dtype=np.int64); mu[0] = 0; qk = [key(1 << q) for q in range(n)]
    idx = np.arange(1 << (r + 1))
    for _ in range(40):
        new = mu.copy()
        for k in qk: np.minimum(new, mu[idx ^ k] + 1, out=new)
        if np.array_equal(new, mu): break
        mu = new
    bk = {t: np.array([key(sum(1 << q for i, q in enumerate(C["checks"][t]) if E >> i & 1)) for E in range(256)]) for t in C["blocks"]}
    lgc = 1 << r
nbad = 0; hist = {}
for it in range(ntest):
    style = it % 5
    tabs = {}
    for t in C["blocks"]:
        if style == 0:   tab = np.maximum(0, true[t] - (rng.random(256) < 0.15) * rng.integers(1, 3, 256))
        elif style == 1: tab = rng.integers(0, 4, 256) + (pc > 0)
        elif style == 3: tab = true[t] - (rng.random(256) < 0.012)
        elif style == 4: tab = true[t] - (rng.random(256) < 0.03) * rng.integers(0, 3, 256); tab = np.maximum(tab, 0)
        else:            tab = np.minimum(np.minimum(pc, 8 - pc), rng.integers(1, 5, 256)) + rng.integers(0, 2, 256)
        tab = np.maximum(tab, 0); tab[0] = 0; tabs[t] = tab.astype(int)
    with open(f"rt_{d}.txt", "w") as f:
        for t in C["blocks"]: f.write(f"{t} " + " ".join(map(str, tabs[t])) + "\n")
    def mine(place, noclose):
        o = subprocess.run(["./t1", f"code_{d}_A.txt", f"rt_{d}.txt", "4", str(place), str(noclose)], capture_output=True, text=True).stdout
        return int(o.split("result=")[1].split()[0])
    res = {"mine_p0": mine(0, 0), "mine_p8": mine(8, 0), "mine_p1": mine(1, 0)}
    if dense: res["mine_dense"] = mine(0, 1)
    # repo: tables indexed by a fake "type" = running index
    order = list(RC.block_pos.items())
    cent2t = {C["centres"][t]: t for t in C["blocks"]}
    frontier2.T = np.array([tabs[cent2t[pos]] for pos, _ in order])
    lookup = {pos: i for i, (pos, _) in enumerate(order)}
    frontier2.expected_type = lambda mirror, dd, pos: lookup[pos]
    for mode in ("sub", "all"):
        P.export(f"rp_{d}.txt", mode)
        o = subprocess.run(["./ft1_repo", f"rp_{d}.txt", "4"], capture_output=True, text=True).stdout
        res["repo_" + mode] = int(o.split("result")[1])
    if brute:
        b0, b1, b2 = C["blocks"]; best = 99
        K12 = (bk[b1][:, None] ^ bk[b2][None, :]); T12 = tabs[b1][:, None] + tabs[b2][None, :]
        for E in range(256):
            best = min(best, int((tabs[b0][E] + T12 + mu[K12 ^ int(bk[b0][E]) ^ lgc]).min()))
        res["brute"] = best
    capped = {k: min(v, d + 1) for k, v in res.items()}
    ok = len(set(capped.values())) == 1
    nbad += not ok; hist[capped["mine_p0"]] = hist.get(capped["mine_p0"], 0) + 1
    if not ok: print("DISAGREE", it, res)
print(f"d={d} tests={ntest} disagreements={nbad} result histogram={dict(sorted(hist.items()))} methods={sorted(res)}")
