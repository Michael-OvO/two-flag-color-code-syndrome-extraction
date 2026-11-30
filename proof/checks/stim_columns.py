"""Proposition (column model), sector reduction, duality and Corollary D(S) = w*(S)
on physical Stim circuits built independently of the column model (stimlib).

For each schedule the one-round ("aligned syndromes") model is built in Stim
for both sectors: X sector = data |0>, one noisy round, perfect Z readout,
detectors = X-check flags + rows of H on the readout, observable = readout
parity; Z sector = the Hadamard dual with the paper's Z-check gadgets (not a
Hadamard-conjugated copy) and the Z-check flags as detectors.  Noise: full
depolarizing (DEPOLARIZE1 after resets, DEPOLARIZE2 after every CNOT,
measurement flips), with and without data errors at the start of the round,
with and without idle noise.  The exact minimum weight of an undetectable
logical fault set (meet in the middle over the hyperedge DEM) is compared
with w*(S) from the reduction theorem.  Variants (cycled over the cases):
  * round orders XZ, ZX, alt, a random order of whole gadgets, and random
    CNOT-level interleavings of all X- and Z-check gadgets, including ones
    that violate the crossing condition of Assumption as:rounds (the
    one-round model does not use the ancilla outcomes, so it is unaffected);
  * Z-check gadgets with the reversed event order (Z sector: D_Z = w*(S) by
    the K-invariance argument of Proposition duality), and Z-check gadgets
    without flags (X sector: unchanged by Lemma fault(v));
  * idle noise on every qubit not acted on in each CNOT step (remark on idle
    locations).
D3 exactly; D5 random and valid schedules; D7 random and valid schedules."""
from common import (Code, Report, canonical_placements, kappa, load_valid, min_bad_weight, mu_table,
                    random_schedules, rng)
from stimlib import crossing_ok, dem_keys, min_weight, one_round_circuit, round_layout

SEED = 97
ROUND_ORDERS = ("XZ", "ZX", "alt", "perm", "random")
# (sector, options of the Z-check gadgets): the four circuits built for every schedule
CIRCUIT_VARIANTS = (("X", {}), ("Z", {}), ("Z", dict(zrev=True)), ("X", dict(z_flags=False)))
# (d, random schedules, listed valid schedules, idle noise on every n-th case)
SAMPLES = ((5, 30, 15, 5), (7, 3, 3, 3))


def stim_distance(circuit, d: int) -> int:
    """Least number of faults of an undetectable logical fault set, capped at d."""
    return min(min_weight(dem_keys(circuit), d - 1), d)


def check_d3(report: Report) -> None:
    distances = []
    for i, order in enumerate(ROUND_ORDERS):
        for sector in "XZ":
            circuit = one_round_circuit(3, None, None, sector=sector, order=order, seed=i, idle=(order == "random"),
                                        zrev=(sector == "Z" and i % 2 == 1))
            distances.append(min(min_weight(dem_keys(circuit), 3), 3))
    report.check("D3: D_X = D_Z = 3 for all round orders (one round, full depolarizing noise)",
                 set(distances) == {3}, str(distances))


def check_distance(report: Report, gen, d: int, n_random: int, n_valid: int, idle_every: int) -> None:
    code = Code(d)
    mu = mu_table(d, d)
    placements = canonical_placements()
    cases = random_schedules(n_random, gen)
    valid = load_valid(d)
    if valid:
        for i in gen.choice(len(valid), n_valid, replace=False):
            placement_id, pi = valid[int(i)]
            cases.append((pi, placements[placement_id]))
    mismatches = n_circuits = n_interleavings = n_violating = 0
    histogram = {}
    for i, (pi, seq) in enumerate(cases):
        w = min_bad_weight(code, kappa(pi, seq, cap=d), d, fixed_cost=mu)
        histogram[w] = histogram.get(w, 0) + 1
        order = ROUND_ORDERS[i % len(ROUND_ORDERS)]
        for sector, z_gadget_options in CIRCUIT_VARIANTS:
            circuit = one_round_circuit(d, pi, seq, sector=sector, order=order, seed=i, idle=(i % idle_every == 0),
                                        data_noise=(i % 2 == 0), **z_gadget_options)
            mismatches += stim_distance(circuit, d) != w
            n_circuits += 1
        if order == "random":
            n_interleavings += 1
            n_violating += not crossing_ok(*round_layout(d, pi, seq, order, seed=i))
    report.note(f"D{d}: schedules by w*", dict(sorted(histogram.items())))
    report.check(f"D{d}: Stim D_X = D_Z = w*(S) (both sectors, reversed / flagless Z gadgets, all orders)",
                 mismatches == 0,
                 f"{len(cases)} schedules, {n_circuits} circuits, {mismatches} mismatches; {n_violating} of the "
                 f"{n_interleavings} random CNOT-level interleavings violate the crossing condition")


def main() -> int:
    report = Report("stim_columns")
    gen = rng(SEED)
    check_d3(report)
    for d, n_random, n_valid, idle_every in SAMPLES:
        check_distance(report, gen, d, n_random, n_valid, idle_every)
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
