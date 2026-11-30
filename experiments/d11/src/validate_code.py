"""Independent validation of the D11 4.8.8 code (pure Python + numpy, no repo code except for comparison).

Checks: commutation (even overlaps), even weights, n odd, rank 35 -> k = 1, and distance >= 11 by a
complete meet-in-the-middle: syndromes of all qubit subsets of size <= 5; an odd-weight zero-syndrome
vector of weight <= 9 would split into an odd-size and an even-size subset (sizes <= 5 and <= 4) with
equal syndromes.  The upper bound distance <= 11 is an explicit weight-11 logical (found by the
C++ enumeration, re-verified here).
"""
import sys, json
import numpy as np
from gen488 import d11_rows, build

n, rows, order = d11_rows()
r = len(rows)
masks = [sum(1 << q for q in s) for s in rows]
assert n == 71 and r == 35
assert all(len(s) in (4, 8) and len(set(s)) == len(s) and all(0 <= q < n for q in s) for s in rows)
commute = all((a & b).bit_count() % 2 == 0 for a in masks for b in masks)
def rank(v):
    v = list(v); rk = 0
    for bit in range(n):
        p = next((x for x in v if x >> bit & 1), None)
        if p is None: continue
        v.remove(p); rk += 1
        v = [x ^ p if x >> bit & 1 else x for x in v]
    return rk
rk = rank(masks)
print(json.dumps({"n": n, "rows": r, "weight8": sum(len(s) == 8 for s in rows), "weight4": sum(len(s) == 4 for s in rows),
                  "commute": commute, "even_weights": all(len(s) % 2 == 0 for s in rows), "n_odd": n % 2 == 1,
                  "rank": rk, "k": n - 2 * rk}))
assert commute and rk == 35 and n - 2 * rk == 1
# qubit degrees and the face structure
deg = [sum(q in s for s in rows) for q in range(n)]
print("qubit degree histogram (number of faces per qubit):", {k: deg.count(k) for k in sorted(set(deg))})
# every qubit lies on <= 3 faces; face-colourability: squares / octagons by parity
# --- MITM lower bound d >= 11
syn1 = np.zeros(n, dtype=np.uint64)
for i, s in enumerate(rows):
    for q in s:
        syn1[q] |= np.uint64(1 << i)
levels = [(np.zeros(1, dtype=np.uint64), np.full(1, -1, dtype=np.int64))]
for k in range(1, 6):
    ps, pl = levels[-1]
    outs, outl = [], []
    for q in range(n):
        m = pl < q
        outs.append(ps[m] ^ syn1[q]); outl.append(np.full(int(m.sum()), q, dtype=np.int64))
    levels.append((np.concatenate(outs), np.concatenate(outl)))
sizes = [len(l[0]) for l in levels]
print("subsets of size 0..5:", sizes, "total", sum(sizes))
from math import comb
assert sizes == [comb(n, k) for k in range(6)]
even = np.unique(np.concatenate([levels[k][0] for k in (0, 2, 4)]))
odd = np.unique(np.concatenate([levels[k][0] for k in (1, 3, 5)]))
common = np.intersect1d(even, odd)
print("distinct syndromes: even-size sets", len(even), "odd-size sets", len(odd), "common", len(common))
assert len(common) == 0
print("=> no odd-weight zero-syndrome vector of weight <= 9: distance >= 11")
# also: number of distinct syndromes of weight <= 5 sets (coset leaders of weight <= 5)
allsyn = np.unique(np.concatenate([l[0] for l in levels]))
print("distinct syndromes of all sets of size <= 5:", len(allsyn), "of", sum(sizes), "sets")
if len(sys.argv) > 1:
    x = [int(t) for t in sys.argv[1].split(",")]
    xm = sum(1 << q for q in x)
    assert len(set(x)) == len(x) == 11 and all((xm & m).bit_count() % 2 == 0 for m in masks)
    print("explicit logical of weight 11 verified (zero syndrome, odd weight):", x, "=> distance <= 11")
