"""SUB(d) restricted to tuples with at most kmax active blocks, exhaustive (d = 11 by default).

SUB(d): for every tuple (E_b) of block patterns,  sum_b s_b(E_b) + eta_d(sum_b e_b) >= d,
where s_b = savings profile of block b (so the single-block conditions hold with equality).
By the dominance lemma only non-dominated patterns (s_b(E) < w_b(E) = coset weight of key_b(E)) need to be
used, and E, E + 1_8 give the same e up to a stabilizer, so one pattern per complement pair suffices.
usage: sub_small.py d kmax part nparts
"""
import sys, itertools, time
import numpy as np
from family import get
from fastdp import Plan
from decode import eta_batch
from profile_induction_types import expected_type

d, kmax, part, nparts = (int(x) for x in sys.argv[1:5])
T = np.load("T.npy").astype(np.int64)
C = get(d); P = Plan(C); n = C.n
blocks = sorted(C.block_pos.items())
opts = []        # per block: list of (bits row uint8[n], cost)
for pos, t in blocks:
    s = T[expected_type(False, d, pos)]
    es = [C.embed(t, E) for E in range(256)]
    Eb = np.array([[(e >> q) & 1 for q in range(n)] for e in es], dtype=np.int32)
    w = eta_batch(C, Eb, 1 - Eb, want_parity=0)         # distance to the stabiliser group = coset weight
    eta1 = P.eta(Eb.astype(np.uint8)).astype(np.int64)
    assert np.array_equal(d - eta1, s), pos              # the profile itself (single blocks: SUB with equality)
    keep = [E for E in range(1, 255) if E < 255 - E and s[E] < w[E]] + [E for E in range(1, 255) if E > 255 - E and s[E] < w[E] and False]
    # complement pairs: take the representative E < 255 - E (s and w are complement-invariant)
    assert all(s[E] == s[255 - E] and w[E] == w[255 - E] for E in range(256))
    opts.append((Eb[keep].astype(np.uint8), s[keep]))
print(f"d={d}: {len(blocks)} blocks; non-dominated patterns per block (mod complement): {[len(o[1]) for o in opts]}", flush=True)
t0 = time.time()
overall = {}
for k in range(2, kmax + 1):
    combos = list(itertools.combinations(range(len(blocks)), k))
    mine = [c for i, c in enumerate(combos) if i % nparts == part]
    worst = 99; ntup = 0; tight = 0
    for combo in mine:
        # build all tuples of this combo in chunks
        bits = opts[combo[0]][0]; cost = opts[combo[0]][1]
        for b in combo[1:-1]:
            bits = (bits[:, None, :] ^ opts[b][0][None, :, :]).reshape(-1, n)
            cost = (cost[:, None] + opts[b][1][None, :]).ravel()
        lastb, lastc = opts[combo[-1]]
        for i0 in range(0, len(cost), 64):
            bb = (bits[i0:i0 + 64, None, :] ^ lastb[None, :, :]).reshape(-1, n)
            cc = (cost[i0:i0 + 64, None] + lastc[None, :]).ravel()
            val = cc + P.eta(bb).astype(np.int64)
            m = int(val.min())
            worst = min(worst, m); ntup += len(val); tight += int((val == d).sum())
            if m < d:
                j = int(np.argmin(val))
                print("VIOLATION", combo, [blocks[b][0] for b in combo], "value", m, "bits", bb[j].tolist(), flush=True)
    overall[k] = (ntup, worst, tight)
    print(f"d={d} k={k} part {part}/{nparts}: {len(mine)} block sets, {ntup} tuples, min of sum s_b + eta = {worst} "
          f"(>= {d}: {worst >= d}), #tuples with value exactly {d}: {tight}   [{time.time()-t0:.0f}s]", flush=True)
