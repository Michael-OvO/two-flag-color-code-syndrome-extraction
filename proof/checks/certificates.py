"""Certificate scheme of T5, exercised in Python (Remark: Python version of the scheme).

Invalid schedules: an explicit bad set is extracted from the reduction
theorem (per-block optimal location subsets, the residual flag columns, and
a minimum-weight data realisation of the fixed part) and verified only by
XOR of independently built columns (column_list, explicit propagation):
zero syndrome, zero flags, odd parity, all labels distinct, size = w*(S) < d.
Valid schedules: the independent meet-in-the-middle search over all columns
finds no bad set of fewer than d columns (D5, D7).  D9 invalid witnesses are
verified the same way; exhaustive D9 validity proofs are left to the C++
certification (a meet in the middle below 9 is out of reach in Python)."""
from common import (Code, Report, canonical_placements, column_keys, column_list, dp_witness, kappa, load_valid,
                    min_bad_weight, mitm_min_bad, mu_table, random_schedules, rng)

SEED = 71
N_WITNESSES = ((5, 300), (7, 60), (9, 15))          # (d, invalid schedules whose witness is verified)
CANDIDATES_PER_WITNESS = 4                          # random schedules drawn per wanted invalid schedule
N_VALID = ((5, 100), (7, 10))                       # (d, listed valid schedules searched exhaustively)


def is_bad_set(code: Code, pi, seq, labels) -> bool:
    """Do the labelled columns, all distinct, sum to zero syndrome, clear flags and odd weight?"""
    column = {label: (data, flags) for label, data, flags in column_list(code, pi, seq)}
    data = flags = 0
    for label in labels:
        data ^= column[label][0]
        flags ^= column[label][1]
    return (len(set(labels)) == len(labels) and code.syndrome(data) == 0 and flags == 0
            and data.bit_count() % 2 == 1)


def check_witnesses(report: Report, gen, d: int, n_wanted: int) -> None:
    code = Code(d)
    mu = mu_table(d, d)
    verified = failures = 0
    sizes = {}
    for pi, seq in random_schedules(CANDIDATES_PER_WITNESS * n_wanted, gen):
        w = min_bad_weight(code, kappa(pi, seq, cap=d), d, True, mu)
        if w >= d:
            continue
        labels, witness_size = dp_witness(code, pi, seq, w + 1)
        failures += not (witness_size == w == len(labels) and is_bad_set(code, pi, seq, labels))
        sizes[w] = sizes.get(w, 0) + 1
        verified += 1
        if verified == n_wanted:
            break
    report.check(f"D{d}: explicit bad sets of invalid schedules verified by XOR",
                 failures == 0 and verified == n_wanted,
                 f"{verified} witnesses, sizes {dict(sorted(sizes.items()))}, {failures} failures")


def check_valid(report: Report, gen, d: int, n_schedules: int) -> None:
    valid = load_valid(d)
    if valid is None:
        return
    code = Code(d)
    placements = canonical_placements()
    failures = 0
    for i in gen.choice(len(valid), n_schedules, replace=False):
        placement_id, pi = valid[int(i)]
        failures += mitm_min_bad(column_keys(code, pi, placements[placement_id]), d - 1) != d
    report.check(f"D{d}: valid schedules have no bad set below d (independent MITM)", failures == 0,
                 f"{n_schedules} schedules, {failures} failures")


def main() -> int:
    report = Report("certificates")
    gen = rng(SEED)
    for d, n_wanted in N_WITNESSES:
        check_witnesses(report, gen, d, n_wanted)
    for d, n_schedules in N_VALID:
        check_valid(report, gen, d, n_schedules)
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
