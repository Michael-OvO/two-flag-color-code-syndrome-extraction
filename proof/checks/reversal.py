"""Theorem T3(a) (time reversal) and the steps of its proof (Lemmas reversed
columns and complement).

Reversal maps the schedule (pi, P) to (pi o r, rev P), r(g) = 7 - g: the
event sequence is run backwards.  Checked:
(a) column relation: sigma'_0 = sigma_0 and sigma'_k = sigma_{m-k} + (1_8, 0)
    for 1 <= k < m, for all 2970 labelled strings (pi = id and a random pi);
(b) min(kappa', kappa' o c) = min(kappa, kappa o c), c(E) = E + 1_8, for all
    2970 labelled placements at pi = id (tables built directly from the
    columns).  By T2(a), kappa_{rev(pi,P)} = kappa_{rev(id,P)} o Pi_pi^{-1} and
    kappa_{pi,P} = kappa_{id,P} o Pi_pi^{-1}, and c commutes with Pi_pi^{-1},
    so this finite check covers every (pi, P); random (pi, P) corroborate;
(c) key_b(E + 1_8) = key_b(E) for every weight-8 block of D5, D7, D9;
(d) the per-key minima of kappa and kappa' agree on every block of D5, D7,
    D9 (all 954 placements, one random pi each; (b) and (c) already imply it
    for every pi, by the proof of T3(a));
(e) w* agrees on sampled D5, D7, D9 schedules;
(f) reversal is a fixed-point-free involution of the 954 x 8! schedules;
(g) the valid sets in twoflag/results are closed under reversal (if present).
It also reports how many placements have kappa' != kappa pointwise (915 of
954 at pi = id) and that kappa' = kappa o c never holds, which is why the
symmetry is stated for key minima and not for tables."""
import numpy as np

from common import (IDENTITY, REVERSAL, Code, Report, all_perms, canonical, canonical_placements, events,
                    kappa, kappa_direct, labelled_strings, load_valid, min_bad_weight, mu_table, per_key_min,
                    random_schedules, reverse_string, rng, suffix_columns)

SEED = 43
ALL_ONES = 0xFF
COMPLEMENT = np.arange(256) ^ ALL_ONES      # c: E -> E + 1_8
N_RANDOM = 400
W_STAR_SAMPLES = ((5, 1000), (7, 60), (9, 6))       # (d, random schedules)


def reverse(pi, seq):
    """The reversed schedule (pi o r, rev P); its string need not be canonical."""
    return tuple(pi[i] for i in REVERSAL), reverse_string(seq)


def reversed_placement(seq: str) -> str:
    """The placement of the reversed gadget."""
    return canonical(reverse_string(seq))


def modulo_complement(table: np.ndarray) -> np.ndarray:
    """min(kappa, kappa o c)."""
    return np.minimum(table, table[COMPLEMENT])


def check_columns(report: Report, gen) -> None:
    """(a)"""
    event_failures = column_failures = 0
    for seq in labelled_strings():
        for pi in (IDENTITY, tuple(int(x) for x in gen.permutation(8))):
            gadget_events, reversed_events = events(pi, seq), events(*reverse(pi, seq))
            event_failures += reversed_events != gadget_events[::-1]
            columns, reversed_columns = suffix_columns(gadget_events), suffix_columns(reversed_events)
            m = len(columns)
            column_failures += not (reversed_columns[0] == columns[0] and all(
                reversed_columns[k] == (columns[m - k][0] ^ ALL_ONES, columns[m - k][1]) for k in range(1, m)))
    report.check("events of the reversed schedule = reversed events", event_failures == 0,
                 f"{event_failures} failures")
    report.check("sigma'_0 = sigma_0, sigma'_k = sigma_(m-k) + (1_8,0)", column_failures == 0,
                 f"2970 strings x 2 orders, {column_failures} failures")


