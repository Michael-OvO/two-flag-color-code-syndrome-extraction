"""Certificate scheme of T5, exercised in Python.

Invalid schedules: an explicit bad set is extracted from the reduction
theorem (per-block optimal location subsets, the residual flag columns, and
a minimum-weight data realisation of the fixed part) and verified only by
XOR of independently built columns (column_list, explicit propagation):
zero syndrome, zero flags, odd parity, all labels distinct, size = w*(S) < d.
Valid schedules: the independent meet-in-the-middle search over all columns
finds no bad set of fewer than d columns (D5, D7).  D9 invalid witnesses are
verified the same way; exhaustive D9 validity proofs are left to the C++
certification (MITM below 9 is out of reach in Python)."""
import numpy as np

from common import (Code, Report, canonical_placements, column_keys, column_list, dp_witness, kappa, load_valid,
                    min_bad_weight, mitm_min_bad, mu_table, random_schedules, rng)


def verify(code, pi, seq, labels):
    cols = {lab: (dm, fm) for lab, dm, fm in column_list(code, pi, seq)}
    dm = fm = 0
    for lab in labels:
        dm ^= cols[lab][0]
        fm ^= cols[lab][1]
    return len(set(labels)) == len(labels) and code.syndrome(dm) == 0 and fm == 0 and dm.bit_count() % 2 == 1


def main() -> int:
    rep = Report("certificates")
    g = rng(71)
    P = canonical_placements()
    for d, n_inv in ((5, 300), (7, 60), (9, 15)):
        code = Code(d)
        mu = mu_table(d, d)
        done = bad = 0
        hist = {}
        for pi, s in random_schedules(4 * n_inv, g):
            w = min_bad_weight(code, kappa(pi, s, cap=d), d, True, mu)
            if w >= d:
                continue
            labels, ww = dp_witness(code, pi, s, w + 1)
            ok = ww == w == len(labels) and verify(code, pi, s, labels)
            bad += not ok
            hist[w] = hist.get(w, 0) + 1
            done += 1
            if done == n_inv:
                break
        rep.check(f"D{d}: explicit bad sets of invalid schedules verified by XOR", bad == 0 and done == n_inv,
                  f"{done} witnesses, sizes {dict(sorted(hist.items()))}, {bad} failures")
    for d, n_val in ((5, 100), (7, 10)):
        code = Code(d)
        valid = load_valid(d)
        if valid is None:
            continue
        bad = 0
        for i in g.choice(len(valid), n_val, replace=False):
            pid, pi = valid[int(i)]
            bad += mitm_min_bad(column_keys(code, pi, P[pid]), d - 1) != d
        rep.check(f"D{d}: valid schedules have no bad set below d (independent MITM)", bad == 0,
                  f"{n_val} schedules, {bad} failures")
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
