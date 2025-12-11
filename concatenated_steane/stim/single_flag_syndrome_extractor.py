###############################################################################
# Created by Balint Pato on 23/11/2022.
# Copyright (c) 2022 Balint Pato. All rights reserved.
###############################################################################

import cirq

from typing import Iterable, List

from concatenated_steane.observable_measurement import (
    OBSERVABLE_LIKE,
    CSSObservableMeasurement,
    CSSSingleFlagObservableMeasurement,
)


def qid_map_from_qids(
    data: Iterable[cirq.Qid],
    syn: Iterable[cirq.Qid],
    flag: Iterable[cirq.Qid],
    ideal_syn: Iterable[cirq.Qid],
    ideal_flag: Iterable[cirq.Qid],
):
    qid_map = {}
    qid_map = {q: len(qid_map) + i for (i, q) in enumerate(data)}
    qid_map.update({q: len(qid_map) + i for (i, q) in enumerate(syn)})
    qid_map.update({q: len(qid_map) + i for (i, q) in enumerate(flag)})
    qid_map.update({q: len(qid_map) + i for (i, q) in enumerate(ideal_syn)})
    qid_map.update({q: len(qid_map) + i for (i, q) in enumerate(ideal_flag)})
    return qid_map


class SingleFlagExtractor:
    def __init__(
        self,
        stabilizer_generators: List[OBSERVABLE_LIKE],  # type: ignore
        logical_observables: List[OBSERVABLE_LIKE],  # type: ignore
        data: Iterable[cirq.Qid],
        syn: Iterable[cirq.Qid],
        flag: Iterable[cirq.Qid],
        separate_measure_reset: bool = False,
    ):

        self.flag_measurer = CSSSingleFlagObservableMeasurement(
            separate_measure_reset=separate_measure_reset
        )
        self.bare_measurer = CSSObservableMeasurement(
            separate_measure_reset=separate_measure_reset
        )

        self.data = data
        self.syn = syn
        self.flag = flag

        self.observables = stabilizer_generators + logical_observables

    def _flag_extractor(self, i) -> cirq.Circuit:
        return cirq.Circuit(
            self.flag_measurer.measure(
                self.observables[i], self.flagged_observable_qubits(i)
            ),
            strategy=cirq.InsertStrategy.NEW,
        )

    def _bare_extractor(self, i) -> cirq.Circuit:
        return cirq.Circuit(
            self.bare_measurer.measure(
                self.observables[i], self.bare_observable_qubits(i)
            ),
            strategy=cirq.InsertStrategy.NEW,
        )

    def flagged_observable_qubits(self, i) -> Iterable[cirq.Qid]:
        return [*self.data, self.syn[i % len(self.syn)], self.flag[i % len(self.flag)]]

    def bare_observable_qubits(self, i) -> Iterable[cirq.Qid]:
        return [*self.data, self.syn[i % len(self.syn)]]
