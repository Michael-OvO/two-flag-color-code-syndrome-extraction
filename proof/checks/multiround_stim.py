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
from stimlib import crossing_ok, dem_keys, is_deterministic, memory_circuit, min_weight

SUB = ("XZ", "ZX")


def dcirc(c, d):
    return min(min_weight(dem_keys(c), d - 1), d)


def main() -> int:
    rep = Report("multiround_stim")
    g = rng(83)
    P = canonical_placements()
    code = Code(5)
    mu = mu_table(5, 5)
    # ---------------------------------------------------------------- (a)
    agree = total = n_nondet = 0
    cases_a = [(None, None, 3)] + [(pi, s, 5) for pi, s in random_schedules(3, g)]
    for pi, s, d in cases_a:
        n, rows = (7, 3) if d == 3 else (17, 8)
        block = 2 if d == 3 else 7          # the X-check gadget that hosts the inserted Z-check gadget
        m = 6 if d == 3 else 12
        for R in (1, 2):
            for kz in range(rows):
                for cut in range(m + 1):
                    c, specs = memory_circuit(d, pi, s, R, order="pair", pair=(block, kz, cut), p=0)
                    spec, sc = specs[0]
                    pred, det = crossing_ok(spec, sc), is_deterministic(c)
                    agree += pred == det
                    n_nondet += not det
                    total += 1
            for seed in range(6):
                c, specs = memory_circuit(d, pi, s, R, order="random", seed=seed, p=0)
                spec, sc = specs[0]
                pred, det = crossing_ok(spec, sc), is_deterministic(c)
                agree += pred == det
                n_nondet += not det
                total += 1
    rep.check("noiseless detectors deterministic <=> crossing condition (CNOT-level interleavings)", agree == total,
              f"{total} circuits (D3, D5; R = 1, 2), {n_nondet} nondeterministic, {total - agree} disagreements")
    # ---------------------------------------------------------- (b), (c)
    cases = [(None, None, 3, 3)]
    valid = load_valid(5)
    if valid:
        for i in g.choice(len(valid), 3, replace=False):
            pid, pi = valid[int(i)]
            cases.append((pi, P[pid], 5, 5))
    want = {2: 2, 3: 2, 4: 2}
    for pi, s in random_schedules(400, g):
        w = min_bad_weight(code, kappa(pi, s, cap=5), 5, True, mu)
        if want.get(w, 0) > 0:
            want[w] -= 1
            cases.append((pi, s, 5, w))
        if not any(want.values()):
            break
    low_fail = eq_fail_sub = 0
    eq_other = n_other = n_sub = n_low = 0
    hist = {}
    for ci, (pi, s, d, w) in enumerate(cases):
        hist[w] = hist.get(w, 0) + 1
        m = 6 if d == 3 else 12
        block = 2 if d == 3 else 7
        for R in (1, 2):
            variants = [("XZ", {}), ("ZX", {}), ("XZ", dict(zrev=True)), ("ZX", dict(z_flags=False)),
                        ("alt", {}), ("perm", dict(seed=ci + 10 * R))]
            # two CNOT-level interleavings that satisfy the crossing condition
            found = 0
            for kz in range(1, 8 if d == 5 else 3):
                for cut in range(1, m):
                    c0, specs = memory_circuit(d, pi, s, R, order="pair", pair=(block, kz, cut), p=0)
                    if crossing_ok(*specs[0]) and found < 2:
                        variants.append(("pair", dict(pair=(block, kz, cut))))
                        found += 1
            for vi, (order, kw) in enumerate(variants):
                c, specs = memory_circuit(d, pi, s, R, order=order, idle=(vi == 1 and ci % 2 == 0), **kw)
                assert crossing_ok(*specs[0])
                D = dcirc(c, d)
                n_low += 1
                low_fail += D < w
                if order in SUB:
                    n_sub += 1
                    eq_fail_sub += D != w
                else:
                    n_other += 1
                    eq_other += D == w
    rep.note("schedules by w*", dict(sorted(hist.items())))
    rep.check("T6(a): d_circ >= w*(S) for every tested interleaving satisfying the crossing condition", low_fail == 0,
              f"{n_low} circuits, {low_fail} failures")
    rep.check("T6(b),(c): d_circ = w*(S) under sub-rounds (also reversed / flagless Z-check gadgets, idle noise)",
              eq_fail_sub == 0, f"{n_sub} circuits, {eq_fail_sub} failures")
    rep.note("equality d_circ = w* for whole-gadget orders and valid CNOT-level interleavings", f"{eq_other} of {n_other}")
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
