"""Phi(y) = min over block tuples E of wt(y + sum iota_b E_b) + sum_b T_b(E_b), vectorised over logicals y."""
import numpy as np, itertools
from family import get
from strips import Strip
from strip_exhaustive import ladder
from profile_induction_types import expected_type

def make_T():
    full = set(range(8))
    Y0 = [set(c) for c in itertools.combinations([0, 1, 2, 4, 6], 4)]
    Y0 += [full - y for y in Y0]
    tau = {6: 7, 7: 6}; rho = [1, 0, 3, 2, 5, 4, 7, 6]
    Y1 = Y0 + [{tau.get(i, i) for i in y} for y in Y0]
    Y = [Y0, Y1, [{rho[i] for i in y} for y in Y0], [{rho[i] for i in y} for y in Y1]]
    pc = lambda x: bin(x).count("1")
    return np.array([[max(2 * pc(E & sum(1 << i for i in y)) - pc(E) for y in ys) for E in range(256)] for ys in Y])
T = make_T()

def nullspace(masks, n):
    # kernel of the check matrix over GF(2); returns basis as python ints
    rows = list(masks); piv = {}
    for v in rows:
        while v:
            h = v.bit_length() - 1
            if h in piv: v ^= piv[h]
            else: piv[h] = v; break
    # reduce
    hs = sorted(piv)
    for h in hs:
        for h2 in hs:
            if h2 != h and piv[h2] >> h & 1: piv[h2] ^= piv[h]
    free = [q for q in range(n) if q not in piv]
    ker = []
    for f in free:
        v = 1 << f
        for h in hs:
            if piv[h] >> f & 1: v |= 1 << h
        ker.append(v)
    return ker

def logicals(C):
    ker = nullspace(C.masks, C.n)
    span = np.zeros(1, dtype=np.uint64)
    for v in ker:
        span = np.concatenate([span, span ^ np.uint64(v)])
    w = np.bitwise_count(span)
    return span[(w & 1) == 1]

def tables(C, mirror):
    return {t: T[expected_type(mirror, C.d, pos)] for pos, t in C.block_pos.items()}

def phi(C, tabs, Y, blocks=None):
    """Y: uint64 array of vectors (any vectors).  tabs: block -> length-256 cost table.  Returns Phi array."""
    Y = np.asarray(Y, dtype=np.uint64)
    blocks = list(C.blocks if blocks is None else blocks)
    inblk = {}
    for b in blocks:
        for k, q in enumerate(C.checks[b]): inblk.setdefault(q, []).append((b, k))
    covered = set(inblk)
    base = np.bitwise_count(Y & np.uint64(sum(1 << q for q in range(C.n) if q not in covered))).astype(np.int16)
    bit = lambda q: ((Y >> np.uint64(q)) & np.uint64(1)).astype(np.int16)
    frontier = []            # qubits pending (in a processed and an unprocessed block)
    val = base[:, None]      # shape (batch, 2^len(frontier))
    done = set()
    for b in blocks:
        qs = C.checks[b]
        done.add(b)
        newfront = [q for q in frontier if q not in qs]
        add = [q for q in qs if q not in frontier and any(bb not in done for bb, _ in inblk[q])]
        nf = newfront + add
        new = np.full((len(Y), 1 << len(nf)), 10**4, dtype=np.int16)
        ybits = [bit(q) for q in qs]
        fpos = {q: i for i, q in enumerate(frontier)}
        npos = {q: i for i, q in enumerate(nf)}
        for s in range(1 << len(frontier)):
            sn0 = 0
            for q in newfront:
                if s >> fpos[q] & 1: sn0 |= 1 << npos[q]
            for E in range(256):
                c = int(tabs[b][E]); sn = sn0
                cost = val[:, s] + c
                for k, q in enumerate(qs):
                    e = E >> k & 1
                    if q in fpos:
                        e ^= s >> fpos[q] & 1
                        cost = cost + (ybits[k] ^ e)
                    elif q in npos:
                        if e: sn |= 1 << npos[q]
                    else:
                        cost = cost + (ybits[k] ^ e)
                np.minimum(new[:, sn], cost, out=new[:, sn])
        frontier, val = nf, new
    assert not frontier
    return val[:, 0]

def Rmap(st, Y):
    """restriction R: L(big) -> L(small) in small numbering."""
    U, G, col, end_us = ladder(st)
    Y = np.asarray(Y, dtype=np.uint64); one = np.uint64(1)
    y = Y & np.uint64(st.maskA)
    for Uk, Gk in zip(U, G):
        u = Uk[0]; w = col[u]
        sig = ((Y >> np.uint64(u)) ^ (Y >> np.uint64(w))) & one
        y ^= sig * np.uint64(sum(1 << q for q in Gk))
    out = np.zeros_like(y)
    for qs, qb in enumerate(st.phi):
        out |= ((y >> np.uint64(qb)) & one) << np.uint64(qs)
    return out
