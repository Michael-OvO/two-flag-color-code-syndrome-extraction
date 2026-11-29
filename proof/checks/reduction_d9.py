"""Theorem (reduction) at D9 against a brute force over the physical circuit.

The one-round X-sector model of D9 (24 checks, 6 weight-8 blocks) is built in
Stim directly from the text of the assumptions (stimlib; full depolarizing
noise, X- and Z-check gadgets, perfect readout).  Its hyperedge DEM has
about 190 distinct nonzero symptoms.  With L_a the set of XORs of at most a
distinct symptoms (L_4 has about 3.5e7 elements), an undetectable logical
fault set of at most 8 faults exists iff u and u + (observable bit) both lie
in L_4 for some u, and one of at most 7 faults exists iff u lies in L_3 and
u + (observable bit) in L_4 (a minimum set splits into two halves).  This
decides w* <= 7, w* = 8 or w* = 9 exactly (w* <= 9 always, by a weight-9 data
logical), independently of the column model and of the reduction theorem,
which is evaluated by the min-plus DP of common.min_bad_weight.

Cases: D9-valid schedules (expected w* = 9), D7-valid schedules that are not
D9-valid (expected w* = 8, the 3,072 schedules of Fact nest97) and a random
schedule (exact value by a meet in the middle up to 6)."""
import numpy as np

from common import Code, Report, canonical_placements, kappa, load_valid, min_bad_weight, mu_table, random_schedules, rng
from stimlib import bad_set_exists, dem_keys, min_weight, one_round_circuit, xor_levels_upto


def brute_force_8(keys) -> int:
    """Exact min(w*, 9) when w* >= 8 is expected: returns 9, 8 or 7 (meaning <= 7)."""
    L = xor_levels_upto(keys, 4)
    if bad_set_exists(L[3], L[4]):
        return 7
    return 8 if bad_set_exists(L[4], L[4]) else 9


def main() -> int:
    rep = Report("reduction_d9")
    g = rng(31)
    P = canonical_placements()
    code = Code(9)
    mu = mu_table(9, 9)
    V9, V7 = load_valid(9), load_valid(7)
    if V9 is None or V7 is None:
        rep.check("results files present", False)
        return rep.finish()
    S9 = set(V9)
    only7 = [x for x in V7 if x not in S9]
    cases = [("D9-valid", V9[int(i)]) for i in g.choice(len(V9), 2, replace=False)]
    cases += [("D7-valid, not D9-valid", only7[int(i)]) for i in g.choice(len(only7), 2, replace=False)]
    for label, (pid, pi) in cases:
        s = P[pid]
        keys = dem_keys(one_round_circuit(9, pi, s, sector="X", order="XZ"))
        bf = brute_force_8(keys)
        dp = min_bad_weight(code, kappa(pi, s, cap=9), 9, True, mu)
        rep.check(f"D9 {label} {s} {''.join(map(str, pi))}: brute force == reduction theorem", bf == dp,
                  f"brute force {bf}, DP {dp}, {len(keys)} distinct symptoms")
    for pi, s in random_schedules(1, g):
        keys = dem_keys(one_round_circuit(9, pi, s, sector="X", order="XZ"))
        bf = min(min_weight(keys, 6), 7)
        dp = min(min_bad_weight(code, kappa(pi, s, cap=9), 9, True, mu), 7)
        rep.check(f"D9 random {s} {''.join(map(str, pi))}: brute force == reduction theorem (capped at 7)",
                  bf == dp, f"brute force {bf}, DP {dp}")
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
