"""Proposition (no-go for at most one flag per weight-8 check; cf. Pato,
Tansuwannont and Brown, App. B): for d = 5, 7, 9, no weight-8 gadget with
one flag (36 admissible placements; the 9 inadmissible ones reduce to the
bare gadget by Lemma A) or no flag, with any of the 8! CNOT orders, run on
every weight-8 check, preserves distance d.

Method: w*(S) <= min over blocks b of min_E kappa_S(E) + mu_d(key_b(E) + (0,1))
(put E_b' = 0 on the other blocks); this single-block bound is computed for
every (placement, pi) and every block, vectorised over S_8.  For D5 (one
block) the bound is exact, and its histogram is reported."""
import itertools

import numpy as np

from common import IDENTITY, Code, Report, all_perms, events, kappa_from_columns, mu_table, perm_pattern_matrix, suffix_columns


def main() -> int:
    rep = Report("single_flag_nogo")
    singles = ["".join("F" if i in (x, y) else "D" for i in range(10)) for x, y in itertools.combinations(range(10), 2)]
    strings = singles + ["D" * 8]
    tabs = [kappa_from_columns(suffix_columns(events(IDENTITY, s))) for s in strings]
    perms = all_perms()
    PM = perm_pattern_matrix(perms)                      # PM[i, E'] = local pattern of time pattern E'
    for d in (5, 7, 9):
        code = Code(d)
        mu = mu_table(d, d + 1).astype(np.int64)
        worst = 0
        hist = {}
        for T in tabs:
            T = np.minimum(T, d + 1)
            bound = np.full(len(perms), 99, dtype=np.int64)
            for row in code.w8:
                m = mu[code.block_keys(row) ^ 1]          # m[E] = mu_d(key_b(E) + (0,1)), E local
                vals = (T[None, :] + m[PM]).min(axis=1)
                bound = np.minimum(bound, vals)
            worst = max(worst, int(bound.max()))
            if d == 5:
                u, c = np.unique(bound, return_counts=True)
                for a, b in zip(u.tolist(), c.tolist()):
                    hist[a] = hist.get(a, 0) + b
        rep.check(f"D{d}: every single-flag / bare schedule has w* <= d - 1", worst <= d - 1,
                  f"{len(strings)} gadgets x 40320 orders, max single-block bound {worst}")
        if d == 5:
            rep.note("D5 exact w* histogram over 46 x 8! single/zero-flag schedules", dict(sorted(hist.items())))
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
