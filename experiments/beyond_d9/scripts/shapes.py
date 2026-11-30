"""Closed form of the four savings profiles and of the finite criterion.

Y0 = { 4-subsets of A } ∪ { complements },  A = {0,1,2,4,6} (five consecutive vertices N+,E+,E-,S+,S- of the octagon)
T0(E) = max_{Y in Y0} (2|Y ∩ E| - |E|);  T1 = max(T0, T0 o tau), tau = (6 7);  T2 = T0 o rho, T3 = T1 o rho, rho = (01)(23)(45)(67).
Consequently  [kappa >= T on all E]  <=>  [hat kappa(Y) >= 4 for all Y in the shape set], where
hat kappa(Y) = min_E kappa(E) + |E + Y| (data-closed table)."""
import itertools, numpy as np
T = np.load("T.npy").astype(np.int64)
pc = np.array([bin(x).count("1") for x in range(256)])
E = np.arange(256)
def mask(s): return sum(1 << i for i in s)
def perm_apply(sigma, X): return sum(1 << sigma[i] for i in range(8) if X >> i & 1)
A = (0, 1, 2, 4, 6)
Y0 = sorted({mask(c) for c in itertools.combinations(A, 4)} | {255 - mask(c) for c in itertools.combinations(A, 4)})
tau = (0, 1, 2, 3, 4, 5, 7, 6); rho = (1, 0, 3, 2, 5, 4, 7, 6)
Y = {0: Y0, 1: sorted(set(Y0) | {perm_apply(tau, y) for y in Y0})}
Y[2] = sorted({perm_apply(rho, y) for y in Y[0]}); Y[3] = sorted({perm_apply(rho, y) for y in Y[1]})
for ty in range(4):
    f = np.max(np.stack([2 * pc[E & y] - pc[E] for y in Y[ty]]), axis=0)
    assert np.array_equal(f, T[ty]), ty
    assert sorted(int(x) for x in np.flatnonzero((T[ty] == 4) & (pc == 4))) == Y[ty]
    print(f"T{ty}(E) = max over {len(Y[ty])} shapes Y of 2|Y∩E|-|E|: verified for all 256 patterns; the shapes are exactly the patterns with savings 4")
S5 = set(Y[0]); S7 = set(Y[1]) | set(Y[2]); S9 = set(Y[1]) | set(Y[3])
print("shape sets: d=5:", len(S5), " d=7:", len(S7), " d>=9:", len(S9), "  S5 ⊂ S7 ⊂ S9:", S5 <= S7 <= S9)
print("new at d=7:", sorted([i for i in range(8) if y >> i & 1] for y in S7 - S5))
print("new at d>=9:", sorted([i for i in range(8) if y >> i & 1] for y in S9 - S7))
print("all 28 shapes (d >= 9), complement pairs:")
seen = set()
names = {0: "E+", 2: "E-", 1: "N+", 3: "N-", 5: "W+", 7: "W-", 4: "S+", 6: "S-"}
for y in sorted(S9):
    if y in seen: continue
    seen |= {y, 255 - y}
    tag = "d5" if y in S5 else ("d7" if y in S7 else "d9")
    print("   ", [i for i in range(8) if y >> i & 1], "|", [i for i in range(8) if (255 - y) >> i & 1], " first needed at", tag)
np.save("shapes9.npy", np.array(sorted(S9))); np.save("shapes7.npy", np.array(sorted(S7))); np.save("shapes5.npy", np.array(sorted(S5)))
# equivalence with the data-closed table, checked on every schedule table
import sys
from twoflag.analysis.common import base_tables, local_to_time_all, closed_table
tabs = base_tables(13).astype(np.int16)
l2t = local_to_time_all().astype(np.intp)
req = {5: T[0], 7: np.maximum(T[1], T[2]), 9: np.maximum(T[1], T[3])}
shapes = {5: sorted(S5), 7: sorted(S7), 9: sorted(S9)}
tot = {5: 0, 7: 0, 9: 0}
for p in range(954):
    loc = tabs[p][l2t]                       # (40320, 256)
    # hat kappa(Y) = min_E kappa(E) + |E + Y|
    for d in (5, 7, 9):
        a = (loc >= req[d][None, :]).all(axis=1)
        hk = np.stack([(loc + pc[E ^ y][None, :]).min(axis=1) for y in shapes[d]], axis=1)
        b = (hk >= 4).all(axis=1)
        assert np.array_equal(a, b), (p, d)
        tot[d] += int(b.sum())
print("on all 954 x 8! schedule tables: [kappa >= required] <=> [hat kappa(Y) >= 4 for all shapes]; counts", tot)
