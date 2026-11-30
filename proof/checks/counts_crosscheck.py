"""Theorem T5 (counts): cross-checks of the sweep results and an independent
recount at d = 5, plus a full re-verification of the D7 valid list.

(a) results files: |valid| = 794,880 / 17,664 / 14,592 for d = 5 / 7 / 9;
    restricted to the legacy 714 placements 679,680 / 16,128 / 13,056; the
    non-legacy placements contribute 115,200 (on 40 placements) at D5 and
    1,536 (on 16) at D7 and D9, and these two non-legacy sets are identical;
    nesting D9 <= D7 <= D5 with 3,072 schedules D7-valid but D9-invalid.
(b) independent D5 recount over all 954 x 8! schedules with the exact
    one-block formula w* = min_E kappa(E) + mu_5(key(E) + (0,1)) (reduction
    theorem with B = 1), vectorised over S_8: exact set equality with the
    results file, the full histogram, and the legacy-714 histogram of
    RESEARCH_LOG C4 (2: 1,209,600; 3: 10,198,080; 4: 16,701,120; 5: 679,680).
(c) D7: every listed D7-valid schedule has w*_7 = 7 (min-plus DP, one
    evaluation per distinct capped table), and 3,000 sampled D5-valid
    schedules that are not listed have w*_7 < 7 (schedules outside D5-valid
    are D7-invalid by the lifting lemma)."""
import numpy as np

from common import (LOGICAL_KEY, BlockDP, Code, Report, all_perms, base_kappa, canonical_placements, kappa,
                    legacy_pairs, legacy_sequence, load_valid, mu_table, perm_pattern_matrix, rng)

SEED = 67
# d: (valid schedules, on legacy placements, on non-legacy placements, non-legacy placements with a valid schedule)
EXPECTED_COUNTS = {5: (794880, 679680, 115200, 40), 7: (17664, 16128, 1536, 16), 9: (14592, 13056, 1536, 16)}
EXPECTED_D5_LEGACY_HISTOGRAM = {2: 1209600, 3: 10198080, 4: 16701120, 5: 679680}
N_SAMPLED_D7_INVALID = 3000


def check_result_files(report: Report, valid: dict, legacy_ids: set) -> None:
    """(a); ``valid`` = {d: set of (placement id, pi)}."""
    for d, expected in EXPECTED_COUNTS.items():
        n_valid = len(valid[d])
        n_legacy = sum(placement_id in legacy_ids for placement_id, _ in valid[d])
        new_placements = {placement_id for placement_id, _ in valid[d] if placement_id not in legacy_ids}
        counts = (n_valid, n_legacy, n_valid - n_legacy, len(new_placements))
        report.check(f"D{d}: {expected[0]:,} valid ({expected[1]:,} legacy; {expected[2]:,} on {expected[3]} "
                     f"new placements)", counts == expected, f"{n_valid}, {n_legacy}, {counts[2]} on {counts[3]}")
    report.check("nesting D9 <= D7 <= D5", valid[9] <= valid[7] <= valid[5])
    report.check("3,072 schedules D7-valid but D9-invalid", len(valid[7] - valid[9]) == 3072)
    new7 = {schedule for schedule in valid[7] if schedule[0] not in legacy_ids}
    new9 = {schedule for schedule in valid[9] if schedule[0] not in legacy_ids}
    report.check("the 1,536 non-legacy D7-valid schedules are exactly the non-legacy D9-valid ones "
                 "(same 16 placements)",
                 new7 == new9 and len(new7) == 1536 and len({placement_id for placement_id, _ in new7}) == 16)


