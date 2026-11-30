"""Lemma (Z-sector duality).

(a) Index-level identity: in the Hadamard-dual Z-check gadget with the same
event order, a Z fault on the syndrome ancilla just before event k has Z-sector
effect (data Z part, Z-check flag flips) equal to the X-sector location column
sigma_k of the X-check gadget; with the reversed event order it equals the
reversed gadget's column.
(b) Reversal of any gadget maps its column sigma_k to sigma_(m-k) + (h_j, 0),
and K(h_j, 0) = 0; the multiset of column keys is therefore unchanged when the
weight-8 gadgets, or all gadgets, are reversed (D5, D7, 200 schedules each).
(c) Consequently w*_Z(S) = w*_X(S): computed on the physical circuit from the
Z-sector effects of all single faults (exact meet-in-the-middle), for both
the same-order and the reversed-order Z-check gadgets, and compared with the
X-sector value of the reduction theorem."""
import numpy as np

from common import (Code, REVERSAL, Report, W4_EVENTS, build_round, column_keys, events, kappa, load_valid,
                    canonical_placements, min_bad_weight, mitm_min_bad, mu_table, random_schedules, rng,
                    suffix_columns)
from fault_mapping import split_effect


def z_sector_keys(code, circ):
    keys = set()
    for _, fault in circ.single_faults(data_qubits=range(code.n), paulis="full"):
        _, (zd, zf) = split_effect(circ, code.n, fault)
        keys.add(((code.syndrome(zd) | (zf << code.r)) << 1) | (zd.bit_count() & 1))
    keys.discard(0)
    return sorted(keys)


def index_identity(code, pi, seq, zrev):
    circ, _ = build_round(code, pi, seq, z_events_reversed=zrev)
    bad = 0
    for row in range(code.r):
        rec = circ.gadgets[("Z", row)][0]
        if len(code.checks[row]) == 4:
            evs = list(W4_EVENTS)
            fbase = code.w4.index(row)
        else:
            evs = list(events(pi, seq))
            fbase = len(code.w4) + 2 * code.w8.index(row)
        if zrev:
            evs = evs[::-1]
        cols = suffix_columns(evs)
        for k, (dm, fm) in enumerate(cols):
            start = rec["prep"] + 1 if k == 0 else rec["cx"][k - 1] + 1
            _, (zd, zf) = split_effect(circ, code.n, (start, 0, 1 << rec["anc"]))
            want_d = code.embed(row, dm)
            want_f = 0
            for f in range(2):
                if fm >> f & 1:
                    want_f |= 1 << (fbase + f)
            if (zd, zf) != (want_d, want_f):
                bad += 1
    return bad


def main() -> int:
    rep = Report("duality")
    g = rng(13)
    c5, c7 = Code(5), Code(7)
    cases5 = random_schedules(8, g)
    valid = load_valid(5)
    P = canonical_placements()
    if valid:
        for i in g.choice(len(valid), 4, replace=False):
            pid, pi = valid[int(i)]
            cases5.append((pi, P[pid]))
    bad_idx = 0
    for pi, seq in cases5:
        for zrev in (False, True):
            bad_idx += index_identity(c5, pi, seq, zrev)
    rep.check("D5 index-level identity (same order and reversed)", bad_idx == 0,
              f"{len(cases5)} schedules x 2 variants, {bad_idx} mismatching ancilla-Z columns")
    mu5 = mu_table(5, 5)
    mism = 0
    for pi, seq in cases5:
        wx = min_bad_weight(c5, kappa(pi, seq), 5, fixed_cost=mu5)
        for zrev in (False, True):
            circ, _ = build_round(c5, pi, seq, z_events_reversed=zrev)
            wz = min(mitm_min_bad(z_sector_keys(c5, circ), 4), 5)
            mism += wz != wx
    rep.check("D5 w*_Z == w*_X (same order and reversed Z gadgets)", mism == 0,
              f"{2 * len(cases5)} comparisons, {mism} mismatches")
    # K-invariance under reversal of gadgets: sigma'_k = sigma_(m-k) + (h_j, 0) and K(h_j, 0) = 0, so the
    # multiset of column keys K(v) is unchanged (labels matched by k <-> m - k)
    for d, n in ((5, 200), (7, 200)):
        code = Code(d)
        bad8 = badall = 0
        for pi, seq in random_schedules(n, g):
            base = sorted(column_keys(code, pi, seq))
            pr, sr = tuple(pi[i] for i in REVERSAL), seq[::-1]
            bad8 += sorted(column_keys(code, pr, sr)) != base
            badall += sorted(column_keys(code, pr, sr, W4_EVENTS[::-1])) != base
        rep.check(f"D{d}: column-key multiset unchanged by reversing the weight-8 gadgets / all gadgets",
                  bad8 == 0 and badall == 0, f"{n} schedules, {bad8} / {badall} mismatches")
    valid7 = load_valid(7)
    cases7 = random_schedules(1, g)
    if valid7:
        pid, pi = valid7[int(g.integers(len(valid7)))]
        cases7.append((pi, P[pid]))
    mu7 = mu_table(7, 7)
    for pi, seq in cases7:
        wx = min_bad_weight(c7, kappa(pi, seq), 7, fixed_cost=mu7)
        circ, _ = build_round(c7, pi, seq, z_events_reversed=True)
        bad = index_identity(c7, pi, seq, True)
        wz = min(mitm_min_bad(z_sector_keys(c7, circ), 6), 7)
        rep.check(f"D7 {seq} {''.join(map(str, pi))} reversed Z gadgets: identity and w*_Z == w*_X",
                  bad == 0 and wz == wx, f"w*_X={wx} w*_Z={wz} index mismatches={bad}")
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
