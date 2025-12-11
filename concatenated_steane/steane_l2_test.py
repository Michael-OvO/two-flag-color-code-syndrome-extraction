###############################################################################
# Created by Balint Pato on 23/11/2022.
# Copyright (c) 2022 Balint Pato. All rights reserved.
###############################################################################

from collections import Counter
import io
import pytest
import stim
from concatenated_steane.noise import Noise
from concatenated_steane.params import AncillaType, JobType, Params
from concatenated_steane.steane_l2 import (
    generate,
    generate_offline_steane_l2_bare_ancilla,
)
from concatenated_steane.testing.stim import count_ops


def test_online_job_executes_without_error():
    generate(
        Params(
            ancilla_type=AncillaType.SINGLE_FLAG,
            job_type=JobType.ONLINE,
            p=0.2,
            noise_model=Noise.SD(0.2),
        )
    )


@pytest.mark.parametrize(
    "tested_func, noise, n_rounds, bpr, expected_counter",
    [
        (
            generate_offline_steane_l2_bare_ancilla,
            Noise.CC,
            1,
            48 + 1,  # for generators, (no flags) and a logical 97 bits per round
            Counter(
                {
                    "CX": 1156,
                    "DETECTOR": 343,
                    "H": 192,
                    "MR": 196,
                    "DEPOLARIZE1": 49,
                    "R": 98,
                }
            ),
        ),
        (
            generate_offline_steane_l2_bare_ancilla,
            Noise.PHENO,
            (4 + 1) ** 2,
            48 + 1,  # for generators, (no flags) and a logical 97 bits per round
            Counter(
                {
                    "CX": 15028,
                    "DETECTOR": 5047,
                    "MR": 2548,
                    "H": 2496,
                    "DEPOLARIZE1": 1225,
                    "X_ERROR": 1200,
                    "R": 98,
                }
            ),
        ),
    ],
)
def test_offline_stl2(tested_func, noise, n_rounds, bpr, expected_counter):
    f = io.StringIO()
    tested_func(
        Params(
            ancilla_type=AncillaType.SINGLE_FLAG,
            job_type=JobType.OFFLINE,
            p=0.2,
            noise_model=noise(0.2),
            stdout=f,
        )
    )

    circuit = stim.Circuit(f.getvalue()).flattened()
    shot = circuit.compile_detector_sampler().sample(shots=1)[0]
    rps = (
        n_rounds * 2 + 2
    )  # for each round we have a noisy and an ideal round + 2 at the beginning for gauge measurements
    assert (
        len(shot) == rps * bpr
    ), f"number of shots is not equal to {rps * bpr} = {rps} * {bpr}, instead it's {len(shot)}"

    counter = count_ops(circuit)

    assert counter == expected_counter
