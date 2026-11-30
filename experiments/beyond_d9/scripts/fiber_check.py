"""Exact fibre formula (corollary of the Strip Theorem), checked against dense coset tables.

For e supported on A (the image of the small patch):
   eta_big(e) = min over y in L(small) of  wt((y+e) restricted to A minus r0) + sum_k c_k(y|G_k ; e|G_k),
   c_k(rho ; eps) = min( wt(rho + eps) + 2 [wt(rho) odd] ,  wt(rho + eps + 1_{G_k}) + |U_k| ).
In particular for e disjoint from r0:  eta_big(e) = min_y [ wt(y + e) + 2 v(y) ].
Also: lifting-defect statistics for all tuples on the three blocks of D7 (strip H into D9, strips T, R into the mirror of D9).
"""
import sys, time, numpy as np
from family import get
from strips import Strip
from strip_exhaustive import all_odd_kernel, ladder

def mu_table_code(C, cap):
    size = 1 << (C.r + 1)
    dist = np.full(size, cap, dtype=np.uint8); dist[0] = 0
    gens = [C.syndrome(1 << q) | (1 << C.r) for q in range(C.n)]
    frontier = np.array([0], dtype=np.int64)
    for level in range(1, cap):
        nxt = []
        for g in gens:
            idx = frontier ^ g
            sel = idx[dist[idx] > level]
            dist[sel] = level; nxt.append(sel)
        frontier = np.unique(np.concatenate(nxt))
        if frontier.size == 0: break
    return dist

def keyvec(C):
    return np.array([C.syndrome(1 << q) | (1 << C.r) for q in range(C.n)], dtype=np.int64)

def keys_of(C, es):
    kv = keyvec(C); out = np.zeros(len(es), dtype=np.int64)
    for q in range(C.n):
        out ^= np.where((es >> np.uint64(q)) & np.uint64(1), kv[q], 0)
    return out

def fibre_rhs(st, es, Ysmall):
    """min over y in L(small) (big numbering, array Ysmall) of the fibre formula, for patterns es (subset of A)."""
    U, G, col, end_us = ladder(st)
    r0m = np.uint64(st.mask_r0)
    out = np.full(len(es), 999, dtype=np.int64)
    for i0 in range(0, len(es), 256):
        e = es[i0:i0 + 256][:, None]
        z = e ^ Ysmall[None, :]
        val = np.bitwise_count(z & ~r0m).astype(np.int64)
        for Uk, Gk in zip(U, G):
            gm = np.uint64(sum(1 << q for q in Gk))
            rho_odd = (np.bitwise_count(Ysmall & gm) & 1).astype(np.int64)[None, :]
            a = np.bitwise_count(z & gm).astype(np.int64)
            c = np.minimum(a + 2 * rho_odd, (len(Gk) - a) + len(Uk))
            val += c
        out[i0:i0 + 256] = val.min(axis=1)
    return out

rng = np.random.default_rng(1)
FIB = (5, 7) if len(sys.argv) < 2 else ()
for dsmall in FIB:
    for side in "HTR":
        st = Strip(dsmall, side, False)
        big = st.big
        mu = mu_table_code(big, big.d + 3)
        lgc = 1 << big.r
        Ybig = all_odd_kernel(big)
        # logicals of the small code in big numbering = image of R; enumerate via the small code itself
        Ys_small = all_odd_kernel(st.small)
        Ysmall = np.zeros(len(Ys_small), dtype=np.uint64)
        for q in range(st.small.n):
            Ysmall |= ((Ys_small >> np.uint64(q)) & np.uint64(1)) << np.uint64(st.phi[q])
        if dsmall == 5:
            sub = np.arange(1 << st.small.n, dtype=np.uint64)          # all patterns on A
        else:
            sub = rng.integers(0, 1 << st.small.n, size=6000, dtype=np.uint64)
            blk = [np.uint64(st.small.embed(t, E)) for t in st.small.blocks for E in range(256)]
            sub = np.concatenate([sub, np.array(blk, dtype=np.uint64)])
        es = np.zeros(len(sub), dtype=np.uint64)
        for q in range(st.small.n):
            es |= ((sub >> np.uint64(q)) & np.uint64(1)) << np.uint64(st.phi[q])
        lhs = mu[keys_of(big, es) ^ lgc].astype(np.int64)
        rhs = fibre_rhs(st, es, Ysmall)
        assert np.array_equal(lhs, rhs), (dsmall, side, int((lhs != rhs).sum()))
        print(f"fibre formula, D{dsmall} in D{dsmall+2}, strip {side}: eta_big(e) == min_y [...] for {len(es)} patterns e on A "
              f"({'ALL' if dsmall == 5 else 'random + all single-block'})", flush=True)

# ---- lifting defects for all tuples on the three blocks of D7
print("lifting defect  eta_big(phi e) - eta_7(e)  over all 2^24 tuples on the blocks of D7:")
C7 = get(7, False); mu7 = mu_table_code(C7, 10); l7 = 1 << C7.r
pos = [(0, 0), (0, -1), (-1, 0)]
k7 = []
for p in pos:
    es = np.array([C7.embed(C7.block_pos[p], E) for E in range(256)], dtype=np.uint64)
    k7.append(keys_of(C7, es))
eta7 = mu7[(k7[0][:, None, None] ^ k7[1][None, :, None] ^ k7[2][None, None, :]) ^ l7].astype(np.int8)
defects = {}
for side, bm in (("H", False), ("T", True), ("R", True)):
    st = Strip(7, side, bm); assert st.small is C7
    big = st.big; mub = mu_table_code(big, 12); lb = 1 << big.r
    kb = []
    for p in pos:
        es = np.array([sum(1 << st.phi[q] for q in range(C7.n) if C7.embed(C7.block_pos[p], E) >> q & 1) for E in range(256)], dtype=np.uint64)
        kb.append(keys_of(big, es))
    etab = mub[(kb[0][:, None, None] ^ kb[1][None, :, None] ^ kb[2][None, None, :]) ^ lb].astype(np.int8)
    df = etab - eta7
    defects[side] = df
    for name, sel in (("{(0,0)}", df[:, 0, 0]), ("{(0,-1)}", df[0, :, 0]), ("{(-1,0)}", df[0, 0, :]),
                      ("{(0,0),(0,-1)}", df[:, :, 0]), ("{(0,0),(-1,0)}", df[:, 0, :]), ("{(0,-1),(-1,0)}", df[0, :, :]), ("all three", df)):
        vals, cnt = np.unique(sel, return_counts=True)
        print(f"   strip {side} (big = {'mirror D9' if bm else 'D9'}), tuples on {name}: defect histogram {dict(zip(vals.tolist(), cnt.tolist()))}")
best = np.minimum(np.minimum(defects["H"], defects["T"]), defects["R"])
vals, cnt = np.unique(best, return_counts=True)
print("   min over the three strips:", dict(zip(vals.tolist(), cnt.tolist())))
