"""Theorem T5 (counts), d = 9 part: re-verification of the D9 list with the
min-plus DP of the reduction theorem (independent Python implementation,
deduplicated by capped table).

(a) every listed D9-valid schedule (14,592) has w*_9 = 9;
(b) every D7-valid schedule that is not D9-valid (3,072) has w*_9 < 9
    (the expected histogram is {8: 3072});
schedules outside D7-valid are not re-evaluated here (D9-invalid outside
D5-valid follows from the lifting lemma; the rest is certified by the
independent certification workflow)."""
import numpy as np

from common import Code, Report, canonical_placements, kappa, load_valid, min_bad_weight, mu_table


def main() -> int:
    rep = Report("counts_d9")
    P = canonical_placements()
    V9, V7 = load_valid(9), load_valid(7)
    if V9 is None or V7 is None:
        rep.note("results files", "absent")
        rep.check("results files present", False)
        return rep.finish()
    code = Code(9)
    mu = mu_table(9, 9)
    memo = {}

    def w(pid, pi):
        t = kappa(pi, P[pid], cap=9)
        k = t.astype(np.int8).tobytes()
        if k not in memo:
            memo[k] = min_bad_weight(code, t, 9, True, mu)
        return memo[k]

    bad = sum(w(pid, pi) != 9 for pid, pi in V9)
    rep.check("D9: every listed valid schedule has w* = 9", bad == 0 and len(V9) == 14592,
              f"{len(V9)} schedules, {len(memo)} distinct tables, {bad} failures")
    S9 = set(V9)
    hist = {}
    for pid, pi in V7:
        if (pid, pi) in S9:
            continue
        x = w(pid, pi)
        hist[x] = hist.get(x, 0) + 1
    rep.check("D9: the 3,072 D7-valid, D9-invalid schedules have w* = 8", hist == {8: 3072}, str(hist))
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
