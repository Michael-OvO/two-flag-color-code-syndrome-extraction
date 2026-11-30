"""Proposition (Z-sector duality).

(a) Index-level identity: in the Hadamard-dual Z-check gadget with the same
event order, a Z fault on the syndrome ancilla just before event k has Z-sector
effect (data Z part, Z-check flag flips) equal to the X-sector location column
sigma_k of the X-check gadget; with the reversed event order it equals the
reversed gadget's column.
(b) Reversal of any gadget maps its column sigma_k to sigma_(m-k) + (h_j, 0),
and K(h_j, 0) = 0; the multiset of column keys is therefore unchanged when the
weight-8 gadgets, or all gadgets, are reversed (D5, D7, 200 schedules each).
(c) Consequently w*_Z(S) = w*_X(S): computed on the physical circuit from the
Z-sector effects of all single faults (exact meet in the middle), for both
the same-order and the reversed-order Z-check gadgets, and compared with the
X-sector value of the reduction theorem."""
from common import (Code, REVERSAL, Report, W4_EVENTS, build_round, canonical_placements, column_keys, events, kappa,
                    load_valid, min_bad_weight, mitm_min_bad, mu_table, random_schedules, rng, suffix_columns)
from fault_mapping import split_effect

SEED = 13
N_D5_RANDOM = 8
N_D5_VALID = 4
N_KEY_MULTISET = ((5, 200), (7, 200))       # (d, random schedules)
N_D7_RANDOM = 1


def z_sector_keys(code: Code, circuit) -> list[int]:
    """The distinct nonzero Z-sector keys ((syndrome | Z-check flags << r) << 1) | parity of all single faults."""
    keys = set()
    for _, fault in circuit.single_faults(data_qubits=range(code.n), paulis="full"):
        _, (data, flags) = split_effect(circuit, code.n, fault)
        keys.add(((code.syndrome(data) | (flags << code.r)) << 1) | (data.bit_count() & 1))
    keys.discard(0)
    return sorted(keys)


def w_star_z(code: Code, circuit) -> int:
    """w*_Z capped at d, from the Z-sector effects of all single faults."""
    return min(mitm_min_bad(z_sector_keys(code, circuit), code.d - 1), code.d)


def n_index_mismatches(code: Code, pi, seq, zrev: bool) -> int:
    """(a): the ancilla-Z faults of the Z-check gadgets whose effect is not the corresponding column."""
    circuit, _ = build_round(code, pi, seq, z_events_reversed=zrev)
    mismatches = 0
    for row in range(code.r):
        gadget = circuit.gadgets[("Z", row)][0]
        if len(code.checks[row]) == 4:
            gadget_events = list(W4_EVENTS)
            first_flag = code.w4.index(row)
        else:
            gadget_events = list(events(pi, seq))
            first_flag = len(code.w4) + 2 * code.w8.index(row)
        if zrev:
            gadget_events = gadget_events[::-1]
        for k, (data, flags) in enumerate(suffix_columns(gadget_events)):
            after_op = gadget["prep"] if k == 0 else gadget["cx"][k - 1]
            _, z_effect = split_effect(circuit, code.n, (after_op + 1, 0, 1 << gadget["anc"]))
            expected_flags = sum(1 << (first_flag + f) for f in range(2) if flags >> f & 1)
            mismatches += z_effect != (code.embed(row, data), expected_flags)
    return mismatches


def with_listed_valid(gen, cases: list, d: int, n_valid: int) -> list:
    """``cases`` followed by ``n_valid`` listed valid schedules of D_d (if the list is present)."""
    placements = canonical_placements()
    valid = load_valid(d)
    if valid:
        for i in gen.choice(len(valid), n_valid, replace=False):
            placement_id, pi = valid[int(i)]
            cases.append((pi, placements[placement_id]))
    return cases


def check_d5(report: Report, gen) -> None:
    code = Code(5)
    cases = with_listed_valid(gen, random_schedules(N_D5_RANDOM, gen), 5, N_D5_VALID)
    mismatches = sum(n_index_mismatches(code, pi, seq, zrev) for pi, seq in cases for zrev in (False, True))
    report.check("D5 index-level identity (same order and reversed)", mismatches == 0,
                 f"{len(cases)} schedules x 2 variants, {mismatches} mismatching ancilla-Z columns")
    mu = mu_table(5, 5)
    mismatches = 0
    for pi, seq in cases:
        w_x = min_bad_weight(code, kappa(pi, seq), 5, fixed_cost=mu)
        for zrev in (False, True):
            circuit, _ = build_round(code, pi, seq, z_events_reversed=zrev)
            mismatches += w_star_z(code, circuit) != w_x
    report.check("D5 w*_Z == w*_X (same order and reversed Z gadgets)", mismatches == 0,
                 f"{2 * len(cases)} comparisons, {mismatches} mismatches")


def check_key_multiset(report: Report, gen, d: int, n_schedules: int) -> None:
    """(b): sigma'_k = sigma_(m-k) + (h_j, 0) and K(h_j, 0) = 0, so reversing gadgets permutes the column keys."""
    code = Code(d)
    changed_w8 = changed_all = 0
    for pi, seq in random_schedules(n_schedules, gen):
        keys = sorted(column_keys(code, pi, seq))
        reversed_pi, reversed_seq = tuple(pi[i] for i in REVERSAL), seq[::-1]
        changed_w8 += sorted(column_keys(code, reversed_pi, reversed_seq)) != keys
        changed_all += sorted(column_keys(code, reversed_pi, reversed_seq, W4_EVENTS[::-1])) != keys
    report.check(f"D{d}: column-key multiset unchanged by reversing the weight-8 gadgets / all gadgets",
                 changed_w8 == 0 and changed_all == 0,
                 f"{n_schedules} schedules, {changed_w8} / {changed_all} mismatches")


def check_d7(report: Report, gen) -> None:
    code = Code(7)
    placements = canonical_placements()
    cases = random_schedules(N_D7_RANDOM, gen)
    valid = load_valid(7)
    if valid:
        placement_id, pi = valid[int(gen.integers(len(valid)))]
        cases.append((pi, placements[placement_id]))
    mu = mu_table(7, 7)
    for pi, seq in cases:
        w_x = min_bad_weight(code, kappa(pi, seq), 7, fixed_cost=mu)
        circuit, _ = build_round(code, pi, seq, z_events_reversed=True)
        mismatches = n_index_mismatches(code, pi, seq, True)
        w_z = w_star_z(code, circuit)
        report.check(f"D7 {seq} {''.join(map(str, pi))} reversed Z gadgets: identity and w*_Z == w*_X",
                     mismatches == 0 and w_z == w_x, f"w*_X={w_x} w*_Z={w_z} index mismatches={mismatches}")


def main() -> int:
    report = Report("duality")
    gen = rng(SEED)
    check_d5(report, gen)
    for d, n_schedules in N_KEY_MULTISET:
        check_key_multiset(report, gen, d, n_schedules)
    check_d7(report, gen)
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
