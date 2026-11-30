"""Finite criterion vs the certified lists, and the structure of the gap V7 \\ V9.

For every schedule S = (pi, P) of the 954 x 8! space, with kappa_S from the repo (uncapped):
   C5:  kappa_S >= T0                  (D5 single-block conditions)
   C7:  kappa_S >= max(T1, T2)         (D7)
   C9:  kappa_S >= max(T1, T3)         (D_d for every d >= 9, by the Profile Theorem)
   C7m: kappa_S >= max(T3, T0)         (mirror patch of D7)
T0..T3 are the savings profiles from the independent frontier DP (T.npy).
"""
import gzip, sys, time
import numpy as np
from pathlib import Path
from twoflag.analysis.common import base_tables, local_to_time_all, PERMS, perm_rank, N_PERMS
from twoflag.schedule import all_placements

T = np.load("T.npy").astype(np.int16)
req = {"C5": T[0], "C7": np.maximum(T[1], T[2]), "C9": np.maximum(T[1], T[3]), "C7m": np.maximum(T[3], T[0]),
       "T0": T[0], "T1": T[1], "T2": T[2], "T3": T[3]}
tabs = base_tables(13).astype(np.int16)          # (954, 256) over time patterns
l2t = local_to_time_all().astype(np.intp)        # (40320, 256): local pattern -> time pattern
pl = all_placements()
t0 = time.time()
ok = {k: np.zeros((954, N_PERMS), dtype=bool) for k in req}
for p in range(954):
    loc = tabs[p][l2t]                           # (40320, 256) kappa_S over local patterns
    for k, r in req.items():
        ok[k][p] = (loc >= r[None, :]).all(axis=1)
print(f"sweep done in {time.time()-t0:.0f}s")
for k in ("C5", "C7", "C9", "C7m"):
    print(f"  #schedules with {k}: {int(ok[k].sum())}")

def load(path):
    V = np.zeros((954, N_PERMS), dtype=bool)
    pid = {s: i for i, s in enumerate(pl)}
    rows = gzip.decompress(Path(path).read_bytes()).decode().split()
    P = np.array([pid[s] for s in rows[0::2]])
    pis = np.frombuffer("".join(rows[1::2]).encode(), dtype=np.uint8).reshape(-1, 8) - ord("0")
    V[P, perm_rank(pis)] = True
    return V
root = Path(sys.argv[1])
V = {d: load(root / f"certify/results/d{d}_valid.txt.gz") for d in (5, 7, 9)}
print("certified list sizes:", {d: int(V[d].sum()) for d in V})
print("C5 == certified V5:", bool(np.array_equal(ok["C5"], V[5])))
print("C7 == certified V7:", bool(np.array_equal(ok["C7"], V[7])))
print("C9 == certified V9:", bool(np.array_equal(ok["C9"], V[9])))
# mirror action rho: (pi, P) -> (rho o pi, P), rho = (01)(23)(45)(67)
rho = np.array([1, 0, 3, 2, 5, 4, 7, 6])
rr = perm_rank(rho[PERMS.astype(np.int64)])        # rank of rho o pi for every pi
def mirror(M):
    out = np.zeros_like(M); out[:, rr] = M; return out      # out[P, rank(rho o pi)] = M[P, rank(pi)]
print("rho V7 == {C7m}:", bool(np.array_equal(mirror(V[7]), ok["C7m"])), " |rho V7| =", int(mirror(V[7]).sum()))
print("V9 == V7 ∩ rho V7:", bool(np.array_equal(V[9], V[7] & mirror(V[7]))))
print("rho V9 == V9:", bool(np.array_equal(mirror(V[9]), V[9])), "  rho V7 == V7:", bool(np.array_equal(mirror(V[7]), V[7])),
      "  rho V5 == V5:", bool(np.array_equal(mirror(V[5]), V[5])))
print("|V5 ∩ rho V5| =", int((V[5] & mirror(V[5])).sum()), " |V7 ∩ rho V7| =", int((V[7] & mirror(V[7])).sum()))
# the gap
gap = V[7] & ~V[9]
print("gap |V7 \\ V9| =", int(gap.sum()))
diffE = np.flatnonzero(req["C9"] > req["C7"])
print("patterns E with max(T1,T3)(E) > max(T1,T2)(E):", [(int(E), format(int(E), "08b")[::-1], int(req["C7"][E]), int(req["C9"][E])) for E in diffE],
      " (bit string lists local indices 0..7)")
gp, gr = np.nonzero(gap)
fail_counts = {}
viol_sets = {}
for p in np.unique(gp):
    loc = tabs[p][l2t[gr[gp == p]]]
    bad = loc < req["C9"][None, :]
    for row in bad:
        key = tuple(int(E) for E in np.flatnonzero(row))
        viol_sets[key] = viol_sets.get(key, 0) + 1
    assert bad.any(axis=1).all()
print("violated C9 conditions among the gap schedules (set of violated patterns -> #schedules):")
for k, v in sorted(viol_sets.items(), key=lambda kv: -kv[1]):
    print("   ", [format(E, "08b")[::-1] for E in k], v)
# kappa values on the four patterns for gap schedules
vals = {}
for p in np.unique(gp):
    loc = tabs[p][l2t[gr[gp == p]]]
    for row in loc[:, diffE]:
        key = tuple(int(x) for x in row); vals[key] = vals.get(key, 0) + 1
print("kappa on those patterns over the gap (tuple -> count):", vals)
vals9 = {}
g9p, g9r = np.nonzero(V[9])
for p in np.unique(g9p):
    loc = tabs[p][l2t[g9r[g9p == p]]]
    for row in loc[:, diffE]:
        key = tuple(int(x) for x in row); vals9[key] = vals9.get(key, 0) + 1
print("kappa on those patterns over V9 (tuple -> count):", vals9)
print("placements used: gap", len(np.unique(gp)), " V9", len(np.unique(g9p)), " V7", len(np.unique(np.nonzero(V[7])[0])))
print("distinct pi: gap", len(np.unique(gr)), " V9", len(np.unique(g9r)), " V7", len(np.unique(np.nonzero(V[7])[1])))
