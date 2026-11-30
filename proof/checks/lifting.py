"""Lemma (lifting) and the nesting results of T8.

With eta_d(E; b) = mu_d(key_b(E) + (0,1)) for a local pattern E on block b:
(a) eta_7(E; D7 row 2) <= eta_5(E; D5 row 7) + 2 for all 256 E (it fails
    for D7 rows 4 and 6, also checked);
(b) eta_9(E; D9 row 2) <= eta_5(E; D5 row 7) + 4 for all 256 E;
hence a D5 violation kappa(E) + eta_5(E) <= 4 gives a D7 (resp. D9) bad set
of size <= 6 (resp. <= 8): D7-valid <= D5-valid and D9-valid <= D5-valid.
(c) single-block D7 -> D9 lifting: eta_9(E; row b) <= eta_7(E; row b) + 2 for
    the rows b = 2, 4, 6 (D9 rows 0-11 are the D7 rows 0-11), all 256 E; with
    the single-block sufficiency of single_block.py this gives D9 <= D7;
(d) the multi-block analogue mu_9(l + sum_b key9_b(E_b)) <= mu_7(l + sum_b
    key7_b(E_b)) + 2 over all pattern tuples (E_b) on the block subsets
    {2,4}, {2,6}, {4,6}, {2,4,6}: the numbers of violating tuples are
    counted (it holds only on {2,4});
(e) the inclusions on the results sets (if present)."""
import numpy as np

from common import LOGICAL_KEY, Code, Report, load_valid, mu_table

D5_BLOCK = 7                # the weight-8 row of D5
SHARED_BLOCKS = (2, 4, 6)   # the weight-8 rows of D7, which are also rows of D9
# mu_d is needed exactly on the keys looked up; these caps exceed every value that occurs
MU_CAP = {5: 8, 7: 10, 9: 12}
EXPECTED_MULTIBLOCK_VIOLATIONS = {"2+4": 0, "2+6": 16, "4+6": 976, "2+4+6": 75776}


def eta(d: int, row: int) -> np.ndarray:
    """eta_d(E; row) for all 256 patterns E."""
    mu = mu_table(d, MU_CAP[d]).astype(np.int64)
    return mu[Code(d).block_keys(row) ^ LOGICAL_KEY]


def check_single_block(report: Report) -> None:
    """(a), (b), (c)"""
    eta5, eta7, eta9 = eta(5, D5_BLOCK), eta(7, 2), eta(9, 2)
    report.check("eta_7(E; D7 row 2) <= eta_5(E; D5 row 7) + 2, all 256 E", bool(np.all(eta7 <= eta5 + 2)),
                 f"max slack {int((eta5 + 2 - eta7).max())}, equality on {int((eta7 == eta5 + 2).sum())} patterns")
    report.check("eta_9(E; D9 row 2) <= eta_5(E; D5 row 7) + 4, all 256 E", bool(np.all(eta9 <= eta5 + 4)),
                 f"equality on {int((eta9 == eta5 + 4).sum())} patterns")
    report.check("equality in both inequalities on 220 patterns",
                 int((eta7 == eta5 + 2).sum()) == 220 and int((eta9 == eta5 + 4).sum()) == 220)
    report.check("D9 rows 0-11 have the supports of D7 rows 0-11", Code(9).checks[:12] == Code(7).checks[:12])
    report.check("single-block D7 -> D9 lifting eta_9(E;b) <= eta_7(E;b) + 2 on rows 2, 4, 6",
                 all(bool(np.all(eta(9, row) <= eta(7, row) + 2)) for row in SHARED_BLOCKS))
    lifts_from_d5 = {row: bool(np.all(eta(7, row) <= eta5 + 2)) for row in (4, 6)}
    report.check("D5 -> D7 lifting fails on D7 rows 4 and 6 (the row choice in (a) matters)",
                 lifts_from_d5 == {4: False, 6: False}, str(lifts_from_d5))


def check_multi_block(report: Report) -> None:
    """(d)"""
    code7, code9 = Code(7), Code(9)
    mu7 = mu_table(7, MU_CAP[7]).astype(np.int64)
    mu9 = mu_table(9, MU_CAP[9]).astype(np.int64)
    violations = {}
    for blocks in ((2, 4), (2, 6), (4, 6), (2, 4, 6)):
        # the key of every pattern tuple on these blocks, in D7 and in D9
        keys7 = np.zeros(1, dtype=np.int64)
        keys9 = np.zeros(1, dtype=np.int64)
        for row in blocks:
            keys7 = (keys7[:, None] ^ code7.block_keys(row)[None, :]).ravel()
            keys9 = (keys9[:, None] ^ code9.block_keys(row)[None, :]).ravel()
        violations["+".join(map(str, blocks))] = int(np.sum(mu9[keys9 ^ LOGICAL_KEY] > mu7[keys7 ^ LOGICAL_KEY] + 2))
    report.note("multi-block D7 -> D9 lifting: violating pattern tuples", violations)
    report.check("multi-block lifting violations 0 / 16 / 976 / 75,776 on {2,4} / {2,6} / {4,6} / {2,4,6}",
                 violations == EXPECTED_MULTIBLOCK_VIOLATIONS, str(violations))


def check_result_files(report: Report) -> None:
    """(e)"""
    listed = {d: load_valid(d) for d in (5, 7, 9)}
    if any(schedules is None for schedules in listed.values()):
        return
    valid = {d: set(schedules) for d, schedules in listed.items()}
    report.check("results: D7-valid <= D5-valid and D9-valid <= D5-valid (theorem)",
                 valid[7] <= valid[5] and valid[9] <= valid[5])
    report.check("results: D9-valid <= D7-valid", valid[9] <= valid[7], f"{len(valid[7] - valid[9])} in D7 only")


def main() -> int:
    report = Report("lifting")
    check_single_block(report)
    check_multi_block(report)
    check_result_files(report)
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
