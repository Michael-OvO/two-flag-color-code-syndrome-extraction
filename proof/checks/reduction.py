"""Theorem T1 (reduction), Lemma (private-flag decomposition) and Lemma (capping):
D3, D5 and D7 (D9: reduction_d9.py).

w*(S), the minimum size of a bad column set, is computed in three ways and
compared exactly (all capped at d):
  (i)   the reduction theorem: min over block patterns (E_b) of
        sum_b kappa_S(E_b) + M_d(sum_b key_b(E_b) + (0,1)), evaluated by the
        min-plus DP of common.min_bad_weight with M_d = mu_d;
  (ii)  brute force over the column model: exhaustive meet in the middle over
        all column sets of size <= d-1, with the columns rebuilt by explicit
        propagation of ancilla faults (common.column_list);
  (iii) brute force over the physical circuit: the one-round X-sector model
        is built in Stim directly from the text of the assumptions (stimlib:
        the g-th letter D is a CNOT to local index pi[g], full depolarizing
        noise, X- and Z-check gadgets) and the exact minimum weight of an
        undetectable logical fault set is computed from its hyperedge DEM
        by stimlib.min_weight.  This side shares no code with (i) and (ii)
        except the table of code supports: stimlib.min_weight is a search of
        its own, not the common.mitm_min_bad of (ii).  A slip in the pi
        convention (pi versus pi^-1), in the column construction or in one
        of the two searches would show up here.
Capping: evaluating (i) with tables capped at d gives the same capped value
as with uncapped tables."""
from common import (Code, Report, canonical_placements, column_keys, kappa, load_valid, min_bad_weight,
                    mitm_min_bad, mu_table, random_schedules, rng)
from stimlib import dem_keys, min_weight, one_round_circuit

SEED = 23
SAMPLES = ((5, 400, 100), (7, 60, 25))      # (d, random schedules, listed valid schedules)
# The "uncapped" evaluation of (i) uses tolls as they are and a DP bound of d + 6, far above the compared
# values (everything is finally capped at d).
UNCAPPED_BOUND_MARGIN = 6


def by_columns(code: Code, pi, seq) -> int:
    """(ii): w* capped at d by exhaustive search over the columns."""
    return min(mitm_min_bad(column_keys(code, pi, seq), code.d - 1), code.d)


def by_stim(d: int, pi, seq) -> int:
    """(iii): w* capped at d by exhaustive search over the DEM of the physical circuit."""
    circuit = one_round_circuit(d, pi, seq, sector="X", order="XZ")
    return min(min_weight(dem_keys(circuit), d - 1), d)


def check_distance(report: Report, gen, d: int, n_random: int, n_valid: int) -> None:
    code = Code(d)
    mu = mu_table(d, d)
    loose_bound = d + UNCAPPED_BOUND_MARGIN
    mu_loose = mu_table(d, loose_bound)
    placements = canonical_placements()
    cases = random_schedules(n_random, gen)
    valid = load_valid(d)
    if valid:
        for i in gen.choice(len(valid), n_valid, replace=False):
            placement_id, pi = valid[int(i)]
            cases.append((pi, placements[placement_id]))
    column_mismatches = stim_mismatches = capping_mismatches = 0
    histogram = {}
    for pi, seq in cases:
        w_dp = min_bad_weight(code, kappa(pi, seq, cap=d), d, fixed_cost=mu)
        w_columns = by_columns(code, pi, seq)
        w_uncapped = min(min_bad_weight(code, kappa(pi, seq), loose_bound, fixed_cost=mu_loose), d)
        histogram[w_columns] = histogram.get(w_columns, 0) + 1
        column_mismatches += w_dp != w_columns
        stim_mismatches += w_dp != by_stim(d, pi, seq)
        capping_mismatches += w_dp != w_uncapped
    report.check(f"D{d}: reduction theorem == brute force over columns (exact, capped at {d})",
                 column_mismatches == 0,
                 f"{len(cases)} schedules, w* histogram {dict(sorted(histogram.items()))}, "
                 f"{column_mismatches} mismatches")
    report.check(f"D{d}: reduction theorem == brute force over the Stim DEM of the physical circuit",
                 stim_mismatches == 0, f"{len(cases)} schedules, {stim_mismatches} mismatches")
    report.check(f"D{d}: capped tables give the capped value", capping_mismatches == 0,
                 f"{capping_mismatches} mismatches")


def check_d3(report: Report) -> None:
    """D3 has no weight-8 check, so there is no schedule: one value, three ways."""
    code = Code(3)
    w_dp = min_bad_weight(code, None, 3, fixed_cost=mu_table(3, 3))
    w_columns = by_columns(code, None, None)
    w_stim = by_stim(3, None, None)
    report.check("D3: reduction (no blocks) == brute force == Stim == 3", w_dp == w_columns == w_stim == 3,
                 f"dp={w_dp} bf={w_columns} stim={w_stim}")


def main() -> int:
    report = Report("reduction")
    gen = rng(SEED)
    for d, n_random, n_valid in SAMPLES:
        check_distance(report, gen, d, n_random, n_valid)
    check_d3(report)
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
