"""Structure of the d = 11 conditions (independent Python computation; needs PYTHONPATH = private tree).

 1. danger profiles eta_d(E; b) of every weight-8 block for d = 5, 7, 9 (PyOracle vs the repo's dense
    tables) and d = 11 (PyOracle vs kdp11 --profiles);
 2. block types (C22): relabellings sigma with eta_11(sigma F; b) - 6 = mu_type(F);
 3. oriented comparison with D9 and the pointwise minimum m_d(E) = min_b eta_d(E; b) - (d - 5);
 4. single-block conditions over the full 954 x 8! space at d = 11 (repo toll tables + these profiles);
 5. flag-window property (C24) of the valid placements.
"""
import gzip, itertools, json, subprocess, sys
import numpy as np
from gen488 import build, d11_rows, D9_ORDER
from pyoracle import PyOracle
from twoflag.codes import SUPPORTS, get_code
from twoflag.analysis.common import danger_profiles, PERMS, pattern_action
from twoflag.analysis.structure import find_relabelling, covers_both_ends, reference_profiles
from twoflag.schedule import all_placements
from twoflag.tables import base_kappa

out = {}
# ---- 1. profiles
prof = {}
for d in (5, 7, 9):
    n, rows = SUPPORTS[d]
    O = PyOracle(n, rows, d)
    code = get_code(d)
    ref = danger_profiles(d)
    prof[d] = [O.eta(row) for row in code.weight8]
    ok = all(np.array_equal(a, b) for a, b in zip(prof[d], ref))
    print(f"d={d}: PyOracle profiles == repo dense-table profiles for all {len(ref)} blocks: {ok}")
    assert ok
n11, rows11, names11 = d11_rows()
O11 = PyOracle(n11, rows11, 11)
w8 = [i for i, s in enumerate(rows11) if len(s) == 8]
prof[11] = [O11.eta(row) for row in w8]
txt = subprocess.run(["./kdp11", "--distance", "11", "--profiles"], capture_output=True, text=True).stdout
cpp = {}
for line in txt.split("\n"):
    a = line.split()
    if a and a[4] == "eta":
        cpp[int(a[3])] = np.array(a[5:], dtype=np.int16)
ok = all(np.array_equal(prof[11][i], cpp[row]) for i, row in enumerate(w8))
print(f"d=11: PyOracle profiles == kdp11 (C++) profiles for all {len(w8)} blocks (2560 values): {ok}")
assert ok
np.save("eta11.npy", np.array(prof[11]))
for d in (5, 7, 9, 11):
    hist = [dict(zip(*map(lambda x: x.tolist(), np.unique(p, return_counts=True)))) for p in prof[d]]
    print(f"d={d}: eta histograms per block:", hist)
out["eta_histograms_d11"] = {str(names11[row]): {int(k): int(v) for k, v in zip(*np.unique(p, return_counts=True))} for row, p in zip(w8, prof[11])}

# ---- 2. block types
refs = reference_profiles()
types = []
for row, p in zip(w8, prof[11]):
    t = None
    for name, ref in refs.items():
        s = find_relabelling(p - 6, ref)
        if s is not None:
            t = (name, s); break
    types.append(t)
    print(f"D11 block row {row} {names11[row]}: type {t}")
assert all(t is not None for t in types), "a D11 block matches neither reference profile"
out["block_types_d11"] = {str(names11[row]): {"row": row, "type": t[0], "sigma": list(t[1])} for row, t in zip(w8, types)}

# ---- 3. oriented comparison
def shifted(d):
    return [p - (d - 5) for p in prof[d]]
distinct = {}
for d in (5, 7, 9, 11):
    fs = {}
    code_rows = rows11 if d == 11 else SUPPORTS[d][1]
    blocks = [i for i, s in enumerate(code_rows) if len(s) == 8]
    for row, p in zip(blocks, shifted(d)):
        fs.setdefault(p.tobytes(), []).append(row)
    distinct[d] = fs
    print(f"d={d}: {len(fs)} distinct oriented profiles eta_d(.; b) - (d - 5); rows grouped: {list(fs.values())}")
ids = {}
for d in (5, 7, 9, 11):
    for k in distinct[d]:
        ids.setdefault(k, len(ids))
