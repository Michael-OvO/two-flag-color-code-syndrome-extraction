"""Deficiency inequality (DEF): for every logical y,   sum_b delta_b(y ∩ oct_b) <= wt(y) - d,
where delta_type(X) = max_E [ 2|X ∩ E| - |E| - T_type(E) ]  (>= 0, = 0 for E = 0).
Exhaustive over all logicals of D5, D7, D9."""
import numpy as np, sys
from family import get
from strip_exhaustive import all_odd_kernel
from profile_induction_types import expected_type
T = np.load("T.npy").astype(np.int64)
E = np.arange(256)
pc = np.array([bin(x).count("1") for x in range(256)])
delta = np.zeros((4, 256), dtype=np.int64)
for ty in range(4):
    for X in range(256):
        delta[ty, X] = (2 * pc[X & E] - pc[E] - T[ty]).max()
print("delta tables: histograms", [{int(a): int(b) for a, b in zip(*np.unique(delta[ty], return_counts=True))} for ty in range(4)])
np.save("delta.npy", delta)
for d in (5, 7, 9):
    C = get(d)
    Y = all_odd_kernel(C)
    tot = np.zeros(len(Y), dtype=np.int64)
    for pos, t in C.block_pos.items():
        X = np.zeros(len(Y), dtype=np.int64)
        for k, q in enumerate(C.checks[t]):
            X |= ((Y >> np.uint64(q)) & np.uint64(1)).astype(np.int64) << k
        tot += delta[expected_type(False, d, pos)][X]
    x = np.bitwise_count(Y).astype(np.int64) - d
    slack = x - tot
    print(f"d={d}: all {len(Y)} logicals: min over y of (wt(y) - d) - sum_b delta_b(y) = {int(slack.min())};  #violations = {int((slack < 0).sum())}; "
          f"#tight = {int((slack == 0).sum())}; min-weight logicals with total deficiency 0: {int(((x == 0) & (tot == 0)).sum())} of {int((x == 0).sum())}")
    if (slack < 0).any():
        i = int(np.argmin(slack)); print("   worst y:", bin(int(Y[i])), "x =", int(x[i]), "sum delta =", int(tot[i]))
