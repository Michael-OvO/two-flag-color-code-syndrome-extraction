"""Savings profiles of the blocks of D_d, computed directly (decode.py), against the types T0..T3 used in the
frontier-DP plans.  Blocks run in parallel processes, 64 patterns per batch.
usage: profiles_check.py d [processes]   (needs T.npy: make_types.py writes it from the closed forms)"""
import sys, time
from multiprocessing import Pool
import numpy as np
from family import get
from decode import eta
from profile_induction_types import expected_type

d = int(sys.argv[1]); NP = int(sys.argv[2]) if len(sys.argv) > 2 else 1
T = np.load("T.npy")


def run(item):
    pos, t = item
    C = get(d); s = np.concatenate([d - np.asarray(eta(C, [C.embed(t, E) for E in range(a, a + 64)])) for a in range(0, 256, 64)])
    k = expected_type(False, d, pos)
    return pos, k, bool(np.array_equal(s, T[k]))


if __name__ == "__main__":
    C = get(d); t0 = time.time(); items = sorted(C.block_pos.items(), key=lambda kv: (-(kv[0][0] + kv[0][1]), -kv[0][0]))
    print(f"d={d} n={C.n} checks={len(C.checks)} blocks={len(items)}", flush=True)
    bad = 0
    with Pool(NP) as p:
        for pos, k, ok in p.imap(run, items):
            bad += not ok; print(f"block {pos}: type T{k} {'equal' if ok else 'MISMATCH'}", flush=True)
    print(f"blocks {len(items)} mismatches {bad} time {time.time()-t0:.0f}s")
