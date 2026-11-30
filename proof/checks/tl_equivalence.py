"""Lemma (Tansuwannont-Leung equivalence): F_t is distinguishable iff there is
no bad set of at most 2t faults, i.e. iff w*(S) >= 2t + 1.

Distinguishability is tested literally on the column model: F_t is the
family of column sets of size <= t; two members collide if they have equal
syndrome and equal (full) flag vector but opposite parity (their product is
then a nontrivial logical, by the logical-parity lemma).  This is compared
with w*(S) >= 2t+1 from the reduction theorem, for t = 1, 2 at D5 and
t = 1, 2, 3 at D7, on random and on valid schedules.  This checks the
combinatorial content of Theorem T7 on the column model only; the physical
side (column model = one-round circuit distance) is Proposition column,
checked on Stim circuits by stim_columns.py."""
import numpy as np

from common import (Code, Report, canonical_placements, column_keys, kappa, load_valid, min_bad_weight,
                    mu_table, random_schedules, rng, subset_xor_levels)


def distinguishable(keys, t):
    levels = subset_xor_levels([k for k in keys if k], t)
    U = np.unique(np.concatenate(levels))
    return not np.isin(U ^ np.uint64(1), U).any()


def main() -> int:
    rep = Report("tl_equivalence")
    g = rng(17)
    P = canonical_placements()
    for d, n_rand, n_valid, ts in ((5, 120, 40, (1, 2)), (7, 30, 12, (1, 2, 3))):
        code = Code(d)
        mu = mu_table(d, d)
        cases = random_schedules(n_rand, g)
        valid = load_valid(d)
        if valid:
            for i in g.choice(len(valid), n_valid, replace=False):
                pid, pi = valid[int(i)]
                cases.append((pi, P[pid]))
        mism = 0
        hist = {}
        for pi, seq in cases:
            w = min_bad_weight(code, kappa(pi, seq), d, fixed_cost=mu)
            hist[w] = hist.get(w, 0) + 1
            keys = column_keys(code, pi, seq)
            for t in ts:
                if distinguishable(keys, t) != (w >= 2 * t + 1):
                    mism += 1
        rep.check(f"D{d}: F_t distinguishable <=> w* >= 2t+1 (t in {ts})", mism == 0,
                  f"{len(cases)} schedules, w* histogram {dict(sorted(hist.items()))}, {mism} mismatches")
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
