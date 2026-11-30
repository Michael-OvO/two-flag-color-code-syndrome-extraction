"""Proposition (sector reduction): D(S) = min(w*_X(S), w*_Z(S)) = w*(S).

D(S) is computed directly on the physical one-round circuit with the full
single-fault set (all 15 two-qubit Paulis after every CNOT, all 3 Paulis
after every preparation and on every data qubit, every measurement flip):
the minimum number of faults whose data error has zero X- and Z-syndrome,
whose X- and Z-check flags are all trivial, and which is a nontrivial
logical.  This is an exact meet in the middle over fault effects (valid
because the fault set at every location, with the identity, is a group).
It is compared with the column-model value w*(S) of the reduction theorem.
D3 exactly; D5 for valid and invalid schedules (capped at 5)."""
import numpy as np

from common import (Code, Report, build_round, canonical_placements, kappa, load_valid, min_bad_weight,
                    mu_table, random_schedules, rng, subset_xor_levels)
from fault_mapping import split_effect

SEED = 11
N_RANDOM = 16
N_VALID = 8
# A physical key ends in the two parity bits (|x| mod 2, |z| mod 2) of the data error; with everything else
# zero, the error is a nontrivial logical iff they are not both 0: X-, Z- or Y-type.
LOGICAL_KEYS = (1, 2, 3)


def physical_keys(code: Code, pi, seq, order: str) -> list[int]:
    """The distinct nonzero keys of all single faults of the one-round circuit:
    X-syndrome, Z-syndrome, X-check flags, Z-check flags, then the two parity bits."""
    circuit, _ = build_round(code, pi, seq, order=order)
    r, n_flags = code.r, code.n_flags
    keys = set()
    for _, fault in circuit.single_faults(data_qubits=range(code.n), paulis="full"):
        (x_data, x_flags), (z_data, z_flags) = split_effect(circuit, code.n, fault)
        detected = (code.syndrome(x_data) | (code.syndrome(z_data) << r) | (x_flags << (2 * r))
                    | (z_flags << (2 * r + n_flags)))
        keys.add((detected << 2) | ((x_data.bit_count() & 1) << 1) | (z_data.bit_count() & 1))
    keys.discard(0)
    return sorted(keys)


def physical_min(keys, bound: int) -> int:
    """The least number of keys whose XOR is one of LOGICAL_KEYS, if at most
    ``bound``; otherwise bound + 1.  Meet in the middle: a set of w keys splits
    into a keys and w - a keys, a <= w / 2, both at most ceil(bound / 2)."""
    half = (bound + 1) // 2
    levels = subset_xor_levels(keys, half)
    for size in range(1, bound + 1):
        for smaller in range(size // 2 + 1):
            larger = size - smaller
            if larger > half:
                continue
            for logical in LOGICAL_KEYS:
                if np.isin(levels[smaller] ^ np.uint64(logical), levels[larger]).any():
                    return size
    return bound + 1


def main() -> int:
    report = Report("sector_reduction")
    keys = physical_keys(Code(3), None, None, "XZ")
    distance = physical_min(keys, 3)
    report.check("D3 physical D(S) = 3", distance == 3,
                 f"D(S)={distance} from {len(keys)} distinct single-fault effects")
    code = Code(5)
    gen = rng(SEED)
    cases = random_schedules(N_RANDOM, gen)
    valid = load_valid(5)
    placements = canonical_placements()
    if valid:
        for i in gen.choice(len(valid), N_VALID, replace=False):
            placement_id, pi = valid[int(i)]
            cases.append((pi, placements[placement_id]))
    mu = mu_table(5, 5)
    for i, (pi, seq) in enumerate(cases):
        keys = physical_keys(code, pi, seq, "XZ" if i % 2 == 0 else "ZX")
        distance = min(physical_min(keys, 4), 5)
        w = min_bad_weight(code, kappa(pi, seq), 5, fixed_cost=mu)
        report.check(f"D5 {seq} {''.join(map(str, pi))}: D(S) == w*(S)", distance == w, f"D={distance} w*={w}")
    report.note("d5_cases", len(cases))
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
