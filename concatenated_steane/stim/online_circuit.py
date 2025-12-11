###############################################################################
# Created by Balint Pato on 23/11/2022.
# Copyright (c) 2022 Balint Pato. All rights reserved.
###############################################################################

"""Generates the necessary files for online sampling. 

Online sampling, in contrast to offline sampling, runs a decode-predict-compare cycle for each sample. 
However, as our time decoders are in C++, the necessary abstraction is provided by generating parts of the circuit, that can then be executed during sampling. 
The abstraction supported currently is as follows. A code is assumed to be a strong CSS (the support of X and Z stabilizers are the same) stabilizer code, 
that is also a color code and has to provide the following data: 

- Stim circuits to measure X or Z stabilizer generators with and without noise (4 circuits) - used by the separated XZ decoder for example
- the simplectic parity check matrix (shared between X and Z stabilizers) with ordering information - used by the effective code framework to generate 
  the lookup table for the decoder
- provide color for each generator row in the parity check matrix

All this is provided as a single dict structure, that can be used to create JSON.
"""


import abc
import json
import cirq
import stim
import stimcirq
from typing import Dict, Iterable, Iterator, List
from concatenated_steane.noise import Noise
from concatenated_steane.observable_measurement import (
    OrderedObservable,
)

from concatenated_steane.stim.filter import filter_ticks

from concatenated_steane.stim.single_flag_syndrome_extractor import (
    SingleFlagExtractor,
    qid_map_from_qids,
)


class OnlineCircuit(abc.ABC):
    def __init__(
        self,
        checks: List[List[int]],
        data: Iterable[cirq.Qid] = None,
        syn: Iterable[cirq.Qid] = None,
        flag: Iterable[cirq.Qid] = None,
        noise_model: Noise = None,
        indices: Dict[str, List[int]] = None,
        separate_measure_reset: bool = False,
    ):
        self.data = data
        self.separate_measure_reset = separate_measure_reset
        if self.data is None:
            self.data = sorted(
                list(set(cirq.LineQubit(q) for check in checks for q in check))
            )

        offset = len(self.data)
        if syn is None:
            syn = cirq.LineQubit.range(offset, offset + len(checks))

        self.syn = syn

        offset += len(checks)
        if flag is None:
            flag = cirq.LineQubit.range(offset, offset + len(checks))
        self.flag = flag
        self.qid_map = qid_map_from_qids(self.data, syn, flag, [], [])
        self.noise_model = noise_model
        self.checks = checks
        self.indices = indices

    @abc.abstractmethod
    def generate_circuit(self, obs_type: str, noisy: bool) -> stim.Circuit:
        pass

    def generate_obj(self) -> Dict:
        d = {"checks": self.checks}
        if self.indices is not None:
            d["indices"] = self.indices

        d["noisy_measure_x"] = self.generate_circuit("X", noisy=True)
        d["noisy_measure_z"] = self.generate_circuit("Z", noisy=True)

        d["ideal_measure_x"] = self.generate_circuit("X", noisy=False)
        d["ideal_measure_z"] = self.generate_circuit("Z", noisy=False)
        d["input_noise"] = self.input_noise()
        return d

    def generate_json(self) -> str:
        d = {"checks": self.checks}
        if self.indices is not None:
            d["indices"] = self.indices

        d["noisy_measure_x"] = str(filter_ticks(self.generate_circuit("X", noisy=True)))
        d["noisy_measure_z"] = str(filter_ticks(self.generate_circuit("Z", noisy=True)))

        d["ideal_measure_x"] = str(
            filter_ticks(self.generate_circuit("X", noisy=False))
        )
        d["ideal_measure_z"] = str(
            filter_ticks(self.generate_circuit("Z", noisy=False))
        )

        d["input_noise"] = str(filter_ticks(self.input_noise()))

        return json.dumps(d, sort_keys=True)

    def input_noise(self) -> stim.Circuit:
        if self.noise_model is None:
            return stim.Circuit()
        return stimcirq.cirq_circuit_to_stim_circuit(
            self.noise_model.input_noise(self.data)
        )


class SingleFlagOnlineCircuit(OnlineCircuit):
    def __init__(
        self,
        checks: List[List[int]],
        data: Iterable[cirq.Qid] = None,
        syn: Iterable[cirq.Qid] = None,
        flag: Iterable[cirq.Qid] = None,
        noise_model: Noise = None,
        indices: Dict[str, List[int]] = None,
        separate_measure_reset: bool = False,
    ):
        super().__init__(
            checks=checks,
            data=data,
            syn=syn,
            flag=flag,
            noise_model=noise_model,
            indices=indices,
            separate_measure_reset=separate_measure_reset,
        )

        self.extractor = {
            t: SingleFlagExtractor(
                stabilizer_generators=[OrderedObservable(t, check) for check in checks],
                logical_observables=[],
                data=self.data,
                syn=self.syn,
                flag=self.flag,
                separate_measure_reset=separate_measure_reset,
            )
            for t in ["X", "Z"]
        }

    def generate_cirq(self, obs_type: str, noisy: bool) -> cirq.Circuit:
        extractor = self.extractor[obs_type]

        result = cirq.Circuit()
        for i in range(len(extractor.observables)):
            # it is important to reset the ancillas in case of noisy resets before the noiseless extraction
            if not noisy and not self.separate_measure_reset:
                result += cirq.reset(extractor.flagged_observable_qubits(i)[-2])
                result += cirq.reset(extractor.flagged_observable_qubits(i)[-1])
            result += extractor._flag_extractor(i)

        if noisy:
            result = result.with_noise(self.noise_model)

        return result

    def generate_circuit(self, obs_type: str, noisy: bool) -> stim.Circuit:
        return stimcirq.cirq_circuit_to_stim_circuit(
            circuit=self.generate_cirq(obs_type, noisy),
            qubit_to_index_dict=self.qid_map,
        )

        result = cirq.Circuit()
        for i, g in enumerate(gens):
            result += extractor.measure(g, self.data + [self.syn[i]])

        return stimcirq.cirq_circuit_to_stim_circuit(
            circuit=result,
            qubit_to_index_dict=self.qid_map,
        )
