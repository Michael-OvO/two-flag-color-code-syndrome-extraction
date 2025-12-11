###############################################################################
# Created by Balint Pato on 05/01/2023.
# Copyright (c) 2023 Balint Pato. All rights reserved.
###############################################################################

import cirq
from concatenated_steane.noise import Noise
import stimcirq
from concatenated_steane.stim.gates import MR


def test_shor_simulated_ion_trap_inspired_model():
    """
    1. create a circuit to extract IIIXXXX
    2. test that it creates single/two-qubit depol channels
    """


def test_standard_depolarizing_model():
    a, b, c, d = cirq.LineQubit.range(4)
    circuit = cirq.Circuit(
        # an empty moment
        cirq.Moment(),
        # some moments with some empty qubits
        cirq.Moment(cirq.X(a)),
        cirq.Moment(cirq.H(b), cirq.CZ(c, d)),
        # a couple of filled moments
        cirq.Moment(cirq.CNOT(a, b), cirq.CNOT(c, d)),
        cirq.Moment(cirq.H(a), cirq.H(b), cirq.CNOT(c, d)),
        cirq.Moment(cirq.measure(d)),
        cirq.Moment(cirq.measure(d), cirq.Y(a)),
        cirq.Moment(cirq.reset(d)),
        cirq.Moment(MR(d)),
        cirq.Moment(cirq.H(b), MR(d)),
    ).with_noise(Noise.SD(0.2))

    cirq.testing.assert_has_diagram(
        circuit,
        """
0: ───D(0.2)───X────────D(0.2)───D(0.2)────────────@───D(0.2)───H───D(0.2)───D(0.2)────────Y─────────D(0.2)───D(0.2)─────────────D(0.2)────────────────────────D(0.2)────────────────────────
                                                   │   │
1: ───D(0.2)───D(0.2)────────────H────────D(0.2)───X───#2───────H───D(0.2)───D(0.2)────────D(0.2)─────────────D(0.2)─────────────D(0.2)────────────────────────H─────────D(0.2)──────────────

2: ───D(0.2)───D(0.2)────────────@────────D(0.2)───@───D(0.2)───@───D(0.2)───D(0.2)────────D(0.2)─────────────D(0.2)─────────────D(0.2)────────────────────────D(0.2)────────────────────────
                                 │        │        │   │        │   │
3: ───D(0.2)───D(0.2)────────────@────────#2───────X───#2───────X───#2───────BF(0.2)───M───BF(0.2)───M────────R────────BF(0.2)───BF(0.2)───MR('m')───BF(0.2)───BF(0.2)───MR('m')───BF(0.2)───
""",
    )


def test_ion_trap_inspired_model():
    a, b, c, d = cirq.LineQubit.range(4)
    circuit = cirq.Circuit(
        # an empty moment
        cirq.Moment(),
        # some moments with some empty qubits
        cirq.Moment(cirq.X(a)),
        cirq.Moment(cirq.H(b), cirq.CZ(c, d)),
        # a couple of filled moments
        cirq.Moment(cirq.CNOT(a, b), cirq.CNOT(c, d)),
        cirq.Moment(cirq.H(a), cirq.H(b), cirq.CNOT(c, d)),
        cirq.Moment(cirq.measure(d)),
        cirq.Moment(cirq.measure(d), cirq.Y(a)),
        cirq.Moment(cirq.reset(d)),
        cirq.Moment(MR(d)),
        cirq.Moment(cirq.H(b), MR(d)),
    ).with_noise(Noise.ITI(0.2))

    cirq.testing.assert_has_diagram(
        circuit,
        """
0: ───X───D(0.2)────────────────@───D(0.2)───H───D(0.2)─────────────────Y─────────D(0.2)─────────────────────────────────────────────────────────────────────────────
                                │   │
1: ────────────────H───D(0.2)───X───#2───────H───D(0.2)────────────────────────────────────────────────────────────────────────────────H─────────D(0.2)──────────────

2: ────────────────@───D(0.2)───@───D(0.2)───@───D(0.2)──────────────────────────────────────────────────────────────────────────────────────────────────────────────
                   │   │        │   │        │   │
3: ────────────────@───#2───────X───#2───────X───#2───────BF(0.2)───M───BF(0.2)───M────────R───BF(0.2)───BF(0.2)───MR('m')───BF(0.2)───BF(0.2)───MR('m')───BF(0.2)───
""",
    )


def test_codecapacity_model():
    a, b, c, d = cirq.LineQubit.range(4)
    circuit = cirq.Circuit(
        # an empty moment
        cirq.Moment(),
        # some moments with some empty qubits
        cirq.Moment(cirq.X(a)),
        cirq.Moment(cirq.H(b), cirq.CZ(c, d)),
        # a couple of filled moments
        cirq.Moment(cirq.CNOT(a, b), cirq.CNOT(c, d)),
        cirq.Moment(cirq.H(a), cirq.H(b), cirq.CNOT(c, d)),
        cirq.Moment(cirq.measure(d)),
        cirq.Moment(cirq.measure(d), cirq.Y(a)),
        cirq.Moment(cirq.reset(d)),
        cirq.Moment(MR(d)),
        cirq.Moment(cirq.H(b), MR(d)),
    ).with_noise(Noise.CC(0.2))

    cirq.testing.assert_has_diagram(
        circuit,
        """
0: ───X───────@───H───────Y───────────────────────────
              │
1: ───────H───X───H─────────────────────────H─────────

2: ───────@───@───@───────────────────────────────────
          │   │   │
3: ───────@───X───X───M───M───R───MR('m')───MR('m')───
""",
    )

    assert Noise.CC(0.2).input == 0.2

    cirq.testing.assert_has_diagram(
        Noise.CC(0.2).input_noise([a, b]),
        """
0: ───D(0.2)───

1: ───D(0.2)───""",
    )

    assert cirq.Circuit() == Noise.CC(0.0).input_noise([a, b, c, d])
    assert cirq.Circuit() == Noise.CC(0.2).input_noise([])


def test_phenomenological_model():
    a, b, c, d = cirq.LineQubit.range(4)
    circuit = cirq.Circuit(
        # an empty moment
        cirq.Moment(),
        # some moments with some empty qubits
        cirq.Moment(cirq.X(a)),
        cirq.Moment(cirq.H(b), cirq.CZ(c, d)),
        # a couple of filled moments
        cirq.Moment(cirq.CNOT(a, b), cirq.CNOT(c, d)),
        cirq.Moment(cirq.H(a), cirq.H(b), cirq.CNOT(c, d)),
        cirq.Moment(cirq.measure(d)),
        cirq.Moment(cirq.measure(d), cirq.Y(a)),
        cirq.Moment(cirq.reset(d)),
        cirq.Moment(MR(d)),
        cirq.Moment(cirq.H(b), MR(d)),
    ).with_noise(Noise.PHENO(0.2))

    cirq.testing.assert_has_diagram(
        circuit,
        """
0: ───X───────@───H─────────────────Y─────────────────────────────────────────────────────────
              │
1: ───────H───X───H───────────────────────────────────────────────────────H───────────────────

2: ───────@───@───@───────────────────────────────────────────────────────────────────────────
          │   │   │
3: ───────@───X───X───BF(0.2)───M───BF(0.2)───M───R───BF(0.2)───MR('m')───BF(0.2)───MR('m')───
""",
    )
