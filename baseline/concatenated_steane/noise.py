###############################################################################
# Created by Balint Pato on 05/01/2023.
# Copyright (c) 2023 Balint Pato. All rights reserved.
###############################################################################

"""Noise models used in the paper.

Note, that this file is inspired by https://github.com/Strilanc/honeycomb_threshold/blob/main/src/noise.py"""

import dataclasses
from typing import Dict, Iterable, Sequence
import cirq
import stimcirq

MEASUREMENT_FAMILY = cirq.GateFamily(cirq.MeasurementGate)
RESET_FAMILY = cirq.GateFamily(cirq.ResetChannel)
MR_FAMILY = cirq.GateFamily(stimcirq.MeasureAndOrResetGate)


def is_measurement_gate(gate):
    return gate in MR_FAMILY or gate in MEASUREMENT_FAMILY


def is_reset_gate(gate):
    return gate in MR_FAMILY or gate in RESET_FAMILY


@dataclasses.dataclass
class Noise(cirq.NoiseModel):
    input: float
    single_qubit_gate: float
    two_qubit_gate: float
    idle: float
    measurement_error: float
    reset_error: float
    deferred_noise: float = 0

    def can_cause_measurement_errors(self):
        return (
            self.measurement_error > 0
            or self.single_qubit_gate > 0
            or self.two_qubit_gate > 0
        )

    @staticmethod
    def SD(p: float):
        """Standard depolarizing model.
        This is for better comparison across the QEC literature."""
        return Noise(
            input=0,
            single_qubit_gate=p,
            two_qubit_gate=p,
            idle=p,
            measurement_error=p,
            reset_error=p,
        )

    @staticmethod
    def WI(p: float, idle_factor: float):
        """Weak idling depolarizing model.
        To explore the effects of different strength idling noise."""
        return Noise(
            input=0,
            single_qubit_gate=p,
            two_qubit_gate=p,
            idle=p / idle_factor,
            measurement_error=p,
            reset_error=p,
        )

    @staticmethod
    def ITI(p: float):
        """Ion traps inspired noise model.
        In ion-traps there is basically no idling noise."""
        return Noise(
            input=0,
            single_qubit_gate=p,
            two_qubit_gate=p,
            idle=0,
            measurement_error=p,
            reset_error=p,
        )

    @staticmethod
    def CC(p: float):
        return Noise(
            input=p,
            single_qubit_gate=0,
            two_qubit_gate=0,
            idle=0,
            measurement_error=0,
            reset_error=0,
        )

    @staticmethod
    def PHENO(p: float):
        return Noise(
            input=p,
            single_qubit_gate=0,
            two_qubit_gate=0,
            idle=0,
            measurement_error=p,
            reset_error=0,
        )

    def input_noise(self, qs: Iterable[cirq.Qid]) -> "cirq.OP_TREE":
        return (
            cirq.Circuit(map(cirq.depolarize(self.input, 1), qs))
            if len(qs) > 0 and self.input > 0.0
            else cirq.Circuit()
        )

    def noisy_operation(self, operation: "cirq.Operation") -> "cirq.OP_TREE":
        p = -1

        if p == -1 and cirq.num_qubits(operation) == 1:
            p = self.single_qubit_gate
        elif p == -1 and cirq.num_qubits(operation) == 2:
            p = self.two_qubit_gate

        measurement = is_measurement_gate(operation) and self.measurement_error > 0
        reset = is_reset_gate(operation) and self.reset_error > 0

        if p == -1 or p == 0 and not measurement and not reset:
            return operation

        ops = [operation]
        if measurement:
            ops = [cirq.bit_flip(p=self.measurement_error).on(*operation.qubits)] + ops
        if reset:
            ops += [
                cirq.bit_flip(p=self.reset_error).on(*operation.qubits),
            ]
        if measurement or reset:
            return ops

        return [
            operation,
            cirq.depolarize(p=p, n_qubits=cirq.num_qubits(operation)).on(
                *operation.qubits
            ),
        ]

    def noisy_moment(
        self, moment: cirq.Moment, system_qubits: Sequence[cirq.Qid]
    ) -> cirq.OP_TREE:
        noisy_gate_ops = [self.noisy_operation(op) for op in moment]

        if self.idle == 0:
            return cirq.Circuit(noisy_gate_ops)

        idle_qubits = [q for q in system_qubits if not moment.operates_on([q])]
        return cirq.Circuit(
            noisy_gate_ops + [cirq.depolarize(self.idle)(q) for q in idle_qubits]
        )

    @staticmethod
    def Shor_Deferred(p: float):
        """Ion traps inspired noise model.
        In ion-traps there is basically no idling noise."""
        return Noise(
            input=0,
            single_qubit_gate=0,
            two_qubit_gate=0,
            idle=0,
            noisy_gates={
                MEASUREMENT_FAMILY: 0,
                RESET_FAMILY: 0,
                MR_FAMILY: 0,
            },
            deferred_noise=p,
        )
