"""Lemma (noiseless round) and Theorem T6 on physical Stim circuits with
CNOT-level interleavings (independent builder, stimlib).

Memory experiment of Assumption as:memory (Z memory, X sector): noisy data
preparation, R noisy rounds (fresh ancillas and flags, the same interleaving
in every round), noisy readout; detectors D_{t,k} = m_{t,k} + m_{t-1,k},
every X-check flag outcome and D_fin,k = (H r)_k + m_{R,k}; observable =
readout parity.  Full depolarizing noise (DEPOLARIZE1 after resets and on
the data at the start of every round, DEPOLARIZE2 after every CNOT,
measurement flips), optionally idle noise on every qubit not acted on in a
CNOT step.

(a) Determinism (Lemma noiseless round): the noiseless circuit has
    deterministic detectors and observable iff the crossing condition of
    Assumption as:rounds holds (for every X-check row j and Z-check row k
    the number of shared qubits whose Z-check CNOT precedes their X-check
    CNOT is even).  Tested on CNOT-level interleavings: a Z-check gadget run
    inside an X-check gadget after every possible number of its CNOTs
    ('pair'), and random CNOT-level interleavings of all gadgets; Stim
    raises on nondeterministic detectors.
(b) T6(a): for every interleaving satisfying the condition, no undetectable
    logical fault set has fewer than w*(S) faults (exact meet in the middle
    over the hyperedge DEM; d_circ <= d always, by a data logical).
(c) T6(b), (c): equality d_circ = w*(S) for sub-round orders (XZ, ZX), also
    with reversed or flagless Z-check gadgets (the X-sector result does not
    depend on the Z-check gadgets); equality is also reported for whole-gadget
    orders (alt, random order of gadgets) and valid CNOT-level interleavings,
    where T6 claims only the lower bound.
D3 and D5 (valid and invalid schedules), R = 1, 2."""
from common import (Code, Report, canonical_placements, kappa, load_valid, min_bad_weight, mu_table,
                    random_schedules, rng)
from stimlib import crossing_ok, dem_keys, is_deterministic, memory_circuit, min_weight, round_layout

SEED = 83
ROUNDS = (1, 2)
SUB_ROUND_ORDERS = ("XZ", "ZX")
N_ROWS = {3: 3, 5: 8}
# The 'pair' interleavings run a Z-check gadget inside the X-check gadget of this row: the largest check of
# the code (the weight-8 check of D5, a weight-4 check of D3), which has this many CNOTs (flags included).
HOST_ROW = {3: 2, 5: 7}
HOST_CNOTS = {3: 6, 5: 12}
N_RANDOM_INTERLEAVINGS = 6                  # per schedule and number of rounds, in (a)
N_VALID_PAIRS = 2                           # 'pair' interleavings added to the variants of (b)
N_SCHEDULES_A = 3
N_VALID_SCHEDULES = 3
INVALID_SCHEDULES_WANTED = {2: 2, 3: 2, 4: 2}       # {w*: number of D5 schedules} for (b), (c)
N_CANDIDATES = 400                          # random schedules searched for the invalid ones


def check_determinism(report: Report, gen) -> None:
    """(a)"""
    agreements = total = nondeterministic = 0

    def compare(d, pi, seq, rounds, **interleaving):
        nonlocal agreements, total, nondeterministic
        circuit, layouts = memory_circuit(d, pi, seq, rounds, p=0, **interleaving)
        deterministic = is_deterministic(circuit)
        agreements += crossing_ok(*layouts[0]) == deterministic
        nondeterministic += not deterministic
        total += 1

    cases = [(None, None, 3)] + [(pi, seq, 5) for pi, seq in random_schedules(N_SCHEDULES_A, gen)]
    for pi, seq, d in cases:
        for rounds in ROUNDS:
            for guest_row in range(N_ROWS[d]):
                for cut in range(HOST_CNOTS[d] + 1):
                    compare(d, pi, seq, rounds, order="pair", pair=(HOST_ROW[d], guest_row, cut))
            for seed in range(N_RANDOM_INTERLEAVINGS):
                compare(d, pi, seq, rounds, order="random", seed=seed)
    report.check("noiseless detectors deterministic <=> crossing condition (CNOT-level interleavings)",
                 agreements == total,
                 f"{total} circuits (D3, D5; R = 1, 2), {nondeterministic} nondeterministic, "
                 f"{total - agreements} disagreements")


