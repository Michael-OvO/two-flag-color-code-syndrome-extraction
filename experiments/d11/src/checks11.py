"""Small exact checks for the report (Python, PyOracle; PYTHONPATH = private tree).
 (a) Lemma w4 at D11, numerically: mu_11(key_j(E)) <= min(|E|, 4 - |E|) <= kappa_4(E) for all 25 x 15 pairs.
 (b) kdp11 (C++) profiles at d = 5, 7, 9 == repo dense-table profiles.
 (c) eta_11(0; b) = eta_11(1^8; b) = 11 and eta is complement-invariant.
 (d) the two valid random schedules etc. are not needed here.
"""
import subprocess, itertools
import numpy as np
from gen488 import d11_rows
from pyoracle import PyOracle
from twoflag.analysis.common import danger_profiles
from twoflag.codes import get_code

n, rows, names = d11_rows()
O = PyOracle(n, rows, 11)
# kappa_4 of the gadget d0 F d1 d2 F d3 from its six location columns (suffix sums)
ev = [("d", 0), ("f", 0), ("d", 1), ("d", 2), ("f", 0), ("d", 3)]
cols = []
for p in range(6):
    dm = fm = 0
    for kind, t in ev[p:]:
        if kind == "d": dm ^= 1 << t
        else: fm ^= 1
    cols.append((dm, fm))
k4 = [99] * 16
for Y in range(64):
    dm = fm = 0
    for p in range(6):
        if Y >> p & 1: dm ^= cols[p][0]; fm ^= cols[p][1]
    k4[dm] = min(k4[dm], bin(Y).count("1") + fm)
print("kappa_4 (E = 0..15, bit i = d_i):", k4)
assert k4 == [0, 2, 2, 3, 2, 4, 2, 2, 1, 3, 3, 3, 2, 3, 1, 1]
bad = 0; cnt = 0
for j, s in enumerate(rows):
    if len(s) != 4: continue
    bk = O.block_keys(j)
    for E in range(1, 16):
        w = bin(E).count("1"); mu = O.mu(int(bk[E])); cnt += 1
        if not (mu <= min(w, 4 - w) <= k4[E]): bad += 1
print(f"(a) Lemma w4 inequalities at D11: {cnt} pairs checked, {bad} violations")
assert bad == 0 and cnt == 375
for d in (5, 7, 9):
    txt = subprocess.run(["./kdp11", "--distance", str(d), "--profiles"], capture_output=True, text=True).stdout
    cpp = [np.array(l.split()[5:], dtype=np.int16) for l in txt.split("\n") if l.split()[4:5] == ["eta"]]
    ok = all(np.array_equal(a, b) for a, b in zip(cpp, danger_profiles(d)))
    print(f"(b) d={d}: kdp11 profiles == repo dense-table profiles ({len(cpp)} blocks): {ok}"); assert ok
eta = np.load("eta11.npy")
print("(c) eta_11(0;b) and eta_11(1^8;b):", eta[:, 0].tolist(), eta[:, 255].tolist(),
      "; complement-invariant:", bool((eta == eta[:, ::-1]).all()))
# (d) the reflection rho = (1,0,3,2,5,4,7,6) of the octagon maps the valid set to itself: (P, pi) -> (P, rho o pi)
rho = (1, 0, 3, 2, 5, 4, 7, 6)
v9 = [l.split() for l in open("v9.txt")]
S = {(a, b) for a, b in v9}
print("(d) V9 (= V11) is invariant under pi -> rho o pi:", all((a, "".join(str(rho[int(x)]) for x in b)) in S for a, b in v9))
