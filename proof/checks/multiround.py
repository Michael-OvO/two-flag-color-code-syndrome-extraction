"""Theorem T6 (multi-round memory experiment) on explicit circuits.

Circuit: data qubits prepared in |0> (RZ); R rounds of flagged extraction
(each round runs every X-check and every Z-check gadget on fresh ancillas and
flags, in the order 'XZ', 'ZX' or 'alt' = X and Z gadgets alternating check
by check); transversal Z readout of the data.  X-sector detectors: Z-check
outcome differences m_t + m_(t-1) (m_0 = 0), every X-check flag outcome, and
readout syndrome + m_R; observable: readout parity.  Faults: the X parts of
all single faults (X after every preparation, X-type Paulis after every
CNOT, every Z-basis measurement flip, readout flips included).

(a) lower bound (every order): no undetectable logical fault set of weight
    < w*(S), by exhaustive meet-in-the-middle over the fault signatures;
(b) realisation (sub-round orders XZ, ZX): a minimum bad set of the column
    model placed in round t by the rules of the realisability lemma
    (location (j,k): X on the ancilla after event k-1, or after its
    preparation if k = 0; flag f: flip of its measurement; data q: X on q
    after the CNOT of the first X-check gadget containing q) uses distinct
    locations, triggers no detector and flips the observable.
Together: d_circ^X(R) = w*(S).  D3 (R = 1, 2, 3) and D5 valid and invalid
schedules (R = 1, 2, 3).  All orders used here are whole-gadget orders,
which satisfy the crossing condition of Assumption as:rounds; determinism of
the detectors, CNOT-level interleavings, full depolarizing noise and idle
noise are covered by multiround_stim.py."""
import numpy as np

from common import (Circuit, Code, Report, build_round, dp_witness, kappa, load_valid, canonical_placements,
                    min_bad_weight, mitm_min_bad, mu_table, random_schedules, rng)


def build_memory(code, pi, seq, R, order):
    c = Circuit()
    data = [c.qubit() for _ in range(code.n)]
    for q in data:
        c.add("RZ", q)
    rounds = []
    for _ in range(R):
        m0 = len(c.tags)
        build_round(code, pi, seq, order=order, circ=c, data=data)
        rounds.append((m0, len(c.tags)))
    for q in range(code.n):
        c.add("MZ", data[q], tag=("read", q))
    return c, data, rounds


def detector_map(code, c, rounds, R):
    """contribution[j] = detector/observable bits flipped by measurement j (bit 0 = observable)."""
    r, nf = code.r, code.n_flags
    per = r + nf
    zb = lambda t, row: 1 << (1 + t * per + row)
    fb = lambda t, f: 1 << (1 + t * per + r + f)
    fin = lambda row: 1 << (1 + R * per + row)
    rnd = {}
    for t, (a, b) in enumerate(rounds):
        for j in range(a, b):
            rnd[j] = t
    out = []
    for j, tag in enumerate(c.tags):
        v = 0
        if tag[0] == "zanc":
            t = rnd[j]
            v = zb(t, tag[1]) | (zb(t + 1, tag[1]) if t + 1 < R else fin(tag[1]))
        elif tag[0] == "xflag":
            v = fb(rnd[j], tag[1])
        elif tag[0] == "read":
            q = tag[1]
            v = 1
            for row, sup in enumerate(code.checks):
                if q in sup:
                    v ^= fin(row)
        out.append(v)
    return out


def signature(c, contrib, fault):
    _, _, flips = c.effect(fault)
    v = 0
    j = 0
    while flips:
        if flips & 1:
            v ^= contrib[j]
        flips >>= 1
        j += 1
    return v


