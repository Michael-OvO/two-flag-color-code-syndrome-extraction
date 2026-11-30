"""Theorem T7 (distinguishability; Tansuwannont-Leung equivalence): F_t is
distinguishable iff there is no bad set of at most 2t faults, i.e. iff
w*(S) >= 2t + 1.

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

from common import (LOGICAL_KEY, Code, Report, canonical_placements, column_keys, kappa, load_valid, min_bad_weight,
                    mu_table, random_schedules, rng, subset_xor_levels)

SEED = 17
SAMPLES = ((5, 120, 40, (1, 2)), (7, 30, 12, (1, 2, 3)))    # (d, random schedules, listed valid schedules, values of t)


def distinguishable(keys, t: int) -> bool:
    """No two sets of at most t columns have keys that differ exactly in the parity bit."""
    levels = subset_xor_levels([key for key in keys if key], t)
    reachable = np.unique(np.concatenate(levels))
    return not np.isin(reachable ^ np.uint64(LOGICAL_KEY), reachable).any()


def main() -> int:
    report = Report("tl_equivalence")
    gen = rng(SEED)
    placements = canonical_placements()
    for d, n_random, n_valid, t_values in SAMPLES:
        code = Code(d)
        mu = mu_table(d, d)
        cases = random_schedules(n_random, gen)
        valid = load_valid(d)
        if valid:
            for i in gen.choice(len(valid), n_valid, replace=False):
                placement_id, pi = valid[int(i)]
                cases.append((pi, placements[placement_id]))
        mismatches = 0
        histogram = {}
        for pi, seq in cases:
            w = min_bad_weight(code, kappa(pi, seq), d, fixed_cost=mu)
            histogram[w] = histogram.get(w, 0) + 1
            keys = column_keys(code, pi, seq)
            mismatches += sum(distinguishable(keys, t) != (w >= 2 * t + 1) for t in t_values)
        report.check(f"D{d}: F_t distinguishable <=> w* >= 2t+1 (t in {t_values})", mismatches == 0,
                     f"{len(cases)} schedules, w* histogram {dict(sorted(histogram.items()))}, {mismatches} mismatches")
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
