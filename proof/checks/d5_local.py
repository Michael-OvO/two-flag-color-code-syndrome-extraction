"""Corollary (D5 local criterion) and the danger profile of T8, exhaustively.

For D5 (one weight-8 block, row 7) let eta_5(E) = mu_5(key(E) + (0,1)), the
least number of data errors completing the hook pattern E to a nontrivial
logical.  The reduction theorem with B = 1 gives: S is D5-valid iff
kappa_S(E) >= 5 - eta_5(E) for every E (E = 0 included: eta_5(0) = 5).
Checked against the DP on random and listed schedules.  Reported, all
exhaustive: the danger profile (number of patterns E with each value of
eta_5); for every shell {eta_5 = v} the fraction of its patterns that the
bare toll q_pi already covers (q_pi(E) >= 5 - v), averaged over all 8! orders
pi; and, over all 794,880 listed D5-valid schedules, the number of tight
patterns (kappa_S(E) + eta_5(E) = 5): minimum, mean and maximum.  (The
single-block conditions for D7 and D9 are treated in single_block.py.)"""
import numpy as np

from common import (LOGICAL_KEY, Code, Report, all_perms, base_kappa, canonical_placements, kappa, load_valid,
                    min_bad_weight, mu_table, random_schedules, rng, time_index_matrix)

D = 5
SEED = 79
N_RANDOM = 1000
N_VALID = 300
ALL_ONES = 0xFF


def bare_toll_of_time_patterns() -> np.ndarray:
    """q_id(T) = |boundary(T)|: the number of g with T_g != T_(g-1), T_(-1) = 0."""
    T = np.arange(256)
    bits = (T[:, None] >> np.arange(8)[None, :]) & 1
    previous = np.concatenate([np.zeros((256, 1), dtype=bits.dtype), bits[:, :-1]], axis=1)
    return (bits != previous).sum(axis=1)


def main() -> int:
    report = Report("d5_local")
    gen = rng(SEED)
    placements = canonical_placements()
    code = Code(D)
    eta = np.minimum(mu_table(D, D + 1).astype(np.int64)[code.block_keys(code.w8[0]) ^ LOGICAL_KEY], D)
    profile = {int(v): int((eta == v).sum()) for v in np.unique(eta)}
    report.note("danger profile #{E : eta_5(E) = v}", profile)
    report.check("danger profile {1:10, 2:52, 3:116, 4:76, 5:2}, eta_5 = 5 exactly at E = 0 and E = 1_8",
                 profile == {1: 10, 2: 52, 3: 116, 4: 76, 5: 2}
                 and set(np.flatnonzero(eta == D).tolist()) == {0, ALL_ONES})

    cases = random_schedules(N_RANDOM, gen)
    valid = load_valid(D)
    if valid:
        for i in gen.choice(len(valid), N_VALID, replace=False):
            placement_id, pi = valid[int(i)]
            cases.append((pi, placements[placement_id]))
    mu = mu_table(D, D)
    mismatches = 0
    for pi, seq in cases:
        table = kappa(pi, seq, cap=D)
        locally_valid = bool(np.all(table + eta >= D))
        mismatches += locally_valid != (min_bad_weight(code, table, D, True, mu) >= D)
    report.check("local criterion == reduction-theorem verdict", mismatches == 0,
                 f"{len(cases)} schedules, {mismatches} mismatches")

    # How much of each shell {eta_5 = v} the bare toll covers, exactly, over all 8! orders.
    time_pattern = time_index_matrix(all_perms())               # [order, E] = pi^{-1} E
    bare_toll = bare_toll_of_time_patterns()[time_pattern]      # [order, E] = q_pi(E)
    coverage = {v: round(100 * float(np.mean(bare_toll[:, eta == v] >= D - v)), 2) for v in range(1, D)}
    report.note("exact mean % of shell {eta_5 = v} covered by the bare toll (over all 8! orders)", coverage)
    report.check("shell coverage 75.71 / 91.07 / 97.54 / 100 %", coverage == {1: 75.71, 2: 91.07, 3: 97.54, 4: 100.0},
                 str(coverage))

    if valid:
        orders_of_placement = {}
        for placement_id, pi in valid:
            orders_of_placement.setdefault(placement_id, []).append(pi)
        tight = []
        for placement_id, orders in orders_of_placement.items():
            base = np.minimum(base_kappa(placements[placement_id]), D)
            tables = base[time_index_matrix(np.array(orders, dtype=np.int64))]      # [order, E] = kappa_S(E)
            tight.append((tables + eta[None, :] == D).sum(axis=1))
        tight = np.concatenate(tight)
        statistics = (int(tight.min()), round(float(tight.mean()), 3), int(tight.max()))
        report.note("tight patterns per D5-valid schedule, all 794,880 (min, mean, max)", statistics)
        report.check("every D5-valid schedule is tight on 10..23 patterns (E = 0 included), mean 15.147",
                     len(tight) == 794880 and statistics == (10, 15.147, 23), str(statistics))
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
