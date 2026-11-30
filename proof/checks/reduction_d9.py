"""Theorem T1 (reduction) at D9 against a brute force over the physical circuit.

The one-round X-sector model of D9 (24 checks, 6 weight-8 blocks) is built in
Stim directly from the text of the assumptions (stimlib; full depolarizing
noise, X- and Z-check gadgets, perfect readout).  Its hyperedge DEM has
about 190 distinct nonzero symptoms.  The least number w of mechanisms with
empty symptom and odd observable parity is found exactly by a meet in the
middle (stimlib.min_weight): such a set splits into halves of floor(w/2) and
ceil(w/2) mechanisms whose symptoms differ exactly in the observable bit, so
deciding w <= 8 takes the XORs of up to 4 symptoms (about 5.2e7 for exactly
4).  This gives the exact w* when it is at most 8 and "9" otherwise (w* <= 9
always, by a weight-9 data logical), independently of the column model and
of the reduction theorem, which is evaluated by the min-plus DP of
common.min_bad_weight.

What the two sides share: the table of check supports (common.SUPPORTS) and
the schedule read from the result files; nothing else.  stimlib.min_weight
is stimlib's own search; it does not call common.mitm_min_bad, the search of
the column-side checks, and the DP uses neither.

Cases: D9-valid schedules (expected w* = 9), D7-valid schedules that are not
D9-valid (expected w* = 8, the 3,072 schedules of Fact nest97) and a random
schedule (searched up to 6 faults, both sides capped at 7)."""
from common import (Code, Report, canonical_placements, kappa, load_valid, min_bad_weight, mu_table,
                    random_schedules, rng)
from stimlib import dem_keys, min_weight, one_round_circuit

D = 9
SEED = 31
N_PER_LIST = 2              # schedules drawn from each of the two lists
N_RANDOM = 1
RANDOM_SEARCH_BOUND = 6     # a random schedule has a small w*; searching up to 6 faults decides min(w*, 7)


def dem_symptoms(pi, seq) -> list[int]:
    return dem_keys(one_round_circuit(D, pi, seq, sector="X", order="XZ"))


def main() -> int:
    report = Report("reduction_d9")
    gen = rng(SEED)
    placements = canonical_placements()
    code = Code(D)
    mu = mu_table(D, D)
    valid9, valid7 = load_valid(9), load_valid(7)
    if valid9 is None or valid7 is None:
        report.check("results files present", False)
        return report.finish()
    in_valid9 = set(valid9)
    only_valid7 = [schedule for schedule in valid7 if schedule not in in_valid9]
    cases = [("D9-valid", valid9[int(i)]) for i in gen.choice(len(valid9), N_PER_LIST, replace=False)]
    cases += [("D7-valid, not D9-valid", only_valid7[int(i)])
              for i in gen.choice(len(only_valid7), N_PER_LIST, replace=False)]
    for label, (placement_id, pi) in cases:
        seq = placements[placement_id]
        symptoms = dem_symptoms(pi, seq)
        w_stim = min_weight(symptoms, D - 1)
        w_dp = min_bad_weight(code, kappa(pi, seq, cap=D), D, True, mu)
        report.check(f"D9 {label} {seq} {''.join(map(str, pi))}: brute force == reduction theorem", w_stim == w_dp,
                     f"brute force {w_stim}, DP {w_dp}, {len(symptoms)} distinct symptoms")
    cap = RANDOM_SEARCH_BOUND + 1
    for pi, seq in random_schedules(N_RANDOM, gen):
        w_stim = min(min_weight(dem_symptoms(pi, seq), RANDOM_SEARCH_BOUND), cap)
        w_dp = min(min_bad_weight(code, kappa(pi, seq, cap=D), D, True, mu), cap)
        report.check(f"D9 random {seq} {''.join(map(str, pi))}: brute force == reduction theorem (capped at {cap})",
                     w_stim == w_dp, f"brute force {w_stim}, DP {w_dp}")
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