for d in (5, 7, 9, 11):
    print(f"d={d}: oriented profile ids {sorted(ids[k] for k in distinct[d])}  (rows: { {ids[k]: v for k, v in distinct[d].items()} })")
out["oriented_profile_ids"] = {str(d): {str(ids[k]): v for k, v in distinct[d].items()} for d in (5, 7, 9, 11)}
m = {d: np.min(np.array(shifted(d)), axis=0) for d in (5, 7, 9, 11)}
print("pointwise minimum m_d(E) = min_b eta_d(E;b) - (d-5):")
for a, b in ((5, 7), (7, 9), (9, 11)):
    print(f"  m_{b} == m_{a}: {np.array_equal(m[a], m[b])};  m_{b} <= m_{a} pointwise: {bool((m[b] <= m[a]).all())};  #E with m_{b} < m_{a}: {int((m[b] < m[a]).sum())}")
out["m11_equals_m9"] = bool(np.array_equal(m[9], m[11]))
# lifting eta_11(E; b) <= eta_9(E; b) + 2 on the six common octagons (same faces oct(a, b), a + b <= 2)
rows9 = SUPPORTS[9][1]
_, r9, _ = build(9); _, r11, _ = build(11)
lift = []
for name in D9_ORDER:
    if name[0] != "oct":
        continue
    i9 = rows9.index(r9[name]); i11 = rows11.index(r11[name])
    p9 = prof[9][[i for i, s in enumerate(rows9) if len(s) == 8].index(i9)]
    p11 = prof[11][w8.index(i11)]
    lift.append((name, i9, i11, bool((p11 <= p9 + 2).all()), int((p11 == p9 + 2).sum())))
    print(f"lifting {name}: D9 row {i9} -> D11 row {i11}: eta_11 <= eta_9 + 2 for all E: {lift[-1][3]}; equality for {lift[-1][4]} of 256")
out["lifting_9_to_11"] = [{"face": str(a), "row9": b, "row11": c, "holds": d_, "equalities": e} for a, b, c, d_, e in lift]

# ---- 4. single-block conditions over the full space
P = all_placements()
perms = PERMS.astype(np.int64)
PM = np.zeros((len(perms), 256), dtype=np.int64)   # PM[i, T] = local pattern of time pattern T under perm i
for g in range(8):
    PM |= ((np.arange(256)[None, :] >> g) & 1) << perms[:, g:g + 1]
groups = {}
for pid, s in enumerate(P):
    groups.setdefault(base_kappa(s, 13).astype(np.int16).tobytes(), []).append(pid)
MP = [np.minimum(p, 11)[PM].astype(np.int16) for p in prof[11]]
passing = set(); hist = {}
for key, pids in groups.items():
    B = np.frombuffer(key, dtype=np.int16)
    bound = np.full(len(perms), 11, dtype=np.int16)
    for M in MP:
        np.minimum(bound, (M + B[None, :]).min(axis=1), out=bound)
    u, c = np.unique(bound, return_counts=True)
    for a, b in zip(u.tolist(), c.tolist()):
        hist[a] = hist.get(a, 0) + b * len(pids)
    for i in np.flatnonzero(bound >= 11):
        for pid in pids:
            passing.add(P[pid] + " " + "".join(map(str, perms[i])))
print("D11 single-block minimum histogram over 954 x 8! (Python):", dict(sorted(hist.items())))
v9 = set(gzip.open("../tree/certify/results/d9_valid.txt.gz", "rt").read().split("\n")) - {""}
print(f"D11 single-block-passing schedules: {len(passing)}; equal to the certified D9-valid list: {passing == v9}")
out["single_block_histogram_d11"] = {int(k): int(v) for k, v in sorted(hist.items())}
out["single_block_passing_d11"] = len(passing)
out["single_block_passing_equals_V9"] = passing == v9

# ---- 5. flag windows
used = sorted({l.split()[0] for l in v9})
print(f"placements with a D11-valid order: {len(used)}; all have a flag window starting in gap 0-1 and one ending in gap 7-8: {all(covers_both_ends(p) for p in used)}")
out["valid_placements"] = len(used); out["c24_holds"] = all(covers_both_ends(p) for p in used)
json.dump(out, open("structure11.json", "w"), indent=1)
