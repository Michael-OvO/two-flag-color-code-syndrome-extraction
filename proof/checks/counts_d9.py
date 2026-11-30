"""Theorem T5 (counts), d = 9 part: re-verification of the D9 list with the
min-plus DP of the reduction theorem (Python implementation of proof/checks,
one evaluation per distinct capped table).

(a) every listed D9-valid schedule (14,592) has w*_9 = 9;
(b) every D7-valid schedule that is not D9-valid (3,072) has w*_9 < 9
    (D9-invalid; the value is 8 for all of them).
(D9-invalidity of the schedules outside D7-valid is not re-derived here:
outside D5-valid it follows from the lifting lemma; the rest is certified by
the independent certification workflow.)"""
import numpy as np

from common import BlockDP, Code, Report, canonical_placements, kappa, load_valid, mu_table

D = 9


def main() -> int:
    report = Report("counts_d9")
    placements = canonical_placements()
    valid9, valid7 = load_valid(9), load_valid(7)
    if valid9 is None or valid7 is None:
        report.note("results files", "absent")
        report.check("results files present", False)
        return report.finish()
    dp = BlockDP(Code(D), D, mu_table(D, D))
    value_of_table = {}

    def w_star(placement_id, pi) -> int:
        table = kappa(pi, placements[placement_id], cap=D)
        key = table.astype(np.int8).tobytes()
        if key not in value_of_table:
            value_of_table[key] = dp.min_bad_weight(table)
        return value_of_table[key]

    failures = sum(w_star(placement_id, pi) != D for placement_id, pi in valid9)
    report.check("D9: every listed valid schedule has w* = 9", failures == 0 and len(valid9) == 14592,
                 f"{len(valid9)} schedules, {len(value_of_table)} distinct tables, {failures} failures")
    in_valid9 = set(valid9)
    histogram = {}
    for schedule in valid7:
        if schedule not in in_valid9:
            w = w_star(*schedule)
            histogram[w] = histogram.get(w, 0) + 1
    report.check("D9: the 3,072 D7-valid, D9-invalid schedules have w* = 8", histogram == {8: 3072}, str(histogram))
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
