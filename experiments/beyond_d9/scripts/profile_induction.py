"""Base cases and step coverage for the Profile Theorem.

(1) Savings profiles s_d(F; b) of every block, both families (D and mirror), d = 5..dbase; type formula:
      D:      row l even -> T1 (interior) / T0 (last row);  row l odd -> T3 / T2
      mirror: row l even -> T3 / T2;                        row l odd -> T1 / T0
(2) Tripod property: for every block and pattern there is an optimal y (wt(y + e) = eta) with exactly one
    odd group on each of the three side rows (v_H = v_T = v_R = 1).
(3) Step coverage d -> d+2: for every block of the big patch, a strip giving the lower bound on savings
    (any preimage block of the right type) and one giving the upper bound (preimage block disjoint from r0,
    of the right type).  Reports the blocks for which the step is not available (= base cases).
"""
import sys, pickle, time
import numpy as np
from family import get
from decode import block_profile
from softdp import soft_min
from strips import Strip
from strip_structure import side_rows

T = np.load("T.npy")   # T0..T3
dbase = int(sys.argv[1]) if len(sys.argv) > 1 else 11
dstep = int(sys.argv[2]) if len(sys.argv) > 2 else 15

def expected_type(mirror, d, pos):
    L = (d - 3) // 2
    l = -(pos[0] + pos[1])
    even = (l % 2 == 0)
    last = (l == L - 1)
    g_like = even != mirror        # behaves like a G block of the D family
    return (0 if last else 1) if g_like else (2 if last else 3)

prof = {}
t0 = time.time()
for d in range(5, dbase + 3, 2):
    for mirror in (False, True):
        C = get(d, mirror)
        for pos, t in C.block_pos.items():
            s = (d - block_profile(C, t)).astype(np.int8)
            prof[(mirror, d, pos)] = s
            assert np.array_equal(s, T[expected_type(mirror, d, pos)]), (mirror, d, pos)
    print(f"(1) d={d}: all blocks of D_{d} and of its mirror have the predicted profile (type formula)  [{time.time()-t0:.0f}s]", flush=True)

for d in range(5, dbase + 1, 2):
    for mirror in (False, True):
        C = get(d, mirror)
        sides = side_rows(C, mirror)
        groups = [g for s in "HTR" for g in sides[s][1]]
        K = 64
        worst = 0
        for pos, t in C.block_pos.items():
            es = [C.embed(t, F) for F in range(256)]
            val, ys = soft_min(C, es, groups, K=K, return_argmin=True)
            eta = d - prof[(mirror, d, pos)].astype(np.int64)
            assert np.array_equal(val, K * eta + 3), (mirror, d, pos, (val - K * eta).tolist()[:10])
            # independent re-check of the returned minimisers
            for F, y in zip(range(256), ys):
                assert C.syndrome(y) == 0 and y.bit_count() % 2 == 1 and (y ^ es[F]).bit_count() == eta[F]
                for s in "HTR":
                    assert sum((sum(1 for q in g if y >> q & 1) & 1) for g in sides[s][1]) == 1
        print(f"(2) d={d} mirror={int(mirror)}: every block x pattern has an optimal logical with v_H = v_T = v_R = 1 "
              f"({len(C.block_pos)} blocks x 256, minimisers re-verified)  [{time.time()-t0:.0f}s]", flush=True)

print("(3) step coverage (big patch = D_{d+2} of the D family; the mirror family is the mirror image)")
for d in range(5, dstep - 1, 2):
    big = get(d + 2)
    need_base = []
    for pos, t in sorted(big.block_pos.items()):
        target = expected_type(False, d + 2, pos)
        lower = []; upper = []
        for side in "HTR":
            st = Strip(d, side, False)
            sm = st.small; smirror = (side != "H")
            img = {frozenset(st.phi[q] for q in sm.checks[tt]): pp for pp, tt in sm.block_pos.items()}
            key = frozenset(big.checks[t])
            if key in img:
                pp = img[key]
                # listed local order must be preserved by the embedding (translation)
                assert tuple(st.phi[q] for q in sm.checks[sm.block_pos[pp]]) == tuple(big.checks[t])
                if expected_type(smirror, d, pp) == target:
                    lower.append(side)
                    if not (set(big.checks[t]) & set(st.r0)):
                        upper.append(side)
        if not lower or not upper:
            need_base.append((pos, "".join(lower), "".join(upper)))
    print(f"    D_{d+2}: blocks not covered by the step from d={d}: {need_base if need_base else 'none'}")
