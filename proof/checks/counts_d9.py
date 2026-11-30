"""Theorem T5 (counts), d = 9 part: re-verification of the D9 list with the
min-plus DP of the reduction theorem (Python implementation of proof/checks,
one evaluation per distinct capped table).

(a) every listed D9-valid schedule (14,592) has w*_9 = 9;
(b) every D7-valid schedule that is not D9-valid (3,072) has w*_9 < 9
    (the expected histogram is {8: 3072});
schedules outside D7-valid are not re-evaluated here (D9-invalid outside
D5-valid follows from the lifting lemma; the rest is certified by the
independent certification workflow)."""
import numpy as np

from common import BlockDP, Code, Report, canonical_placements, kappa, load_valid, mu_table


def main() -> int:
    rep = Report("counts_d9")
    placements = canonical_placements()
    valid9, valid7 = load_valid(9), load_valid(7)
    if valid9 is None or valid7 is None:
        rep.note("results files", "absent")
        rep.check("results files present", False)
        return rep.finish()
    dp = BlockDP(Code(9), 9, mu_table(9, 9))
    value_of_table = {}

    def w_star(placement_id, pi):
        table = kappa(pi, placements[placement_id], cap=9)
        key = table.astype(np.int8).tobytes()
        if key not in value_of_table:
            value_of_table[key] = dp.min_bad_weight(table)
        return value_of_table[key]

    failures = sum(w_star(placement_id, pi) != 9 for placement_id, pi in valid9)
    rep.check("D9: every listed valid schedule has w* = 9", failures == 0 and len(valid9) == 14592,
              f"{len(valid9)} schedules, {len(value_of_table)} distinct tables, {failures} failures")
    in_valid9 = set(valid9)
    histogram = {}
    for schedule in valid7:
        if schedule not in in_valid9:
            w = w_star(*schedule)
            histogram[w] = histogram.get(w, 0) + 1
    rep.check("D9: the 3,072 D7-valid, D9-invalid schedules have w* = 8", histogram == {8: 3072}, str(histogram))
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
