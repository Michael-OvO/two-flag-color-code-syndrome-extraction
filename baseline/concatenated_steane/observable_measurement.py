###############################################################################
# Created by Balint Pato on 30/07/2022.
# Copyright (c) 2022 Balint Pato. All rights reserved.
###############################################################################


from abc import abstractmethod
import dataclasses
from typing import Iterable, List, Union

import cirq

from concatenated_steane.stim.gates import MR


@dataclasses.dataclass
class OrderedObservable:
    pauli: str
    ordering: List[int]


OBSERVABLE_LIKE = Union[str, cirq.PauliString, OrderedObservable]


def sparse_to_dense_pauli(n: int, pauli: str, g: List[int]):
    s = ""
    last = -1
    for q in sorted(g):
        n_is = max(0, q - last - 1)
        s += ("I" * n_is) + pauli
        last = q
    n_is = max(0, n - last - 1)
    s += "I" * n_is
    return s


class ObservableMeasurement:
    def __init__(self, separate_measure_reset: bool = False) -> None:
        self._separate_measure_reset = separate_measure_reset

    @abstractmethod
    def measure(
        self,
        obs: OBSERVABLE_LIKE,
        qs: Iterable[cirq.Qid],
    ) -> List[cirq.Operation]:
        pass

    def measure_reset(self, anc: cirq.Qid) -> Iterable[cirq.Operation]:
        return (
            [MR(anc)]
            if not self._separate_measure_reset
            else [cirq.measure(anc), cirq.reset(anc)]
        )


class CSSObservableMeasurement(ObservableMeasurement):
    def _observable_qubits_and_type(self, obs: OBSERVABLE_LIKE, qs: Iterable[cirq.Qid]):
        pauli_qs = []
        if isinstance(obs, str):
            ops = set(c for c in obs)
            if (
                (ops != {"I", "X"})
                and (ops != {"I", "Z"})
                and (ops != {"I"})
                and (ops != {"Z"})
                and (ops != {"X"})
            ):
                raise ValueError(
                    f"only X and Z observables are supported, mixed observables aren't allowed, like {obs}"
                )
            xtype = "X" in obs
            for op, q in zip(obs, qs):
                if op != "I":
                    pauli_qs.append(q)
        elif isinstance(obs, OrderedObservable):
            xtype = obs.pauli == "X"
            pauli_qs = [qs[q] for q in obs.ordering]
        return xtype, pauli_qs

    def measure(
        self, obs: OBSERVABLE_LIKE, qs: Iterable[cirq.Qid]
    ) -> List[cirq.Operation]:
        res = []

        if not isinstance(obs, str) and not isinstance(obs, OrderedObservable):
            raise ValueError(
                "only str and OrderedObservable observables are supported currently."
            )

        xtype, pauli_qs = self._observable_qubits_and_type(obs, qs)

        anc = qs[-1]
        qs = qs[:-1]
        if self._separate_measure_reset:
            res.append(cirq.reset(anc))

        if xtype:
            res.append(cirq.H(anc))

        cop = lambda q: cirq.CX(anc, q) if xtype else cirq.CX(q, anc)

        for q in pauli_qs:
            res.append(cop(q))
        if xtype:
            res.append(cirq.H(anc))
        if self._separate_measure_reset:
            res.append(cirq.measure(anc))
        else:
            res += self.measure_reset(anc)
        return res


class CSSSingleFlagObservableMeasurement(CSSObservableMeasurement):
    def measure(self, obs: str, qs: Iterable[cirq.Qid]):
        xtype, pauli_qs = self._observable_qubits_and_type(obs, qs[:-1])
        w = len(pauli_qs)
        assert (
            w >= 3
        ), f"Can't generate single flag observable extraction for {obs}, as it's weight <= 2"
        ops = super().measure(obs, qs[:-1])
        anc = qs[-2]
        flag = qs[-1]

        flag_cnot = cirq.CX(anc, flag) if xtype else cirq.CX(flag, anc)

        last_flag_index = len(ops)
        last_flag_index -= 3 if xtype else 2

        ops.insert(last_flag_index, flag_cnot)
        first_flag_index = 2 if xtype else 1
        first_flag_index += 1 if self._separate_measure_reset else 0
        ops.insert(first_flag_index, flag_cnot)
        if not xtype:
            ops.insert(0, cirq.H(flag))
            # just before M and R
            ops.insert(len(ops), cirq.H(flag))

        if self._separate_measure_reset:
            ops.insert(0, cirq.reset(flag))
            ops.append(cirq.measure(flag))
        else:
            ops += self.measure_reset(flag)
        return ops
