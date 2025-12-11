###############################################################################
# Created by Balint Pato on 25/07/2022.
# Copyright (c) 2022 Balint Pato. All rights reserved.
###############################################################################


"""Utilities to generate Stim circuits for offline decoding of a stabilizer code. 

The idea of offline decoding is that samples are generated separately from the actual decode-predict-compare phase.
As we are doing conditional stopping based on measurement results, the number of rounds varies experiment to experiment. 
One way to handle this is interleaving noiseless measurements in the samples and always measure the maximum number of rounds in a shot. 
Then, the time decoder can decide anytime to stop, decode and predict the logical observable's parity based on the found noisy syndrome and will have 
access to the ideal syndrome and ideal logical observable's value at that point.
"""

from abc import abstractmethod, abstractproperty
from typing import Dict, Iterable, List

import cirq
import stim
import stimcirq
from concatenated_steane.noise import Noise
from concatenated_steane.observable_measurement import (
    CSSObservableMeasurement,
    ObservableMeasurement,
)
from concatenated_steane.stim.single_flag_syndrome_extractor import (
    SingleFlagExtractor,
    qid_map_from_qids,
)


class OfflineMemoryCircuit:
    def __init__(
        self,
        stabilizer_generators: List[str],
        logical_observables: List[str],
        noise_model: Noise,
        qid_map: Dict[cirq.Qid, int],
        n_rounds: int,
    ):
        # super().__init__(stabilizer_generators + logical_observables, qid_map)
        self.n_rounds = n_rounds
        self.stabilizer_generators = stabilizer_generators
        self.logical_observables = logical_observables
        self.qid_map = qid_map
        self.noise_model = noise_model

        self.n_gens = len(stabilizer_generators)
        self.n_logicals = len(logical_observables)

    @abstractmethod
    def reset_all(self):
        pass

    @abstractproperty
    def n_meas(self):
        pass

    def gauge_detectors(self) -> stim.Circuit:
        """These are for the first round."""
        ops = []
        for i in range(self.n_meas):
            ops.append(f"DETECTOR rec[{i - self.n_meas}]")
        return stim.Circuit("\n".join(ops))

    @abstractmethod
    def measure_round(self, noise_model: Noise = None) -> stim.Circuit:
        pass

    def generate(self):
        circuit = stim.Circuit()
        circuit += self.reset_all()
        circuit += self.measure_round()
        circuit += self.gauge_detectors()

        circuit += self.measure_round()
        circuit += self.round_detectors()

        round = stim.Circuit()
        round += self.measure_round(self.noise_model)
        round += self.round_detectors(2)
        round += self.measure_round()
        round += self.round_detectors(1)

        circuit += round * self.n_rounds

        return circuit


