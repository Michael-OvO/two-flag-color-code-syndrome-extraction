"""Theorem T11 (changing schedules) of 09_sufficiency.tex: its finite step and the counterexample at d = 5.

  1. For d = 7 and for the tables of all larger distances: every schedule of V_d meets the octagon conditions, and no
     two schedules of V_d (or one twice) leave odd patterns A and B with at most one and at most two gadget faults, no
     raised flag, and table value 4 on A + B.
  2. The same statement is false for V_5.
  3. d = 5, two rounds of the Z-basis memory, order Z X and then X Z: with 03415267 in the first round and 12305467 in
     the second, three X faults raise no flag and flip no check outcome, but flip the logical result.  Each of the two
     schedules is valid.  Pauli-frame propagation through the explicit circuit."""
import numpy as np

from chain_bound import T
from common import Code, Report, base_kappa, canonical_placements, load_valid, time_index_matrix
from lib.frames import Circuit, build_round

SIZE = np.bitwise_count(np.arange(256)).astype(np.int64)
PLACEMENT, FIRST, SECOND = "1DDD12DDDD2D", (0, 3, 4, 1, 5, 2, 6, 7), (1, 2, 3, 0, 5, 4, 6, 7)


def cheap_odd_patterns(schedules) -> tuple[set, set, np.ndarray]:
    """Odd patterns left by at most one and by at most two gadget faults without a flag; least toll of every pattern."""
    placements, by_placement = canonical_placements(), {}
    for placement_id, pi in schedules:
        by_placement.setdefault(placements[placement_id], []).append(pi)
    least = np.full(256, 99)
    for placement, orders in by_placement.items():
        least = np.minimum(least, base_kappa(placement)[time_index_matrix(np.array(orders))].min(axis=0))
    odd = SIZE % 2 == 1
    return set(np.flatnonzero(odd & (least <= 1)).tolist()), set(np.flatnonzero(odd & (least <= 2)).tolist()), least


def conflicts(one: set, two: set, table) -> list:
    return [(a, b) for a in sorted(one) for b in sorted(two) if table[a ^ b] == 4]


def memory_faults() -> dict:
    """Two rounds at d = 5 with three X faults: ancilla of the octagon after its fifth CNOT in both rounds, and data
    qubit 12 after its CNOT in the X-type gadget of row 3 of the second round."""
    code, circuit = Code(5), Circuit()
    _, data = build_round(code, FIRST, PLACEMENT, order="ZX", circ=circuit)
    build_round(code, SECOND, PLACEMENT, order="XZ", circ=circuit, data=data)
    octagon, square = code.w8[0], 3
    faults = [(circuit.gadgets["X", octagon][t]["cx"][4] + 1, 1 << circuit.gadgets["X", octagon][t]["anc"]) for t in (0, 1)]
    support = code.checks[square]
    qubit = support.index(12)
    position = [("d", 0), ("f", 0), ("d", 1), ("d", 2), ("f", 0), ("d", 3)].index(("d", qubit))
    faults.append((circuit.gadgets["X", square][1]["cx"][position] + 1, 1 << data[12]))
    x = flips = 0
    for start, mask in faults:
        final_x, _, flipped = circuit.propagate(start, mask, 0)
        x, flips = x ^ final_x, flips ^ flipped
    return {"data": [q for q in range(code.n) if x >> data[q] & 1], "flips": [circuit.tags[j] for j in range(len(circuit.tags)) if flips >> j & 1],
            "syndrome": [sum(x >> data[q] & 1 for q in check) % 2 for check in code.checks]}


def main() -> int:
    report = Report("changing_schedules")
    for d, families in ((7, (1, 2)), (9, (0, 1, 2, 3))):
        one, two, least = cheap_odd_patterns(load_valid(d))
        report.check(f"V_{d}: octagon conditions for every schedule", all((least >= T[m]).all() for m in families))
        report.check(f"V_{d}: no conflict between two schedules", not any(conflicts(one, two, T[m]) for m in families),
                     f"{len(one)} and {len(two)} odd patterns, tables {families}")
    one, two, least = cheap_odd_patterns(load_valid(5))
    pairs = conflicts(one, two, T[0])
    report.check("V_5: conflicts exist", (least >= T[0]).all() and len(pairs) > 0, f"{len(pairs)} pairs")
    report.check("table properties: complement, parity, value at least 2 on even patterns, steps of at most 1",
                 all(t[e] == t[255 ^ e] and (t[e] - SIZE[e]) % 2 == 0 and (SIZE[e] % 2 or e in (0, 255) or t[e] >= 2)
                     and 0 <= t[e] <= 4 and all(abs(t[e] - t[e ^ 1 << k]) <= 1 for k in range(8)) for t in T for e in range(256)))
    number = canonical_placements().index(PLACEMENT)
    report.check("both schedules of the example are valid at d = 5", {(number, FIRST), (number, SECOND)} <= set(load_valid(5)))
    effect = memory_faults()
    report.check("three faults in two rounds: no outcome flipped, no violated check, odd data error",
                 not effect["flips"] and not any(effect["syndrome"]) and len(effect["data"]) % 2 == 1, str(effect["data"]))
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
