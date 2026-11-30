"""Theorem (reduction) and Lemma (capping), D3, D5 and D7 (D9: reduction_d9.py).

w*(S), the minimum size of a bad column set, is computed in three ways and
compared exactly (all capped at d):
  (i)   the reduction theorem: min over block patterns (E_b) of
        sum_b kappa_S(E_b) + M_d(sum_b key_b(E_b) + (0,1)), evaluated by the
        min-plus DP of common.min_bad_weight with M_d = mu_d;
  (ii)  brute force over the column model: exhaustive meet-in-the-middle over
        all column sets of size <= d-1, with the columns rebuilt by explicit
        propagation of ancilla faults (common.column_list);
  (iii) brute force over the physical circuit: the one-round X-sector model
        is built in Stim directly from the text of the assumptions (stimlib:
        the g-th letter D is a CNOT to local index pi[g], full depolarizing
        noise, X- and Z-check gadgets) and the exact minimum weight of an
        undetectable logical fault set is computed from its hyperedge DEM.
        This side shares no code with (i) and (ii) except the code supports,
        so a slip in the pi convention (pi versus pi^-1) or in the column
        construction would show up here.
Capping: evaluating (i) with tables capped at d gives the same capped value
as with uncapped tables."""
from common import (Code, Report, canonical_placements, column_keys, kappa, load_valid, min_bad_weight,
                    mitm_min_bad, mu_table, random_schedules, rng)
from stimlib import dem_keys, min_weight, one_round_circuit


def main() -> int:
    rep = Report("reduction")
    g = rng(23)
    P = canonical_placements()
    for d, n_rand, n_valid in ((5, 400, 100), (7, 60, 25)):
        code = Code(d)
        mu = mu_table(d, d)
        mu_big = mu_table(d, d + 6)
        cases = random_schedules(n_rand, g)
        valid = load_valid(d)
        if valid:
            for i in g.choice(len(valid), n_valid, replace=False):
                pid, pi = valid[int(i)]
                cases.append((pi, P[pid]))
        mism = mism_stim = cap_mism = 0
        hist = {}
        for pi, seq in cases:
            w_dp = min_bad_weight(code, kappa(pi, seq, cap=d), d, fixed_cost=mu)
            w_bf = min(mitm_min_bad(column_keys(code, pi, seq), d - 1), d)
            w_st = min(min_weight(dem_keys(one_round_circuit(d, pi, seq, sector="X", order="XZ")), d - 1), d)
            w_unc = min(min_bad_weight(code, kappa(pi, seq), d + 6, fixed_cost=mu_big), d)
            hist[w_bf] = hist.get(w_bf, 0) + 1
            mism += w_dp != w_bf
            mism_stim += w_dp != w_st
            cap_mism += w_dp != w_unc
        rep.check(f"D{d}: reduction theorem == brute force over columns (exact, capped at {d})", mism == 0,
                  f"{len(cases)} schedules, w* histogram {dict(sorted(hist.items()))}, {mism} mismatches")
        rep.check(f"D{d}: reduction theorem == brute force over the Stim DEM of the physical circuit", mism_stim == 0,
                  f"{len(cases)} schedules, {mism_stim} mismatches")
        rep.check(f"D{d}: capped tables give the capped value", cap_mism == 0, f"{cap_mism} mismatches")
    c3 = Code(3)
    w3_dp = min_bad_weight(c3, None, 3, fixed_cost=mu_table(3, 3))
    w3_bf = min(mitm_min_bad(column_keys(c3), 2), 3)
    w3_st = min(min_weight(dem_keys(one_round_circuit(3, None, None, sector="X")), 2), 3)
    rep.check("D3: reduction (no blocks) == brute force == Stim == 3", w3_dp == w3_bf == w3_st == 3,
              f"dp={w3_dp} bf={w3_bf} stim={w3_st}")
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
