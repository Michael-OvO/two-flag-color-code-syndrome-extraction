"""Proposition (no-go for at most one flag per weight-8 check; cf. Pato,
Tansuwannont and Brown, App. B): for d = 5, 7, 9, no weight-8 gadget with
one flag (36 admissible placements; the 9 inadmissible ones reduce to the
bare gadget by Lemma A) or no flag, with any of the 8! CNOT orders, run on
every weight-8 check, preserves distance d.  Stronger: no schedule that uses
such a gadget on at least one octagon preserves distance d, whatever
private-flag gadgets the other octagons use.

Method: w* <= min_E kappa_b(E) + mu_d(key_b(E) + (0,1)) for every single block b,
where kappa_b is the toll table of the gadget on b (put E_b' = 0 on the other
blocks; this holds for non-uniform gadgets too).  The bound is computed for
every (placement, pi) and every block, vectorised over S_8, and must be at
most d - 1 for EVERY block, not only for the best one.  For D5 (one block)
the bound is exact, and its histogram is reported."""
import numpy as np

from common import (IDENTITY, LOGICAL_KEY, Code, Report, all_perms, events, kappa_from_columns, mu_table,
                    perm_pattern_matrix, single_flag_strings, suffix_columns)

BARE = "D" * 8


def main() -> int:
    report = Report("single_flag_nogo")
    gadgets = single_flag_strings() + [BARE]
    base_tables = [kappa_from_columns(suffix_columns(events(IDENTITY, seq))) for seq in gadgets]
    perms = all_perms()
    local_pattern = perm_pattern_matrix(perms)          # [order, T] = pi T, the local pattern of the time pattern T
    for d in (5, 7, 9):
        code = Code(d)
        cap = d + 1                                     # enough to tell "<= d - 1" from "more"
        mu = mu_table(d, cap).astype(np.int64)
        # eta[b][order, T] = mu_d(key_b(pi T) + (0,1)); kappa_{pi,P}(pi T) = kappa_{id,P}(T)
        eta_of_time_pattern = [mu[code.block_keys(row) ^ LOGICAL_KEY][local_pattern] for row in code.w8]
        largest_bound = 0
        histogram = {}
        for base in base_tables:
            base = np.minimum(base, cap)
            for eta in eta_of_time_pattern:             # one block at a time
                bound = (base[None, :] + eta).min(axis=1)
                largest_bound = max(largest_bound, int(bound.max()))
            if d == 5:
                values, counts = np.unique(bound, return_counts=True)
                for value, count in zip(values.tolist(), counts.tolist()):
                    histogram[value] = histogram.get(value, 0) + count
        report.check(f"D{d}: a single-flag / bare gadget on any one octagon gives w* <= d - 1", largest_bound <= d - 1,
                     f"{len(gadgets)} gadgets x 40320 orders, {len(code.w8)} octagons, max single-octagon bound {largest_bound}")
        if d == 5:
            report.note("D5 exact w* histogram over 46 x 8! single/zero-flag schedules",
                        dict(sorted(histogram.items())))
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
