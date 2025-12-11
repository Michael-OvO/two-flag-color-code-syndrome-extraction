###############################################################################
# Created by Balint Pato on 29/07/2022.
# Copyright (c) 2022 Balint Pato. All rights reserved.
###############################################################################

from concatenated_steane.observable_measurement import (
    CSSObservableMeasurement,
    CSSSingleFlagObservableMeasurement,
    OrderedObservable,
)
import cirq
import pytest


def test_css_observable_measurement_not_css():
    with pytest.raises(ValueError):
        CSSObservableMeasurement().measure(
            "IIIZZZX",
            [cirq.LineQubit(q) for q in [*range(7), 21]],
        )


def test_css_observable_measurement_not_string():
    print(isinstance(cirq.DensePauliString("IIIZZZZ"), str))
    with pytest.raises(ValueError):
        CSSObservableMeasurement().measure(
            cirq.DensePauliString("IIIZZZZ"),
            [cirq.LineQubit(q) for q in [*range(7), 21]],
        )


def test_css_observable_measurement_z():
    meas = CSSObservableMeasurement().measure(
        "IIIZZZZ", [cirq.LineQubit(q) for q in [*range(7), 21]]
    )
    cirq.testing.assert_has_diagram(
        cirq.Circuit(meas),
        """
3: ────@─────────────────────────
       │
4: ────┼───@─────────────────────
       │   │
5: ────┼───┼───@─────────────────
       │   │   │
6: ────┼───┼───┼───@─────────────
       │   │   │   │
21: ───X───X───X───X───MR('m')───""",
    )


def test_css_observable_measurement_z_separate_measure_reset():
    meas = CSSObservableMeasurement(separate_measure_reset=True).measure(
        "IIIZZZZ", [cirq.LineQubit(q) for q in [*range(7), 21]]
    )
    cirq.testing.assert_has_diagram(
        cirq.Circuit(meas),
        """
3: ────────@───────────────────
           │
4: ────────┼───@───────────────
           │   │
5: ────────┼───┼───@───────────
           │   │   │
6: ────────┼───┼───┼───@───────
           │   │   │   │
21: ───R───X───X───X───X───M───""",
    )


def test_css_observable_measurement_z_ordered():
    meas = CSSObservableMeasurement().measure(
        OrderedObservable("Z", [4, 3, 6, 5]),
        [cirq.LineQubit(q) for q in [*range(7), 21]],
    )
    cirq.testing.assert_has_diagram(
        cirq.Circuit(meas),
        """
3: ────────@─────────────────────
           │
4: ────@───┼─────────────────────
       │   │
5: ────┼───┼───────@─────────────
       │   │       │
6: ────┼───┼───@───┼─────────────
       │   │   │   │
21: ───X───X───X───X───MR('m')───""",
    )


def test_css_observable_measurement_x():
    meas = CSSObservableMeasurement().measure(
        "XXIXXI", [cirq.LineQubit(q) for q in [*range(7), 21]]
    )
    cirq.testing.assert_has_diagram(
        cirq.Circuit(meas),
        """
0: ────────X─────────────────────────────
           │
1: ────────┼───X─────────────────────────
           │   │
3: ────────┼───┼───X─────────────────────
           │   │   │
4: ────────┼───┼───┼───X─────────────────
           │   │   │   │
21: ───H───@───@───@───@───H───MR('m')───""",
    )


def test_css_single_flag_observable_measurement_x():
    meas = CSSSingleFlagObservableMeasurement().measure(
        "XXIXXI", [cirq.LineQubit(q) for q in [*range(7), 21, 54]]
    )
    cirq.testing.assert_has_diagram(
        cirq.Circuit(meas, strategy=cirq.InsertStrategy.NEW),
        """
0: ────────X───────────────────────────────────────────────
           │
1: ────────┼───────X───────────────────────────────────────
           │       │
3: ────────┼───────┼───X───────────────────────────────────
           │       │   │
4: ────────┼───────┼───┼───────X───────────────────────────
           │       │   │       │
21: ───H───@───@───@───@───@───@───H───MR('m')─────────────
               │           │
54: ───────────X───────────X─────────────────────MR('m')───
""",
    )


def test_css_single_flag_observable_measurement_x_separate_measure_reset():
    meas = CSSSingleFlagObservableMeasurement(separate_measure_reset=True).measure(
        "XXIXXI", [cirq.LineQubit(q) for q in [*range(7), 21, 54]]
    )
    cirq.testing.assert_has_diagram(
        cirq.Circuit(meas, strategy=cirq.InsertStrategy.NEW),
        """
0: ────────────────X───────────────────────────────────
                   │
1: ────────────────┼───────X───────────────────────────
                   │       │
3: ────────────────┼───────┼───X───────────────────────
                   │       │   │
4: ────────────────┼───────┼───┼───────X───────────────
                   │       │   │       │
21: ───────R───H───@───@───@───@───@───@───H───M───────
                       │           │
54: ───R───────────────X───────────X───────────────M───
""",
    )


def test_css_single_flag_observable_measurement_x_ordered():
    meas = CSSSingleFlagObservableMeasurement().measure(
        OrderedObservable("X", [1, 0, 3, 4]),
        [cirq.LineQubit(q) for q in [*range(7), 21, 54]],
    )
    cirq.testing.assert_has_diagram(
        cirq.Circuit(meas, strategy=cirq.InsertStrategy.NEW),
        """
0: ────────────────X───────────────────────────────────────
                   │
1: ────────X───────┼───────────────────────────────────────
           │       │
3: ────────┼───────┼───X───────────────────────────────────
           │       │   │
4: ────────┼───────┼───┼───────X───────────────────────────
           │       │   │       │
21: ───H───@───@───@───@───@───@───H───MR('m')─────────────
               │           │
54: ───────────X───────────X─────────────────────MR('m')───
""",
    )


def test_css_single_flag_observable_measurement_z():
    meas = CSSSingleFlagObservableMeasurement().measure(
        "ZZIZZI", [cirq.LineQubit(q) for q in [*range(7), 21, 54]]
    )
    cirq.testing.assert_has_diagram(
        cirq.Circuit(meas, strategy=cirq.InsertStrategy.NEW),
        """
0: ────────@───────────────────────────────────────────────
           │
1: ────────┼───────@───────────────────────────────────────
           │       │
3: ────────┼───────┼───@───────────────────────────────────
           │       │   │
4: ────────┼───────┼───┼───────@───────────────────────────
           │       │   │       │
21: ───────X───X───X───X───X───X───MR('m')─────────────────
               │           │
54: ───H───────@───────────@─────────────────H───MR('m')───
""",
    )