def distance_cases(gen) -> list[tuple]:
    """(pi, seq, d, w*) for (b), (c): D3, listed D5-valid schedules, and random
    D5 schedules with the wanted values of w*."""
    placements = canonical_placements()
    code = Code(5)
    mu = mu_table(5, 5)
    cases = [(None, None, 3, 3)]
    valid = load_valid(5)
    if valid:
        for i in gen.choice(len(valid), N_VALID_SCHEDULES, replace=False):
            placement_id, pi = valid[int(i)]
            cases.append((pi, placements[placement_id], 5, 5))
    wanted = dict(INVALID_SCHEDULES_WANTED)
    for pi, seq in random_schedules(N_CANDIDATES, gen):
        w = min_bad_weight(code, kappa(pi, seq, cap=5), 5, True, mu)
        if wanted.get(w, 0) > 0:
            wanted[w] -= 1
            cases.append((pi, seq, 5, w))
        if not any(wanted.values()):
            break
    return cases


def valid_pair_interleavings(d, pi, seq) -> list[tuple]:
    """The first N_VALID_PAIRS 'pair' interleavings (guest row >= 1, cut strictly
    inside the host gadget) that satisfy the crossing condition."""
    pairs = []
    for guest_row in range(1, N_ROWS[d]):
        for cut in range(1, HOST_CNOTS[d]):
            pair = (HOST_ROW[d], guest_row, cut)
            if crossing_ok(*round_layout(d, pi, seq, "pair", pair=pair)):
                pairs.append(pair)
                if len(pairs) == N_VALID_PAIRS:
                    return pairs
    return pairs


def check_distance(report: Report, gen) -> None:
    """(b), (c)"""
    below_w = sub_round_unequal = 0
    n_circuits = n_sub_round = n_other = other_equal = 0
    histogram = {}
    for case, (pi, seq, d, w) in enumerate(distance_cases(gen)):
        histogram[w] = histogram.get(w, 0) + 1
        for rounds in ROUNDS:
            variants = [("XZ", {}), ("ZX", {}), ("XZ", dict(zrev=True)), ("ZX", dict(z_flags=False)),
                        ("alt", {}), ("perm", dict(seed=case + 10 * rounds))]
            variants += [("pair", dict(pair=pair)) for pair in valid_pair_interleavings(d, pi, seq)]
            for variant, (order, options) in enumerate(variants):
                idle = variant == 1 and case % 2 == 0
                circuit, layouts = memory_circuit(d, pi, seq, rounds, order=order, idle=idle, **options)
                assert crossing_ok(*layouts[0])
                d_circ = min(min_weight(dem_keys(circuit), d - 1), d)
                n_circuits += 1
                below_w += d_circ < w
                if order in SUB_ROUND_ORDERS:
                    n_sub_round += 1
                    sub_round_unequal += d_circ != w
                else:
                    n_other += 1
                    other_equal += d_circ == w
    report.note("schedules by w*", dict(sorted(histogram.items())))
    report.check("T6(a): d_circ >= w*(S) for every tested interleaving satisfying the crossing condition",
                 below_w == 0, f"{n_circuits} circuits, {below_w} failures")
    report.check("T6(b),(c): d_circ = w*(S) under sub-rounds (also reversed / flagless Z-check gadgets, idle noise)",
                 sub_round_unequal == 0, f"{n_sub_round} circuits, {sub_round_unequal} failures")
    report.note("equality d_circ = w* for whole-gadget orders and valid CNOT-level interleavings",
                f"{other_equal} of {n_other}")


def main() -> int:
    report = Report("multiround_stim")
    gen = rng(SEED)
    check_determinism(report, gen)
    check_distance(report, gen)
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
