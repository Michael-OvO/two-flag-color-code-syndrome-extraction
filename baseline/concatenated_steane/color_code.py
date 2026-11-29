###############################################################################
# Created by Balint Pato on 04/08/2022.
# Copyright (c) 2022 Balint Pato. All rights reserved.
###############################################################################


from typing import List
import cirq

from concatenated_steane.observable_measurement import sparse_to_dense_pauli
from concatenated_steane.params import AncillaType, JobType, Params

from concatenated_steane.stim.filter import filter_ticks
from concatenated_steane.stim.offline_circuit import BareAncillaOffline
from concatenated_steane.stim.online_circuit import (
    SingleFlagOnlineCircuit,
)


reds_9 = [
    [0, 2, 3, 1],
    [4, 10, 11, 7],
    [14, 24, 25, 19],
    [30, 44, 45, 37],
    [5, 6, 9, 13, 12, 8],
    [15, 16, 21, 27, 26, 20],
    [17, 18, 23, 29, 28, 22],
    [31, 32, 39, 47, 46, 38],
    [33, 34, 41, 49, 48, 40],
    [35, 36, 43, 51, 50, 42],
]

greens_9 = [
    [1, 6, 5, 3],
    [9, 18, 17, 13],
    [23, 36, 35, 29],
    [43, 60, 59, 51],
    [7, 8, 12, 16, 15, 11],
    [19, 20, 26, 32, 31, 25],
    [21, 22, 28, 34, 33, 27],
    [37, 38, 46, 54, 53, 45],
    [39, 40, 48, 56, 55, 47],
    [41, 42, 50, 58, 57, 49],
]

blues_9 = [
    [44, 45, 53, 52],
    [46, 47, 55, 54],
    [48, 49, 57, 56],
    [50, 51, 59, 58],
    [2, 3, 5, 8, 7, 4],
    [10, 11, 15, 20, 19, 14],
    [12, 13, 17, 22, 21, 16],
    [24, 25, 31, 38, 37, 30],
    [26, 27, 33, 40, 39, 32],
    [28, 29, 35, 42, 41, 34],
]


def generate(params: Params, d: int):
    supported_params = {
        (
            JobType.ONLINE,
            AncillaType.SINGLE_FLAG,
        ): generate_online_color_code_single_flag,
        (JobType.OFFLINE, AncillaType.BARE): generate_offline_color_code_bare_ancilla,
    }
    cfg = (params.job_type, params.ancilla_type)
    if cfg not in supported_params:
        supported_vals = "\n".join(
            [f"{j} and {a}" for (j, a) in supported_params.keys()]
        )
        raise ValueError(
            f"Unsupported combination of parameters for 6.6.6 color codes: {params.job_type} and {params.ancilla_type}. Supported values:\n{supported_vals}"
        )

    supported_params[cfg](params, d)


def generate_online_color_code_single_flag(params: Params, d: int):
    gens = checks[d]
    n_checks_in_a_color = len(gens)
    print(
        SingleFlagOnlineCircuit(
            checks=[sorted(g) for g in gens],
            indices={
                "red": list(range(n_checks_in_a_color)),
                "green": list(range(n_checks_in_a_color, 2 * n_checks_in_a_color)),
                "blue": list(range(2 * n_checks_in_a_color, 3 * n_checks_in_a_color)),
            },
            noise_model=params.noise_model,
            separate_measure_reset=params.separate_measure_reset,
        ).generate_json()
    )


checks = {
    9: reds_9 + greens_9 + blues_9,
}


def n_666_qubits(d):
    return int(3 / 4 * d**2 + 1 / 4)


def color_code_stabilizers(d) -> List[str]:
    gens = []
    n = n_666_qubits(d)
    for t in ["X", "Z"]:
        for g in checks[d]:
            gens.append(sparse_to_dense_pauli(n, t, g))
    return gens


def generate_offline_color_code_bare_ancilla(params: Params, d: int):
    r = 2 * len(checks[d])
    n = n_666_qubits(d)
    qs = cirq.LineQubit.range(n)
    # r ancilla for the plaquettes and one for the logical observable
    anc = cirq.LineQubit.range(n, n + r + 1)

    experiment = BareAncillaOffline(
        stabilizer_generators=color_code_stabilizers(d),
        logical_observables=["Z" * n],
        data=qs,
        syn=anc,
        noise_model=params.noise_model,
        n_rounds=params.num_rounds_for_offline((d - 1) // 2),
    )

    if params.debug != "true":
        print(filter_ticks(experiment.generate()), file=params.stdout)
        return
