"""Proposition (sector reduction): D(S) = min(w*_X(S), w*_Z(S)) = w*(S).

D(S) is computed directly on the physical one-round circuit with the full
single-fault set (all 15 two-qubit Paulis after every CNOT, all 3 Paulis
after every preparation and on every data qubit, every measurement flip):
the minimum number of faults whose data error has zero X- and Z-syndrome,
whose X- and Z-check flags are all trivial, and which is a nontrivial
logical.  This is an exact meet-in-the-middle over fault effects (valid
because the fault set at every location, with the identity, is a group).
It is compared with the column-model value w*(S) of the reduction theorem.
D3 exactly; D5 for valid and invalid schedules (capped at 5)."""
import numpy as np

from common import (Code, Report, build_round, canonical_placements, kappa, load_valid, min_bad_weight,
                    mu_table, random_schedules, rng, subset_xor_levels)
from fault_mapping import split_effect


def physical_keys(code, pi, seq, order):
    circ, _ = build_round(code, pi, seq, order=order)
    r, nf = code.r, code.n_flags
    keys = set()
    for _, fault in circ.single_faults(data_qubits=range(code.n), paulis="full"):
        (xd, xf), (zd, zf) = split_effect(circ, code.n, fault)
        sig = code.syndrome(xd) | (code.syndrome(zd) << r) | (xf << (2 * r)) | (zf << (2 * r + nf))
        keys.add((sig << 2) | ((xd.bit_count() & 1) << 1) | (zd.bit_count() & 1))
    keys.discard(0)
    return sorted(keys)


def physical_min(keys, bound):
    h = (bound + 1) // 2
    levels = subset_xor_levels(keys, h)
    for w in range(1, bound + 1):
        for a in range(0, w // 2 + 1):
            b = w - a
            if b > h:
                continue
            for t in (1, 2, 3):
                if np.isin(levels[a] ^ np.uint64(t), levels[b]).any():
                    return w
    return bound + 1


def main() -> int:
    rep = Report("sector_reduction")
    c3 = Code(3)
    k3 = physical_keys(c3, None, None, "XZ")
    D3 = physical_min(k3, 3)
    rep.check("D3 physical D(S) = 3", D3 == 3, f"D(S)={D3} from {len(k3)} distinct single-fault effects")
    c5 = Code(5)
    g = rng(11)
    cases = random_schedules(16, g)
    valid = load_valid(5)
    P = canonical_placements()
    if valid:
        for i in g.choice(len(valid), 8, replace=False):
            pid, pi = valid[int(i)]
            cases.append((pi, P[pid]))
    mu = mu_table(5, 5)
    agree = 0
    for i, (pi, seq) in enumerate(cases):
        keys = physical_keys(c5, pi, seq, "XZ" if i % 2 == 0 else "ZX")
        Dphys = min(physical_min(keys, 4), 5)
        w = min_bad_weight(c5, kappa(pi, seq), 5, fixed_cost=mu)
        agree += Dphys == w
        rep.check(f"D5 {seq} {''.join(map(str, pi))}: D(S) == w*(S)", Dphys == w, f"D={Dphys} w*={w}")
    rep.note("d5_cases", len(cases))
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
