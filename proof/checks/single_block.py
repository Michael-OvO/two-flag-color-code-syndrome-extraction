"""Computational fact (single-block sufficiency) and the nesting D9 <= D7 of T8.

For a block b of D_d let eta_d(E; b) = mu_d(key_b(E) + (0,1)).  Putting E on
one block and 0 on the others in the reduction theorem gives the necessary
single-block conditions kappa_S(E) >= d - eta_d(E; b) for every block b and
every E.  This script evaluates them exhaustively over all 954 x 8!
schedules of S (one evaluation per distinct base table, vectorised over S_8)
for d = 7 (blocks 2, 4, 6) and d = 9 (blocks 2, 4, 6, 12, 13, 14) and checks:
  (a) the schedules passing them are exactly the listed D7-valid (17,664)
      and D9-valid (14,592) schedules (sufficiency on S, a computational
      fact; the converse direction is the reduction theorem);
  (b) every schedule passing the D9 conditions passes the D7 conditions
      (implied by the lifting lemma on rows 2, 4, 6);
  (c) the histogram of the single-block minimum over S for D7 (reported, and
      compared with the certified minimum-weight histogram if the
      certification summary is present: multi-block bad sets lower w* of
      many invalid schedules but never cross the threshold d)."""
import json

import numpy as np

from common import (LOGICAL_KEY, REPO, Code, Report, all_perms, base_kappa, canonical_placements, load_valid, mu_table,
                    perm_pattern_matrix)

CERTIFICATE_SUMMARY = REPO / "certify" / "results" / "certificate_summary.json"


def single_block_minimum(base_table: np.ndarray, eta_of_time_pattern: list, d: int) -> np.ndarray:
    """For every CNOT order pi: min(d, min over blocks b and patterns E of
    kappa_{pi,P}(E) + eta_d(E; b)), given the base table of P.

    kappa_{pi,P}(pi T) = kappa_{id,P}(T), so the minimum runs over time
    patterns T with E = pi T; ``eta_of_time_pattern[b][order, T]`` = eta_d(pi T; b)."""
    base = np.minimum(base_table, d).astype(np.int8)
    minimum = np.full(len(eta_of_time_pattern[0]), d, dtype=np.int8)
    for eta in eta_of_time_pattern:
        np.minimum(minimum, (eta + base[None, :]).min(axis=1), out=minimum)
    return minimum


def evaluate(d: int, placements_of_table: dict, perms: np.ndarray, local_pattern: np.ndarray):
    """(schedules passing every single-block condition of D_d, histogram of the
    single-block minimum over all schedules)."""
    code = Code(d)
    mu = mu_table(d, d + 1)
    eta_of_time_pattern = [np.minimum(mu[code.block_keys(row) ^ LOGICAL_KEY], d)[local_pattern].astype(np.int8)
                           for row in code.w8]
    orders = [tuple(order) for order in perms.tolist()]
    passing = set()
    histogram = {}
    for table_bytes, placement_ids in placements_of_table.items():
        minimum = single_block_minimum(np.frombuffer(table_bytes, dtype=np.int16), eta_of_time_pattern, d)
        values, counts = np.unique(minimum, return_counts=True)
        for value, count in zip(values.tolist(), counts.tolist()):
            histogram[value] = histogram.get(value, 0) + count * len(placement_ids)
        passing_orders = [orders[i] for i in np.flatnonzero(minimum >= d).tolist()]
        passing.update((placement_id, order) for placement_id in placement_ids for order in passing_orders)
    return passing, dict(sorted(histogram.items()))


def compare_with_certificate(report: Report, histogram7: dict) -> None:
    """(c): the single-block minimum against the certified minimum weights at D7."""
    if not CERTIFICATE_SUMMARY.exists():
        return
    certificate = json.loads(CERTIFICATE_SUMMARY.read_text())
    certified = certificate["distances"]["7"].get("supplementary_minimum_witnesses", {}).get(
        "min_weight_histogram_invalid")
    if not certified:
        return
    certified = {int(weight): count for weight, count in certified.items()}
    report.note("D7 certified minimum-weight histogram of the invalid schedules", dict(sorted(certified.items())))
    single_block = {value: count for value, count in histogram7.items() if value < 7}
    report.check("D7: both histograms cover the same 38,447,616 invalid schedules",
                 sum(certified.values()) == sum(single_block.values()) == 954 * 40320 - 17664)
    report.check("D7: multi-block bad sets lower w* for some invalid schedules (histograms differ)",
                 certified != single_block)


def main() -> int:
    report = Report("single_block")
    perms = all_perms()
    local_pattern = perm_pattern_matrix(perms)          # [order, T] = pi T, the local pattern of the time pattern T
    placements_of_table = {}
    for placement_id, seq in enumerate(canonical_placements()):
        placements_of_table.setdefault(base_kappa(seq).astype(np.int16).tobytes(), []).append(placement_id)
    report.note("distinct base tables", len(placements_of_table))
    passing, histograms = {}, {}
    for d in (7, 9):
        passing[d], histograms[d] = evaluate(d, placements_of_table, perms, local_pattern)
        report.note(f"D{d}: histogram of the single-block minimum over S (capped at {d})", histograms[d])
        valid = load_valid(d)
        if valid is None:
            report.check(f"D{d} valid list present", False)
            continue
        report.check(f"D{d}: schedules passing the single-block conditions == valid schedules",
                     passing[d] == set(valid),
                     f"{len(passing[d])} pass, {len(valid)} valid, {len(passing[d] - set(valid))} pass but invalid")
    report.check("D9 single-block conditions imply the D7 ones (lifting on rows 2, 4, 6)", passing[9] <= passing[7])
    compare_with_certificate(report, histograms[7])
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
