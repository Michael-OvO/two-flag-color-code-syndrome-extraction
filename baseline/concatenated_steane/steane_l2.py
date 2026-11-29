###############################################################################
# Created by Balint Pato on 27/11/2022.
# Copyright (c) 2022 Balint Pato. All rights reserved.
###############################################################################


from enum import Enum

import cirq
from concatenated_steane.observable_measurement import OrderedObservable
from concatenated_steane.params import AncillaType, JobType, Params

from concatenated_steane.stim.filter import filter_ticks
from concatenated_steane.stim.offline_circuit import BareAncillaOffline
from concatenated_steane.stim.online_circuit import (
    SingleFlagOnlineCircuit,
)


def star_shaped_ordering():
    """Provides the star shaped measurement order.
    This ordering generates a distinguishable fault set up to weight 4 fault combinations.
    """

    orderings = []

    # weight 4 stabilizer generatrs
    for i in range(7):
        offset = i * 7
        orderings.append([offset + 0, offset + 1, offset + 2, offset + 6])
        orderings.append([offset + 2, offset + 3, offset + 4, offset + 6])
        orderings.append([offset + 4, offset + 5, offset + 0, offset + 6])

    # fmt: off
    orderings.append([                
            1, 12, 17, 47, 
            2, 7, 18, 42, 
            3, 8, 19, 43,
    ])
     
    orderings.append([
            15, 26, 31, 43, 
            16, 21, 32, 44, 
            17, 22, 33, 45,
    ])
    orderings.append([
            29, 40, 3, 45, 
            30, 35, 4, 46, 
            31, 36, 5, 47,
    ])
    # fmt: on

    colorings = {
        "red": [2, 4, 6, 9, 13, 17, 19, 21],
        "green": [1, 5, 8, 10, 12, 15, 20, 22],
        "blue": [0, 3, 7, 11, 14, 16, 18, 23],
    }
    return orderings, colorings


def generate_offline_steane_l2_bare_ancilla(params: Params):
    # 2 * 24 generators
    r = 48
    n = 49
    qs = cirq.LineQubit.range(n)
    # r ancilla for the plaquettes and one for the logical observable
    anc = cirq.LineQubit.range(n, n + r + 1)

    orderings, _ = star_shaped_ordering()
    stabilizer_gens = [OrderedObservable("X", g) for g in orderings] + [
        OrderedObservable("Z", g) for g in orderings
    ]

    experiment = BareAncillaOffline(
        stabilizer_generators=stabilizer_gens,
        logical_observables=["Z" * n],
        data=qs,
        syn=anc,
        noise_model=params.noise_model,
        n_rounds=params.num_rounds_for_offline(4),
    )

    if params.debug != "true":
        print(filter_ticks(experiment.generate()), file=params.stdout)
        return


def generate_online_single_flag(params: Params):
    orderings, colorings = star_shaped_ordering()
    print(
        SingleFlagOnlineCircuit(
            checks=orderings,
            indices=colorings,
            noise_model=params.noise_model,
            separate_measure_reset=params.separate_measure_reset,
        ).generate_json(),
        file=params.stdout,
    )


def generate(params: Params):
    supported_params = {
        (JobType.ONLINE, AncillaType.SINGLE_FLAG): generate_online_single_flag,
        (JobType.OFFLINE, AncillaType.BARE): generate_offline_steane_l2_bare_ancilla,
    }
    cfg = (params.job_type, params.ancilla_type)
    if cfg not in supported_params:
        supported_vals = "\n".join(
            [f"{j} and {a}" for (j, a) in supported_params.keys()]
        )
        raise ValueError(
            f"Unsupported combination of parameters for steane_l2: {params.job_type} and {params.ancilla_type}. Supported values:\n{supported_vals}"
        )

    supported_params[cfg](params)
