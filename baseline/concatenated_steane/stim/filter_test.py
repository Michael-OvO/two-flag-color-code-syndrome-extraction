###############################################################################
# Created by Balint Pato on 02/08/2022.
# Copyright (c) 2022 Balint Pato. All rights reserved.
###############################################################################

import cirq
import stimcirq

from concatenated_steane.stim.filter import filter_ticks


def test_filter_tick():
    qs = cirq.LineQubit.range(3)
    c = cirq.Circuit(
        cirq.H(qs[0]),
        cirq.CNOT(qs[0], qs[1]),
        cirq.CNOT(qs[1], qs[2]),
        cirq.depolarize(0.01, 2).on(qs[0], qs[1]),
    )
    s = stimcirq.cirq_circuit_to_stim_circuit(c)
    s += s * 2

    assert (
        str(filter_ticks(s))
        == """H 0
CX 0 1 1 2
DEPOLARIZE2(0.01) 0 1
REPEAT 2 {
    H 0
    CX 0 1 1 2
    DEPOLARIZE2(0.01) 0 1
}"""
    )