def recount_d5(report: Report, placements, legacy_ids: set, listed_valid) -> None:
    """(b): w* of all 954 x 8! schedules of D5 from the one-block formula."""
    d = 5
    code = Code(d)
    mu = mu_table(d, d + 1).astype(np.int64)
    # eta[E] = mu_5(key(E) + (0,1)): the data errors needed to complete the local pattern E to a logical
    eta = np.minimum(mu[code.block_keys(code.w8[0]) ^ LOGICAL_KEY], d)
    perms = all_perms()
    orders = [tuple(order) for order in perms.tolist()]
    # kappa_{pi,P}(pi T) = kappa_{id,P}(T), so the minimum over E runs over time patterns T with E = pi T
    eta_of_time_pattern = eta[perm_pattern_matrix(perms)].astype(np.int8)      # [order, T]
    histogram, legacy_histogram = {}, {}
    valid = set()
    for placement_id, seq in enumerate(placements):
        base = np.minimum(base_kappa(seq), d).astype(np.int8)
        w = np.minimum((eta_of_time_pattern + base[None, :]).min(axis=1), d)   # one value per CNOT order
        values, counts = np.unique(w, return_counts=True)
        for value, count in zip(values.tolist(), counts.tolist()):
            histogram[value] = histogram.get(value, 0) + count
            if placement_id in legacy_ids:
                legacy_histogram[value] = legacy_histogram.get(value, 0) + count
        valid.update((placement_id, orders[i]) for i in np.flatnonzero(w >= d).tolist())
    report.note("D5 histogram of w* over 954 x 8!", dict(sorted(histogram.items())))
    report.check("D5 recount: 794,880 valid",
                 histogram.get(d, 0) == 794880 and sum(histogram.values()) == 954 * 40320)
    report.check("D5 legacy histogram equals C4", legacy_histogram == EXPECTED_D5_LEGACY_HISTOGRAM,
                 str(dict(sorted(legacy_histogram.items()))))
    if listed_valid is not None:
        report.check("D5 recount: exact set equality with the results file", valid == set(listed_valid))


def check_d7_list(report: Report, gen, placements, valid5, valid7) -> None:
    """(c)"""
    d = 7
    dp = BlockDP(Code(d), d, mu_table(d, d))
    value_of_table = {}
    failures = 0
    for placement_id, pi in valid7:
        table = kappa(pi, placements[placement_id], cap=d)
        key = table.astype(np.int8).tobytes()
        if key not in value_of_table:
            value_of_table[key] = dp.min_bad_weight(table)
        failures += value_of_table[key] != d
    report.check("D7: every listed valid schedule has w* = 7", failures == 0,
                 f"{len(valid7)} schedules, {len(value_of_table)} distinct tables, {failures} failures")
    in_valid7 = set(valid7)
    only_valid5 = [schedule for schedule in valid5 if schedule not in in_valid7]
    histogram = {}
    for i in gen.choice(len(only_valid5), N_SAMPLED_D7_INVALID, replace=False):
        placement_id, pi = only_valid5[int(i)]
        w = dp.min_bad_weight(kappa(pi, placements[placement_id], cap=d))
        histogram[w] = histogram.get(w, 0) + 1
    report.check("D7: sampled D5-valid schedules outside the D7 list have w* < 7", d not in histogram,
                 f"{N_SAMPLED_D7_INVALID} schedules, histogram {dict(sorted(histogram.items()))}")


def main() -> int:
    report = Report("counts_crosscheck")
    gen = rng(SEED)
    placements = canonical_placements()
    legacy = {legacy_sequence(i) for i in range(len(legacy_pairs()))}
    legacy_ids = {placement_id for placement_id, seq in enumerate(placements) if seq in legacy}
    listed = {d: load_valid(d) for d in (5, 7, 9)}
    if all(schedules is not None for schedules in listed.values()):
        check_result_files(report, {d: set(schedules) for d, schedules in listed.items()}, legacy_ids)
    else:
        report.note("results files", "absent (part (a) skipped)")
    recount_d5(report, placements, legacy_ids, listed[5])
    if listed[7] is not None:
        check_d7_list(report, gen, placements, listed[5], listed[7])
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