def check_tables(report: Report, gen) -> None:
    """(b), and how the tables themselves differ."""
    failures = 0
    for seq in labelled_strings():
        table = kappa_direct(IDENTITY, seq)
        reversed_table = kappa_direct(REVERSAL, reverse_string(seq))
        failures += not np.array_equal(modulo_complement(table), modulo_complement(reversed_table))
    report.check("min(kappa', kappa' o c) == min(kappa, kappa o c), all 2970 labelled placements (pi = id)",
                 failures == 0, f"{failures} failures")
    n_different = n_equal_to_complement = 0
    for seq in canonical_placements():
        table = kappa_direct(IDENTITY, seq)
        reversed_table = kappa_direct(REVERSAL, reverse_string(seq))
        n_different += not np.array_equal(table, reversed_table)
        n_equal_to_complement += np.array_equal(reversed_table, table[COMPLEMENT])
    report.note("placements with kappa_{omega,P^R} != kappa_{id,P} pointwise", n_different)
    report.check("kappa_{omega,P^R} != kappa_{id,P} for 915 of the 954 P, and kappa_{omega,P^R} = kappa_{id,P} o c "
                 "for none", n_different == 915 and n_equal_to_complement == 0,
                 f"{n_different} differ, {n_equal_to_complement} equal to kappa o c")
    failures = 0
    for pi, seq in random_schedules(N_RANDOM, gen):
        table, reversed_table = kappa_direct(pi, seq), kappa_direct(*reverse(pi, seq))
        failures += not np.array_equal(modulo_complement(table), modulo_complement(reversed_table))
    report.check("same identity for random (pi, P)", failures == 0, f"{N_RANDOM} schedules, {failures} failures")


def check_keys(report: Report, gen) -> None:
    """(c), (d)"""
    for d in (5, 7, 9):
        code = Code(d)
        report.check(f"D{d}: key_b(E + 1_8) == key_b(E) on all {len(code.w8)} blocks",
                     all(np.array_equal(code.block_keys(row), code.block_keys(row)[COMPLEMENT]) for row in code.w8))
    for d in (5, 7, 9):
        code = Code(d)
        failures = 0
        for seq in canonical_placements():
            pi = tuple(int(x) for x in gen.permutation(8))
            reversed_pi, reversed_seq = reverse(pi, seq)
            table = kappa(pi, seq, cap=d)
            reversed_table = kappa(reversed_pi, canonical(reversed_seq), cap=d)
            for row in code.w8:
                keys = code.block_keys(row)
                failures += per_key_min(table, keys) != per_key_min(reversed_table, keys)
        report.check(f"D{d}: per-key minima of kappa and kappa' agree", failures == 0,
                     f"954 placements x {len(code.w8)} blocks, {failures} failures")


def check_w_star(report: Report, gen) -> None:
    """(e)"""
    for d, n_schedules in W_STAR_SAMPLES:
        code = Code(d)
        mu = mu_table(d, d)
        mismatches = 0
        histogram = {}
        for pi, seq in random_schedules(n_schedules, gen):
            reversed_pi, reversed_seq = reverse(pi, seq)
            w = min_bad_weight(code, kappa(pi, seq, cap=d), d, True, mu)
            w_reversed = min_bad_weight(code, kappa(reversed_pi, canonical(reversed_seq), cap=d), d, True, mu)
            mismatches += w != w_reversed
            histogram[w] = histogram.get(w, 0) + 1
        report.check(f"D{d}: w*(S) == w*(rev S)", mismatches == 0,
                     f"{n_schedules} schedules, {mismatches} mismatches, values {dict(sorted(histogram.items()))}")


def check_involution(report: Report) -> None:
    """(f), (g)"""
    placements = canonical_placements()
    placement_id = {seq: i for i, seq in enumerate(placements)}
    report.check("reversal is an involution of the 954 placements",
                 all(reversed_placement(reversed_placement(seq)) == seq and reversed_placement(seq) in placement_id
                     for seq in placements))
    perms = all_perms()
    report.check("pi o r != pi for all 40320 pi (fixed-point free on schedules)",
                 bool(np.all(np.any(perms[:, ::-1] != perms, axis=1))))
    for d in (5, 7, 9):
        valid = load_valid(d)
        if valid is None:
            report.note(f"D{d} valid set", "absent (skipped)")
            continue
        valid_set = set(valid)
        images = [(placement_id[reversed_placement(placements[i])], pi[::-1]) for i, pi in valid]
        n_fixed = sum(image == schedule for image, schedule in zip(images, valid))
        report.check(f"D{d}: valid set closed under reversal, no fixed points",
                     set(images) == valid_set and n_fixed == 0 and len(valid_set) % 2 == 0,
                     f"{len(valid_set)} valid, {len(valid_set) // 2} reversal pairs")


def main() -> int:
    report = Report("reversal")
    gen = rng(SEED)
    check_columns(report, gen)
    check_tables(report, gen)
    check_keys(report, gen)
    check_w_star(report, gen)
    check_involution(report)
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