def realise(code, c, data, labels, t):
    """Faults (location id, fault) realising the column labels in round t."""
    out = []
    for lab in labels:
        if lab.startswith("data"):
            q = int(lab[4:])
            row = min(i for i, s in enumerate(code.checks) if q in s)
            rec = c.gadgets[("X", row)][t]
            op = next(i for i in rec["cx"] if c.ops[i][2] == data[q])
            out.append((op, (op + 1, 1 << data[q], 0)))
        elif lab.startswith("flag"):
            f = int(lab[4:])
            row = code.w4[f] if f < len(code.w4) else code.w8[(f - len(code.w4)) // 2]
            rec = c.gadgets[("X", row)][t]
            ops = rec["flag_meas"]
            op = ops[0] if f < len(code.w4) else ops[(f - len(code.w4)) % 2]
            out.append((op, ("flip", c.meas_index[op])))
        else:
            row = int(lab[lab.index("[") + 1:lab.index("]")])
            k = int(lab[lab.index("loc") + 3:])
            rec = c.gadgets[("X", row)][t]
            op = rec["prep"] if k == 0 else rec["cx"][k - 1]
            out.append((op, (op + 1, 1 << rec["anc"], 0)))
    return out


def analyse(code, pi, seq, R, order, wstar, labels, gen, realise_it=True):
    c, data, rounds = build_memory(code, pi, seq, R, order)
    contrib = detector_map(code, c, rounds, R)
    keys = set()
    for _, fault in c.single_faults(paulis="x"):
        keys.add(signature(c, contrib, fault))
    keys.discard(0)
    lower = mitm_min_bad(sorted(keys), wstar - 1) == wstar      # nothing of weight <= w* - 1
    real = None
    if realise_it:
        t = int(gen.integers(R))
        faults = realise(code, c, data, labels, t)
        locs = [loc for loc, _ in faults]
        tot = 0
        for _, f in faults:
            tot ^= signature(c, contrib, f)
        real = len(set(locs)) == len(locs) == wstar and tot == 1
    return lower, real, len(keys)


def main() -> int:
    rep = Report("multiround")
    g = rng(59)
    code3 = Code(3)
    labels3, w3 = dp_witness(code3, None, None, 4)
    ok_l = ok_r = True
    for R in (1, 2, 3):
        for order in ("XZ", "ZX", "alt"):
            lower, real, nk = analyse(code3, None, None, R, order, w3, labels3, g, realise_it=order != "alt")
            ok_l &= lower
            if order != "alt":
                ok_r &= real
    rep.check("D3: no undetectable logical of weight <= 2 (R = 1,2,3; XZ, ZX, alt)", ok_l and w3 == 3)
    rep.check("D3: weight-3 realisation undetected and logical (XZ, ZX)", ok_r)
    code = Code(5)
    mu = mu_table(5, 5)
    P = canonical_placements()
    cases = []
    valid = load_valid(5)
    if valid:
        for i in g.choice(len(valid), 6, replace=False):
            pid, pi = valid[int(i)]
            cases.append((pi, P[pid]))
    want = {2: 3, 3: 3, 4: 3}
    for pi, s in random_schedules(400, g):
        w = min_bad_weight(code, kappa(pi, s, cap=5), 5, True, mu)
        if want.get(w, 0) > 0:
            want[w] -= 1
            cases.append((pi, s))
        if not any(want.values()):
            break
    hist = {}
    bad_l = bad_r = 0
    n = 0
    for pi, s in cases:
        labels, w = dp_witness(code, pi, s, 6)
        assert w == min_bad_weight(code, kappa(pi, s, cap=5), 5, True, mu)
        hist[w] = hist.get(w, 0) + 1
        for R in (1, 2, 3):
            for order in ("XZ", "ZX"):
                lower, real, nk = analyse(code, pi, s, R, order, w, labels, g)
                bad_l += not lower
                bad_r += not real
                n += 1
            lower, _, _ = analyse(code, pi, s, R, "alt", w, labels, g, realise_it=False)
            bad_l += not lower
    rep.note("D5 schedules by w*", dict(sorted(hist.items())))
    rep.check("D5: no undetectable logical of weight < w*(S) (R = 1,2,3; XZ, ZX, alt)", bad_l == 0,
              f"{len(cases)} schedules, {bad_l} failures")
    rep.check("D5: weight-w* realisation in a random round is undetected and logical (XZ, ZX)", bad_r == 0,
              f"{n} circuits, {bad_r} failures")
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
