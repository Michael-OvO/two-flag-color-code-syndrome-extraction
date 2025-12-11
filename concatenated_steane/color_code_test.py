###############################################################################
# Created by Balint Pato on 04/08/2022.
# Copyright (c) 2022 Balint Pato. All rights reserved.
###############################################################################


from collections import Counter
import io

import pytest
import stim
from concatenated_steane.color_code import *
from concatenated_steane.noise import Noise
from concatenated_steane.params import AncillaType, JobType, Params


@pytest.mark.parametrize(
    "tested_func, noise, n_rounds, bpr",
    [
        (
            generate_offline_color_code_bare_ancilla,
            Noise.CC,
            lambda t: 1,
            lambda n_gens: n_gens + 1,  # for generators (no flags) and a logical
        ),
        (
            generate_offline_color_code_bare_ancilla,
            Noise.PHENO,
            lambda t: (t + 1) ** 2,
            lambda n_gens: n_gens + 1,  # for generators (no flags) and a logical
        ),
    ],
)
@pytest.mark.parametrize(
    "d, n_gens",
    [
        (9, 30 * 2),
    ],
)
def test_offline_ccd(d, n_gens, tested_func, noise, n_rounds, bpr):
    f = io.StringIO()
    tested_func(
        Params(
            ancilla_type=AncillaType.SINGLE_FLAG,
            job_type=JobType.OFFLINE,
            p=0.2,
            noise_model=noise(0.2),
            stdout=f,
        ),
        d,
    )

    circuit = stim.Circuit(f.getvalue()).flattened()
    shot = circuit.compile_detector_sampler().sample(shots=1)[0]
    rps = (
        n_rounds((d - 1) // 2) * 2 + 2
    )  # for each round we have a noisy and an ideal round + 2 at the beginning for gauge measurements
    assert len(shot) == rps * bpr(
        n_gens
    ), f"number of shots is not equal to {rps *  bpr(n_gens)} = {rps} * { bpr(n_gens)}, instead it's {len(shot)}"


def test_online_runs():
    generate_online_color_code_single_flag(
        Params(
            ancilla_type=AncillaType.SINGLE_FLAG,
            job_type=JobType.ONLINE,
            p=0.2,
            noise_model=Noise.SD(0.2),
        ),
        d=9,
    )
