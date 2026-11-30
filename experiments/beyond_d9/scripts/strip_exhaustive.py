"""Strip Theorem, exhaustive check: for EVERY nontrivial logical y' of the big code (all odd kernel vectors),
 (i)  R(y') := y'|_A + sum_k Sigma_k(y') 1_{G_k}  (Sigma_k = u_i + w_i for a column i of the run U_k)
      is well defined (the column sum is the same for all columns of a run), lies in L(small), and
      agrees with y' on A minus r0;
 (ii) wt(y') - wt(R y') >= 2 v(R y'),  v = number of straddling faces with odd overlap;
 (iii) v(R y') is odd;
and for every logical y of the small code (all odd kernel vectors): lift(y) = y + one full column per
violated straddling face (a non-end column) lies in L(big), has weight wt(y) + 2 v(y), R(lift y) = y.
Big codes: d+2 = 5, 7, 9 (2^8, 2^15, 2^24 logicals), strips H, T, R, both families.
"""
import sys, time
import numpy as np
from family import get
from strips import Strip
from twoflag.codes import gf2_nullspace

def all_odd_kernel(C):
    ker = gf2_nullspace(list(C.masks), C.n)
    span = np.zeros(1, dtype=np.uint64)
    for v in ker:
        span = np.concatenate([span, span ^ np.uint64(v)])
    w = np.bitwise_count(span)
    return span[(w & 1) == 1]

def ladder(st):
    """columns as (u, w) pairs in ladder order, runs (list of column index lists), groups (masks)"""
    B = st.big; A = set(st.A); N = set(st.new)
    strad = st.straddle
    U = [[q for q in B.checks[t] if q in N] for t in strad]
    G = [[q for q in B.checks[t] if q in A] for t in strad]
    u_set = set(q for u in U for q in u)
    plaq = []
    for t in st.extra:
        if not (set(B.checks[t]) & A): plaq.append(set(B.checks[t]))
    for t in st.cut_small:
        plaq.append(set(q for q in B.checks[st.face_of[t]] if q in N))
    cnt = {q: sum(q in p for p in plaq) for q in N}
    col = {}
    for i, p in enumerate(plaq):
        for j, p2 in enumerate(plaq):
            if i < j and p & p2:
                c = p & p2
                (u,) = c & u_set; (w,) = c - u_set
                col[u] = w
        e = [q for q in p if cnt[q] == 1]
        if e:
            (u,) = [q for q in e if q in u_set]; (w,) = [q for q in e if q not in u_set]
            col[u] = w
    end_us = [u for u in col if cnt[u] == 1]
    return U, G, col, end_us

def run(dbig, side, bm):
    st = Strip(dbig - 2, side, bm)
    B = st.big
    U, G, col, end_us = ladder(st)
    Y = all_odd_kernel(B)
    one = np.uint64(1)
    maskA = np.uint64(st.maskA)
    y = Y & maskA
    for Uk, Gk in zip(U, G):
        sig = None
        for u in Uk:
            s = ((Y >> np.uint64(u)) ^ (Y >> np.uint64(col[u]))) & one
            if sig is None: sig = s
            else: assert np.array_equal(sig, s), "column sums differ inside a run"
        gm = np.uint64(sum(1 << q for q in Gk))
        y ^= sig * gm
    # (i) y in L(small), agrees with Y on A minus r0
    assert np.all(((y ^ Y) & maskA & ~np.uint64(st.mask_r0)) == 0)
    assert np.all((np.bitwise_count(y) & 1) == 1)
    for m in st.small_masks_big:
        assert np.all((np.bitwise_count(y & np.uint64(m)) & 1) == 0)
    v = np.zeros(len(Y), dtype=np.int64)
    for m in st.straddle_masks:
        v += (np.bitwise_count(y & np.uint64(m)) & 1).astype(np.int64)
    gap = np.bitwise_count(Y).astype(np.int64) - np.bitwise_count(y).astype(np.int64) - 2 * v
    assert gap.min() >= 0 and np.all(v % 2 == 1)
    # lifting: all logicals of the small code (in big numbering) = the distinct y
    ys = np.unique(y)
    n_small = 1 << ((st.small.n - 1) // 2)
    assert len(ys) == n_small, (len(ys), n_small)     # R is onto L(small)
    lift = ys.copy()
    vs = np.zeros(len(ys), dtype=np.int64)
    for Uk, Gk, m in zip(U, G, st.straddle_masks):
        odd = (np.bitwise_count(ys & np.uint64(m)) & 1).astype(np.uint64)
        u = [q for q in Uk if q not in end_us][0]
        lift ^= odd * np.uint64((1 << u) | (1 << col[u]))
        vs += odd.astype(np.int64)
    assert np.all((np.bitwise_count(lift) & 1) == 1)
    for m in B.masks:
        assert np.all((np.bitwise_count(lift & np.uint64(m)) & 1) == 0)
    assert np.array_equal(np.bitwise_count(lift).astype(np.int64), np.bitwise_count(ys).astype(np.int64) + 2 * vs)
    return len(Y), int((gap == 0).sum()), int(gap.max()), {int(a): int(b) for a, b in zip(*np.unique(v, return_counts=True))}, len(ys)

if __name__ == "__main__":
    dmaxbig = int(sys.argv[1]) if len(sys.argv) > 1 else 9
    for dbig in range(5, dmaxbig + 1, 2):
        for side in "HTR":
            for bm in (False, True):
                t0 = time.time()
                nY, neq, gmax, vh, ns = run(dbig, side, bm)
                print(f"D{dbig-2} in D{dbig}, strip {side}, mirror={int(bm)}: all {nY} logicals y': R y' in L(small), "
                      f"wt(y')-wt(Ry')-2v(Ry') >= 0 (min 0 attained {neq}x, max {gmax}); v odd, histogram {vh}; "
                      f"lift checked on all {ns} logicals of the small code  [{time.time()-t0:.1f}s]", flush=True)
    print("STRIP THEOREM: EXHAUSTIVE CHECKS PASSED")
