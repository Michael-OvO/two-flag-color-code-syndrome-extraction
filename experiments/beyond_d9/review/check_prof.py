import sys, itertools
import numpy as np
from mycode import build
def load(d, o="A"):
    return {int(l.split()[0]): np.array(l.split()[1:], dtype=int) for l in open(f"tab_{d}_{o}.txt")}
# closed forms, re-derived from README sec. 3 text
pc = lambda x: bin(x).count("1")
def Tclosed():
    full = frozenset(range(8)); A0 = [0, 1, 2, 4, 6]
    Y0 = [frozenset(c) for c in itertools.combinations(A0, 4)]; Y0 = Y0 + [full - y for y in Y0]
    tau = lambda y: frozenset({6: 7, 7: 6}.get(i, i) for i in y)
    rho = lambda y: frozenset(i ^ 1 for i in y)
    Y1 = list(set(Y0) | {tau(y) for y in Y0})
    fam = [Y0, Y1, [rho(y) for y in Y0], [rho(y) for y in Y1]]
    m = lambda y: sum(1 << i for i in y)
    return [np.array([max(2 * pc(E & m(y)) - pc(E) for y in Y) for E in range(256)]) for Y in fam], [len(set(Y)) for Y in fam]
T, sizes = Tclosed(); print("family sizes", sizes, "hist", [dict(zip(*np.unique(t, return_counts=True))) for t in T])
def brute(C):
    n = C["n"]; masks = [sum(1 << q for q in c) for c in C["checks"]]
    piv = {}
    for v in masks:
        while v:
            h = v.bit_length() - 1
            if h in piv: v ^= piv[h]
            else: piv[h] = v; break
    hs = sorted(piv)
    for h in hs:
        for h2 in hs:
            if h2 != h and piv[h2] >> h & 1: piv[h2] ^= piv[h]
    ker = []
    for fq in [q for q in range(n) if q not in piv]:
        v = 1 << fq
        for h in hs:
            if piv[h] >> fq & 1: v |= 1 << h
        ker.append(v)
    assert all((v & m).bit_count() % 2 == 0 for v in ker for m in masks)
    span = np.zeros(1, dtype=np.uint64)
    for v in ker: span = np.concatenate([span, span ^ np.uint64(v)])
    odd = span[(np.bitwise_count(span) & 1) == 1]
    res = {}
    for t in C["blocks"]:
        qs = C["checks"][t]; bm = np.uint64(sum(1 << q for q in qs))
        loc = np.zeros(len(odd), dtype=np.int64)
        for k, q in enumerate(qs): loc |= ((odd >> np.uint64(q)) & np.uint64(1)).astype(np.int64) << k
        outw = np.bitwise_count(odd & ~bm).astype(np.int64)
        g = np.full(256, 10**6); np.minimum.at(g, loc, outw)
        res[t] = np.array([min(g[r] + pc(r ^ E) for r in range(256)) for E in range(256)])
    return res
for d in (5, 7, 9):
    C = build(d); tab = load(d); bf = brute(C)
    print("brute force d", d, all(np.array_equal(C["d"] - bf[t], tab[t]) for t in C["blocks"]))
tot = 0
for d in range(5, 35, 2):
    C = build(d); tab = load(d); L = C["L"]; bad = 0; types = {}
    assert sorted(tab) == sorted(C["blocks"])
    for t in C["blocks"]:
        i, j = C["centres"][t]; row = -(i + j)
        k = (0 if row == L - 1 else 1) if row % 2 == 0 else (2 if row == L - 1 else 3)
        match = [m for m in range(4) if np.array_equal(tab[t], T[m])]
        if match != [k]: bad += 1; print("  MISMATCH", d, (i, j), "expected", k, "matches", match)
        types[k] = types.get(k, 0) + 1
        assert np.array_equal(tab[t], tab[t][np.arange(256) ^ 255])      # stabiliser symmetry
        assert all(tab[t][E] <= min(pc(E), 8 - pc(E)) for E in range(256)) and tab[t].min() >= 0
    tot += len(C["blocks"])
    print(f"d={d} blocks={len(C['blocks'])} mismatches vs closed form + row rule: {bad}  types {dict(sorted(types.items()))}")
print("total blocks", tot)
# compare referee T with the repo's T (phi.make_T) and repo expected_type
sys.path[:0] = ["../../scripts", "../../r5"]
import phi, profile_induction_types as pit
print("repo phi.T equals referee closed form:", np.array_equal(np.array(T), phi.T))
ok = True
for d in range(5, 35, 2):
    C = build(d); L = C["L"]
    for t in C["blocks"]:
        i, j = C["centres"][t]; row = -(i + j)
        k = (0 if row == L - 1 else 1) if row % 2 == 0 else (2 if row == L - 1 else 3)
        ok &= (pit.expected_type(False, d, (i, j)) == k)
print("repo expected_type equals referee row rule on all blocks d<=33:", ok)
