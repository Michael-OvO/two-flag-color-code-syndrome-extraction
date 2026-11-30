"""An explicit circuit of one extraction round and Pauli-frame propagation of its faults.

The circuit is a list of preparations, CNOTs and measurements.  A fault is a
Pauli inserted between two operations (or a flipped measurement outcome); it
is pushed through the rest of the circuit as a frame (x mask, z mask over the
qubits), which gives the final data error and the set of flipped
measurements.  fault_mapping.py, sector_reduction.py, duality.py and
multiround.py compare these effects with the column model.
"""
from __future__ import annotations

import itertools

from .codes import Code
from .columns import W4_EVENTS, events

X_PART, Z_PART, Y_PART = (1, 0), (0, 1), (1, 1)      # a single-qubit Pauli as (x bit, z bit)


class Circuit:
    """Operations ('RZ', q), ('RX', q), ('CX', control, target), ('MZ', q), ('MX', q).

    ``tags[j]`` labels the j-th measurement; ``meas_index`` maps the operation
    index of a measurement to j.  ``gadgets[(kind, row)]`` lists, for every
    round, where the X- or Z-check gadget of that row sits (see build_round)."""

    def __init__(self):
        self.ops: list[tuple] = []
        self.nq = 0
        self.tags: list = []
        self.meas_index: dict[int, int] = {}
        self.gadgets: dict[tuple, list[dict]] = {}

    def qubit(self) -> int:
        self.nq += 1
        return self.nq - 1

    def add(self, *op, tag=None) -> None:
        if op[0] in ("MZ", "MX"):
            self.meas_index[len(self.ops)] = len(self.tags)
            self.tags.append(tag)
        self.ops.append(tuple(op))

    def propagate(self, start: int, x: int, z: int):
        """Insert the Pauli frame (x, z) just before operation ``start`` and push
        it to the end.  Returns (final x, final z, bit mask of flipped measurements)."""
        flips = 0
        for i in range(start, len(self.ops)):
            op = self.ops[i]
            kind = op[0]
            if kind == "CX":
                control, target = op[1], op[2]
                if x >> control & 1:
                    x ^= 1 << target
                if z >> target & 1:
                    z ^= 1 << control
            elif kind == "MZ":
                if x >> op[1] & 1:
                    flips |= 1 << self.meas_index[i]
            elif kind == "MX":
                if z >> op[1] & 1:
                    flips |= 1 << self.meas_index[i]
            elif kind in ("RZ", "RX"):          # a reset discards the frame on its qubit
                x &= ~(1 << op[1])
                z &= ~(1 << op[1])
        return x, z, flips

    def single_faults(self, data_qubits=(), paulis: str = "full"):
        """Yield (location, fault) for every single fault; a fault is
        (start, x, z) for a Pauli or ('flip', j) for a flipped measurement.

        paulis='full': every nontrivial Pauli after a preparation or CNOT, every
        measurement flip, and every Pauli on the given data qubits at time 0.
        paulis='x': only the X parts (X-type Paulis and Z-basis flips)."""
        single = (X_PART, Z_PART, Y_PART) if paulis == "full" else (X_PART,)
        for q in data_qubits:
            for xb, zb in single:
                yield ("data", q), (0, xb << q, zb << q)
        for i, op in enumerate(self.ops):
            kind = op[0]
            if kind in ("RZ", "RX"):
                q = op[1]
                for xb, zb in single:
                    yield (i, kind, q), (i + 1, xb << q, zb << q)
            elif kind == "CX":
                control, target = op[1], op[2]
                for (xc, zc), (xt, zt) in itertools.product(((0, 0),) + single, repeat=2):
                    if xc or zc or xt or zt:
                        yield ((i, "CX", control, target),
                               (i + 1, (xc << control) | (xt << target), (zc << control) | (zt << target)))
            elif kind in ("MZ", "MX") and (paulis == "full" or kind == "MZ"):
                yield (i, kind, op[1]), ("flip", self.meas_index[i])

    def effect(self, fault):
        """(final x, final z, flipped measurements) of one fault."""
        if fault[0] == "flip":
            return 0, 0, 1 << fault[1]
        return self.propagate(*fault)


def build_round(code: Code, pi=None, seq: str | None = None, *, z_events_reversed: bool = False,
                order: str = "XZ", circ: Circuit | None = None, data=None):
    """Append one round of flagged extraction, on fresh ancillas and flags.

    X-check gadget: ancilla RX, CX ancilla -> data / ancilla -> flag in event
    order, MX ancilla; flags RZ ... MZ.  Z-check gadget: the Hadamard dual
    (ancilla RZ, CX data -> ancilla / flag -> ancilla, MZ ancilla; flags RX
    ... MX) with the same event order, or its reversal.  ``order``: 'XZ' (all
    X-check gadgets, then all Z-check gadgets), 'ZX', or 'alt' (the X- and
    Z-check gadget of each check in turn).

    Measurement tags: ('xanc' | 'zanc', row) and ('xflag' | 'zflag', flag
    number), with the flag numbering of ``bruteforce.column_list``.  For
    every gadget a record {prep, cx, flag_meas: operation indices; anc: the
    ancilla qubit} is appended to ``circ.gadgets[('X' | 'Z', row)]``.
    Returns (circuit, data qubits)."""
    circ = circ if circ is not None else Circuit()
    if data is None:
        data = [circ.qubit() for _ in range(code.n)]

    def gadget_events(row):
        return list(W4_EVENTS) if len(code.checks[row]) == 4 else list(events(pi, seq))

    def flag_number(row, flag):
        if len(code.checks[row]) == 4:
            return code.w4.index(row)
        return len(code.w4) + 2 * code.w8.index(row) + flag

    def add_gadget(kind, row):
        """kind 'X': the ancilla controls every CNOT; kind 'Z': it is the target."""
        gadget = gadget_events(row)
        if kind == "Z" and z_events_reversed:
            gadget = gadget[::-1]
        ancilla = circ.qubit()
        flags = [circ.qubit() for _ in range(1 if len(code.checks[row]) == 4 else 2)]
        ancilla_basis, flag_basis = ("X", "Z") if kind == "X" else ("Z", "X")
        record = {"prep": len(circ.ops), "cx": [], "flag_meas": [], "anc": ancilla}
        circ.add("R" + ancilla_basis, ancilla)
        for q in flags:
            circ.add("R" + flag_basis, q)
        support = code.checks[row]
        for event_kind, x in gadget:
            other = data[support[x]] if event_kind == "d" else flags[x]
            record["cx"].append(len(circ.ops))
            if kind == "X":
                circ.add("CX", ancilla, other)
            else:
                circ.add("CX", other, ancilla)
        circ.add("M" + ancilla_basis, ancilla, tag=(kind.lower() + "anc", row))
        for flag, q in enumerate(flags):
            record["flag_meas"].append(len(circ.ops))
            circ.add("M" + flag_basis, q, tag=(kind.lower() + "flag", flag_number(row, flag)))
        circ.gadgets.setdefault((kind, row), []).append(record)

    if order == "alt":
        for row in range(code.r):
            add_gadget("X", row)
            add_gadget("Z", row)
    else:
        for kind in order:
            for row in range(code.r):
                add_gadget(kind, row)
    return circ, data
