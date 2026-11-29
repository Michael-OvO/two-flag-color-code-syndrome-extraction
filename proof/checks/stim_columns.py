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
from stimlib import RoundSpec, crossing_ok, dem_keys, min_weight, one_round_circuit

ORDERS = ("XZ", "ZX", "alt", "perm", "random")


def crossing_of(d, pi, seq, order, seed):
    counter = [10 ** 6]

    def newq():
        counter[0] += 1
        return counter[0]

    spec = RoundSpec(d, pi, seq, newq)
    return crossing_ok(spec, spec.sequence(order, seed=seed))


def main() -> int:
    rep = Report("stim_columns")
    g = rng(97)
    P = canonical_placements()
    # D3
    res = []
    for i, order in enumerate(ORDERS):
        for sector in "XZ":
            c = one_round_circuit(3, None, None, sector=sector, order=order, seed=i, idle=(i == 4),
                                  zrev=(sector == "Z" and i % 2 == 1))
            res.append(min(min_weight(dem_keys(c), 3), 3))
    rep.check("D3: D_X = D_Z = 3 for all round orders (one round, full depolarizing noise)", set(res) == {3}, str(res))
    for d, n_rand, n_valid, idle_every in ((5, 30, 15, 5), (7, 3, 3, 3)):
        code = Code(d)
        mu = mu_table(d, d)
        cases = random_schedules(n_rand, g)
        valid = load_valid(d)
        if valid:
            for i in g.choice(len(valid), n_valid, replace=False):
                pid, pi = valid[int(i)]
                cases.append((pi, P[pid]))
        mism = n_circ = n_violating = n_random = 0
        hist = {}
        for i, (pi, seq) in enumerate(cases):
            w = min_bad_weight(code, kappa(pi, seq, cap=d), d, mu=mu)
            hist[w] = hist.get(w, 0) + 1
            order = ORDERS[i % len(ORDERS)]
            idle = i % idle_every == 0
            variants = [("X", dict()), ("Z", dict()), ("Z", dict(zrev=True)), ("X", dict(z_flags=False))]
            for sector, kw in variants:
                c = one_round_circuit(d, pi, seq, sector=sector, order=order, seed=i, idle=idle,
                                      data_noise=(i % 2 == 0), **kw)
                D = min(min_weight(dem_keys(c), d - 1), d)
                mism += D != w
                n_circ += 1
            if order == "random":
                n_random += 1
                n_violating += not crossing_of(d, pi, seq, order, i)
        rep.note(f"D{d}: schedules by w*", dict(sorted(hist.items())))
        rep.check(f"D{d}: Stim D_X = D_Z = w*(S) (both sectors, reversed / flagless Z gadgets, all orders)", mism == 0,
                  f"{len(cases)} schedules, {n_circ} circuits, {mism} mismatches; {n_violating} of the {n_random} "
                  f"random CNOT-level interleavings violate the crossing condition")
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
