"""Lemma (single-fault mapping) and Lemma (one-round realisability) on the real circuit.

For one round of flagged extraction (X sub-round and Z sub-round, both
orders), every single circuit fault -- any nontrivial Pauli after any
preparation or CNOT, any measurement flip, any Pauli on a data qubit -- is
propagated with an explicit Pauli frame.  Its X-sector effect (data X part,
X-check flag flips) must be 0 or one of the column vectors of the model, and
its Z-sector effect (data Z part, Z-check flag flips) must be 0 or one of the
Z-sector column vectors (the same vectors when the Z-check gadgets use the
same event order; the reversed vectors in the reversed variant).

Realisability: every column is the X-effect of a single X-type fault with
zero Z-effect, and the faults chosen for distinct columns sit at distinct
locations (with and without time-0 data faults)."""
from common import Code, REVERSAL, Report, W4_EVENTS, build_round, column_list, random_schedules, rng

SEED = 7
N_D5 = 6
N_D7 = 2


def split_effect(circuit, n: int, fault):
    """The effect of a fault by sector: ((data X part, X-check flag flips), (data Z part, Z-check flag flips))."""
    x, z, flips = circuit.effect(fault)
    x_flags = z_flags = 0
    measurement = 0
    while flips:
        if flips & 1:
            kind, number = circuit.tags[measurement]
            if kind == "xflag":
                x_flags ^= 1 << number
            elif kind == "zflag":
                z_flags ^= 1 << number
        flips >>= 1
        measurement += 1
    data_qubits = (1 << n) - 1
    return (x & data_qubits, x_flags), (z & data_qubits, z_flags)


def model_columns(code: Code, pi, seq, reversed_gadgets: bool = False):
    """The columns of the model, or of the model with every gadget run backwards."""
    if not reversed_gadgets:
        return column_list(code, pi, seq)
    reversed_pi = None if pi is None else tuple(pi[i] for i in REVERSAL)
    reversed_seq = None if seq is None else seq[::-1]
    return column_list(code, reversed_pi, reversed_seq, W4_EVENTS[::-1])


def check_fault_mapping(report: Report, code: Code, circuit, pi, seq, zrev: bool, label: str) -> None:
    x_columns = {(data, flags) for _, data, flags in model_columns(code, pi, seq)}
    z_columns = {(data, flags) for _, data, flags in model_columns(code, pi, seq, reversed_gadgets=zrev)}
    n_faults = x_misses = z_misses = 0
    for _, fault in circuit.single_faults(data_qubits=range(code.n), paulis="full"):
        x_effect, z_effect = split_effect(circuit, code.n, fault)
        n_faults += 1
        x_misses += x_effect != (0, 0) and x_effect not in x_columns
        z_misses += z_effect != (0, 0) and z_effect not in z_columns
    report.check(f"{label} single faults map to columns", x_misses == 0 and z_misses == 0,
                 f"{n_faults} single faults; X-sector misses {x_misses}, Z-sector misses {z_misses}")


def first_z_check_cnot_on(code: Code, circuit) -> dict:
    """{data qubit: index of the first Z-check CNOT that it controls}."""
    first = {}
    for row in range(code.r):
        for gadget in circuit.gadgets[("Z", row)]:
            for op in gadget["cx"]:
                control = circuit.ops[op][1]
                if control < code.n and control not in first:
                    first[control] = op
    return first


def realising_fault(code: Code, circuit, label: str, data_fault_at: str, first_z_cnot: dict):
    """(location, X-type fault) meant to realise the column ``label``.

    A data column is realised at time 0 or, with ``data_fault_at`` = 'zcnot',
    after the first Z-check CNOT on the qubit; a flag column by flipping the
    flag measurement; a location column by an X on the ancilla right after
    the preceding operation of its gadget."""
    if label.startswith("data"):
        q = int(label.removeprefix("data"))
        if data_fault_at == "time0":
            return ("data", q), (0, 1 << q, 0)
        op = first_z_cnot[q]
        return ("cx", op), (op + 1, 1 << q, 0)
    if label.startswith("flag"):
        measurement = circuit.tags.index(("xflag", int(label.removeprefix("flag"))))
        return ("meas", measurement), ("flip", measurement)
    gadget_name, k = label.split("loc")                 # 'w4[row]' or 'w8[row]', location k
    gadget = circuit.gadgets[("X", int(gadget_name[3:-1]))][0]
    op = gadget["prep"] if int(k) == 0 else gadget["cx"][int(k) - 1]
    return ("op", op), (op + 1, 1 << gadget["anc"], 0)


def check_realisability(report: Report, code: Code, circuit, pi, seq, label: str) -> None:
    columns = column_list(code, pi, seq)
    first_z_cnot = first_z_check_cnot_on(code, circuit)
    for data_fault_at in ("time0", "zcnot"):
        locations, wrong_effects = [], 0
        for column_label, data, flags in columns:
            location, fault = realising_fault(code, circuit, column_label, data_fault_at, first_z_cnot)
            x_effect, z_effect = split_effect(circuit, code.n, fault)
            wrong_effects += x_effect != (data, flags) or z_effect != (0, 0)
            locations.append(location)
        n_shared = len(locations) - len(set(locations))
        report.check(f"{label} realisability ({data_fault_at})", wrong_effects == 0 and n_shared == 0,
                     f"{len(columns)} columns, {wrong_effects} wrong effects, {n_shared} shared locations")


def check_round(report: Report, code: Code, pi, seq, order: str, zrev: bool, label: str) -> None:
    circuit, data = build_round(code, pi, seq, order=order, z_events_reversed=zrev)
    assert data == list(range(code.n))
    check_fault_mapping(report, code, circuit, pi, seq, zrev, label)
    check_realisability(report, code, circuit, pi, seq, label)


def main() -> int:
    report = Report("fault_mapping")
    gen = rng(SEED)
    check_round(report, Code(3), None, None, "XZ", False, "D3 XZ")
    check_round(report, Code(3), None, None, "ZX", True, "D3 ZX zrev")
    for i, (pi, seq) in enumerate(random_schedules(N_D5, gen)):
        check_round(report, Code(5), pi, seq, "XZ" if i % 2 == 0 else "ZX", i % 3 == 0,
                    f"D5 #{i} {seq} {''.join(map(str, pi))}")
    for i, (pi, seq) in enumerate(random_schedules(N_D7, gen)):
        check_round(report, Code(7), pi, seq, "XZ", i == 1, f"D7 #{i} {seq} {''.join(map(str, pi))}")
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
