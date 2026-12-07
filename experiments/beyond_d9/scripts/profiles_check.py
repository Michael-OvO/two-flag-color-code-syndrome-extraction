"""Savings profiles of the blocks of D_d, computed directly (decode.py), against the types T0..T3 used in the
frontier-DP plans.  Blocks run in parallel processes, 64 patterns per batch.
usage: profiles_check.py d [processes] [order]   (needs T.npy: make_types.py writes it from the closed forms)
order: 'index' (default; decode.py's own qubit order) or 'hyp' (qubits sorted by (x - y, x + y), cuts perpendicular
to the hypotenuse).  eta is exact for any qubit order; the order changes only the DP width (open checks), which
is about d + 1 for 'index' and about d/2 + 3 for 'hyp'."""
import sys, time
from multiprocessing import Pool
from types import SimpleNamespace
import numpy as np
from family import get
from decode import eta_batch
from profile_induction_types import expected_type

d = int(sys.argv[1]); NP = int(sys.argv[2]) if len(sys.argv) > 2 else 1
ORDER = sys.argv[3] if len(sys.argv) > 3 else "index"
T = np.load("T.npy")


def setup():
    C = get(d)
    if ORDER == "index":
        qorder = list(range(C.n))
    elif ORDER == "hyp":
        qorder = sorted(range(C.n), key=lambda q: (C.xy[q][0] - C.xy[q][1], C.xy[q][0] + C.xy[q][1]))
    else:
        raise SystemExit(f"unknown order {ORDER}")
    rank = {q: i for i, q in enumerate(qorder)}
    P = SimpleNamespace(checks=[tuple(sorted(rank[q] for q in c)) for c in C.checks])
    return C, P, qorder


def eta_perm(C, P, qorder, masks):
    E = np.array([[(m >> q) & 1 for q in qorder] for m in masks], dtype=np.int32)  # column i = qubit qorder[i]
    return eta_batch(P, E, 1 - E)


def run(item):
    pos, t = item
    C, P, qorder = setup()
    s = np.concatenate([d - np.asarray(eta_perm(C, P, qorder, [C.embed(t, E) for E in range(a, a + 64)]))
                        for a in range(0, 256, 64)])
    k = expected_type(False, d, pos)
    return pos, k, bool(np.array_equal(s, T[k])), s


if __name__ == "__main__":
    C = get(d); t0 = time.time(); items = sorted(C.block_pos.items(), key=lambda kv: (-(kv[0][0] + kv[0][1]), -kv[0][0]))
    print(f"d={d} n={C.n} checks={len(C.checks)} blocks={len(items)} order={ORDER}", flush=True)
    dump = "--dump" in sys.argv
    bad = 0
    with Pool(NP) as p:
        for pos, k, ok, s in p.imap(run, items):
            bad += not ok
            print(f"block {pos}: type T{k} {'equal' if ok else 'MISMATCH'}" + (" " + ",".join(map(str, s)) if dump else ""), flush=True)
    print(f"blocks {len(items)} mismatches {bad} time {time.time()-t0:.0f}s")