class SingleFlagOffline(OfflineMemoryCircuit):
    def __init__(
        self,
        stabilizer_generators: List[str],
        logical_observables: List[str],
        noise_model: Noise,
        data: Iterable[cirq.Qid],
        syn: Iterable[cirq.Qid],
        flag: Iterable[cirq.Qid],
        # for ideal, noiseless measurements, we'll use a separate set of qubits so that
        # reset noise won't interfere with noiseless measuement rounds and vice versa
        ideal_syn: Iterable[cirq.Qid],
        ideal_flag: Iterable[cirq.Qid],
        separate_measure_reset: bool,
        n_rounds: int,
    ):
        super().__init__(
            stabilizer_generators,
            logical_observables,
            noise_model,
            qid_map_from_qids(data, syn, flag, ideal_syn, ideal_flag),
            n_rounds,
        )

        self.extractor = SingleFlagExtractor(
            stabilizer_generators,
            logical_observables,
            data,
            syn,
            flag,
            separate_measure_reset=separate_measure_reset,
        )
        self.ideal_extractor = SingleFlagExtractor(
            stabilizer_generators,
            logical_observables,
            data,
            ideal_syn,
            ideal_flag,
            separate_measure_reset=separate_measure_reset,
        )

    @property
    def n_meas(self):
        return self.n_gens * 2 + self.n_logicals

    def round_detectors(self, lookback: int = 1) -> stim.Circuit:
        """These are after each round."""
        circuit = stim.Circuit()
        for i in range(self.n_meas):
            if i % 2 == 0:
                # -len(stab_gens) because we're looking at the previous round
                circuit += stim.Circuit(
                    f"DETECTOR rec[{i -self.n_meas}] rec[{i - (1 + lookback) * self.n_meas}]"
                )
            else:
                # for flags gauge detection is needed
                circuit += stim.Circuit(f"DETECTOR rec[{i -self.n_meas}]")

        return circuit

    def gauge_detectors(self) -> stim.Circuit:
        """These are for the first round."""
        ops = []
        for i in range(self.n_meas):
            ops.append(f"DETECTOR rec[{i - self.n_meas}]")
        return stim.Circuit("\n".join(ops))

    def measure_round(self, noise_model: Noise = None) -> stim.Circuit:
        result = stim.Circuit()
        if noise_model is not None and noise_model.input != 0:
            result += stimcirq.cirq_circuit_to_stim_circuit(
                noise_model.input_noise(self.extractor.data)
            )
        # noisy extraction of the generators
        for i in range(self.n_gens):
            result += stimcirq.cirq_circuit_to_stim_circuit(
                (
                    self.ideal_extractor._flag_extractor(i)
                    if noise_model is None
                    else self.extractor._flag_extractor(i).with_noise(noise_model)
                ),
                qubit_to_index_dict=self.qid_map,
            )

        # noiseless extraction of the logical observables
        for i in range(self.n_gens, self.n_gens + self.n_logicals):
            result += stimcirq.cirq_circuit_to_stim_circuit(
                self.ideal_extractor._bare_extractor(i),
                qubit_to_index_dict=self.qid_map,
            )

        return result

    def reset_all(self) -> stim.Circuit:
        return stim.Circuit(
            f"R {' '.join(str(self.qid_map[q]) for q in self.extractor.data + self.extractor.syn + self.extractor.flag + self.ideal_extractor.syn + self.ideal_extractor.flag)}"
        )


class BareAncillaOffline(OfflineMemoryCircuit):
    def __init__(
        self,
        stabilizer_generators: List[str],
        logical_observables: List[str],
        noise_model: Noise,
        data: Iterable[cirq.Qid],
        syn: Iterable[cirq.Qid],
        n_rounds: int,
    ):
        q2i = {q: i for (i, q) in enumerate(data)}
        q2i.update({q: i + len(data) for (i, q) in enumerate(syn)})
        super().__init__(
            stabilizer_generators,
            logical_observables,
            noise_model,
            q2i,
            n_rounds,
        )
        self.data = data
        self.syn = syn
        self.obs_measurer = CSSObservableMeasurement()
        self.measured_observables = (
            self.stabilizer_generators + self.logical_observables
        )

    @property
    def n_meas(self):
        return self.n_gens + self.n_logicals

    def _extractor(self, i) -> cirq.Circuit:
        return cirq.Circuit(
            self.obs_measurer.measure(
                self.measured_observables[i], self.observable_qubits(i)
            ),
            strategy=cirq.InsertStrategy.NEW,
        )

    def measure_round(self, noise_model: Noise = None) -> stim.Circuit:
        result = stim.Circuit()

        if noise_model is not None and noise_model.input != 0:
            result += stimcirq.cirq_circuit_to_stim_circuit(
                noise_model.input_noise(self.data)
            )

        for i in range(len(self.measured_observables)):
            result += stimcirq.cirq_circuit_to_stim_circuit(
                (
                    self._extractor(i)
                    if noise_model is None
                    or i
                    >= len(
                        self.stabilizer_generators
                    )  # only stabilizer generators are measured noisily, logical observables at the end are noiseless
                    else self._extractor(i).with_noise(noise_model)
                ),
                qubit_to_index_dict=self.qid_map,
            )

        return result

    def observable_qubits(self, i) -> Iterable[cirq.Qid]:
        return [*self.data, self.syn[i]]

    def round_detectors(self, lookback: int = 1) -> stim.Circuit:
        """These are after each round."""
        circuit = stim.Circuit()
        for i in range(len(self.measured_observables)):
            # -len(stab_gens) because we're looking at the previous round
            circuit += stim.Circuit(
                f"DETECTOR rec[{i - len(self.measured_observables)}] rec[{i - (1 + lookback) * len(self.measured_observables)}]"
            )
        return circuit

    def reset_all(self) -> stim.Circuit:
        return stim.Circuit(
            f"R {' '.join(str(self.qid_map[q]) for q in self.data + self.syn)}"
        )
