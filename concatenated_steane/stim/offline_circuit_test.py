###############################################################################
# Created by Balint Pato on 02/08/2022.
# Copyright (c) 2022 Balint Pato. All rights reserved.
###############################################################################

import cirq
from concatenated_steane.noise import Noise
from concatenated_steane.observable_measurement import CSSObservableMeasurement

from concatenated_steane.stim.offline_circuit import (
    BareAncillaOffline,
    SingleFlagOffline,
)
from concatenated_steane.stim.filter import filter_ticks


def test_circuit_level_extraction():
    qs = cirq.LineQubit.range(7)
    # 3 ancilla for the plaquettes and one for the logical observable
    anc = cirq.LineQubit.range(7, 11)
    flags = cirq.LineQubit.range(11, 14)

    ideal_syn = [a + len(anc) + len(flags) for a in anc]
    ideal_flag = [f + len(anc) + len(flags) for f in flags]

    depol = Noise.ITI(0.01)

    experiment = SingleFlagOffline(
        stabilizer_generators=["IIIZZZZ", "IZZIIZZ", "ZIZIZIZ"],
        logical_observables=["ZZZZZZZ"],
        data=qs,
        syn=anc,
        flag=flags,
        ideal_flag=ideal_flag,
        ideal_syn=ideal_syn,
        noise_model=depol,
        separate_measure_reset=False,
        n_rounds=(1 + 1) ** 2,
    )

    print(str(filter_ticks(experiment.generate())))
    assert (
        str(filter_ticks(experiment.generate()))
        == """R 0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20
H 18
CX 3 14 18 14 4 14 5 14 18 14 6 14
MR 14
H 18
MR 18
H 19
CX 1 15 19 15 2 15 5 15 19 15 6 15
MR 15
H 19
MR 19
H 20
CX 0 16 20 16 2 16 4 16 20 16 6 16
MR 16
H 20
MR 20
CX 0 17 1 17 2 17 3 17 4 17 5 17 6 17
MR 17
DETECTOR rec[-7]
DETECTOR rec[-6]
DETECTOR rec[-5]
DETECTOR rec[-4]
DETECTOR rec[-3]
DETECTOR rec[-2]
DETECTOR rec[-1]
H 18
CX 3 14 18 14 4 14 5 14 18 14 6 14
MR 14
H 18
MR 18
H 19
CX 1 15 19 15 2 15 5 15 19 15 6 15
MR 15
H 19
MR 19
H 20
CX 0 16 20 16 2 16 4 16 20 16 6 16
MR 16
H 20
MR 20
CX 0 17 1 17 2 17 3 17 4 17 5 17 6 17
MR 17
DETECTOR rec[-7] rec[-14]
DETECTOR rec[-6]
DETECTOR rec[-5] rec[-12]
DETECTOR rec[-4]
DETECTOR rec[-3] rec[-10]
DETECTOR rec[-2]
DETECTOR rec[-1] rec[-8]
REPEAT 4 {
    H 11
    DEPOLARIZE1(0.01) 11
    CX 3 7
    DEPOLARIZE2(0.01) 3 7
    CX 11 7
    DEPOLARIZE2(0.01) 11 7
    CX 4 7
    DEPOLARIZE2(0.01) 4 7
    CX 5 7
    DEPOLARIZE2(0.01) 5 7
    CX 11 7
    DEPOLARIZE2(0.01) 11 7
    CX 6 7
    DEPOLARIZE2(0.01) 6 7
    X_ERROR(0.01) 7
    MR 7
    X_ERROR(0.01) 7
    H 11
    DEPOLARIZE1(0.01) 11
    X_ERROR(0.01) 11
    MR 11
    X_ERROR(0.01) 11
    H 12
    DEPOLARIZE1(0.01) 12
    CX 1 8
    DEPOLARIZE2(0.01) 1 8
    CX 12 8
    DEPOLARIZE2(0.01) 12 8
    CX 2 8
    DEPOLARIZE2(0.01) 2 8
    CX 5 8
    DEPOLARIZE2(0.01) 5 8
    CX 12 8
    DEPOLARIZE2(0.01) 12 8
    CX 6 8
    DEPOLARIZE2(0.01) 6 8
    X_ERROR(0.01) 8
    MR 8
    X_ERROR(0.01) 8
    H 12
    DEPOLARIZE1(0.01) 12
    X_ERROR(0.01) 12
    MR 12
    X_ERROR(0.01) 12
    H 13
    DEPOLARIZE1(0.01) 13
    CX 0 9
    DEPOLARIZE2(0.01) 0 9
    CX 13 9
    DEPOLARIZE2(0.01) 13 9
    CX 2 9
    DEPOLARIZE2(0.01) 2 9
    CX 4 9
    DEPOLARIZE2(0.01) 4 9
    CX 13 9
    DEPOLARIZE2(0.01) 13 9
    CX 6 9
    DEPOLARIZE2(0.01) 6 9
    X_ERROR(0.01) 9
    MR 9
    X_ERROR(0.01) 9
    H 13
    DEPOLARIZE1(0.01) 13
    X_ERROR(0.01) 13
    MR 13
    X_ERROR(0.01) 13
    CX 0 17 1 17 2 17 3 17 4 17 5 17 6 17
    MR 17
    DETECTOR rec[-7] rec[-21]
    DETECTOR rec[-6]
    DETECTOR rec[-5] rec[-19]
    DETECTOR rec[-4]
    DETECTOR rec[-3] rec[-17]
    DETECTOR rec[-2]
    DETECTOR rec[-1] rec[-15]
    H 18
    CX 3 14 18 14 4 14 5 14 18 14 6 14
    MR 14
    H 18
    MR 18
    H 19
    CX 1 15 19 15 2 15 5 15 19 15 6 15
    MR 15
    H 19
    MR 19
    H 20
    CX 0 16 20 16 2 16 4 16 20 16 6 16
    MR 16
    H 20
    MR 20
    CX 0 17 1 17 2 17 3 17 4 17 5 17 6 17
    MR 17
    DETECTOR rec[-7] rec[-14]
    DETECTOR rec[-6]
    DETECTOR rec[-5] rec[-12]
    DETECTOR rec[-4]
    DETECTOR rec[-3] rec[-10]
    DETECTOR rec[-2]
    DETECTOR rec[-1] rec[-8]
}"""
    )


def test_noiseless_logical_observable_shouldnt_change():
    """The noiseless logical observable extraction should not change if
    it has only noiseless operations in between"""
    gens = [
        "IIIXXXX",
        "IXXIIXX",
        "XIXIXIX",
        "IIIZZZZ",
        "IZZIIZZ",
        "ZIZIZIZ",
    ]

    num_gens = len(gens)

    qs = cirq.LineQubit.range(7)
    # 6 ancilla for the plaquettes and one for the logical observable
    anc = cirq.LineQubit.range(7, 7 + num_gens + 1)
    flags = cirq.LineQubit.range(7 + num_gens + 1, 7 + num_gens + 1 + num_gens)

    ideal_syn = [a + len(anc) + len(flags) for a in anc]
    ideal_flag = [f + len(anc) + len(flags) for f in flags]

    depol = Noise.ITI(1)

    experiment = SingleFlagOffline(
        stabilizer_generators=gens,
        logical_observables=["ZZZZZZZ"],
        data=qs,
        syn=anc,
        flag=flags,
        ideal_flag=ideal_flag,
        ideal_syn=ideal_syn,
        noise_model=depol,
        separate_measure_reset=False,
        n_rounds=(1 + 1) ** 2,
    )

    print(filter_ticks(experiment.generate()))

    num_obs = 1
    t = 1

    bits_per_round = num_gens * 2 + num_obs
    num_rounds_per_shot = 2 * (t + 1) ** 2 + 2

    shots = filter_ticks(experiment.generate()).compile_detector_sampler().sample(1000)
    for shot in shots:
        print("==== shot ===== ")
        print(
            "\n".join(
                [
                    "".join(["_1"[int(bit)] for bit in r])
                    for r in shot.reshape((num_rounds_per_shot, bits_per_round))
                ]
            )
        )
        for round in range(2, num_rounds_per_shot):
            if round % 2 == 1:
                logical = shot[(round + 1) * bits_per_round - 1]
                assert logical == False, (
                    f"\n This shot has round {round} a flipped logical observable.\n"
                    + "\n".join(
                        [
                            "".join(["_1"[bit] for bit in r])
                            for r in shot.reshape((num_rounds_per_shot, bits_per_round))
                        ]
                    )
                )
    # pytest.fail()


def test_code_capacity_extraction():
    qs = cirq.LineQubit.range(3)
    anc = cirq.LineQubit.range(3, 7)
    experiment = BareAncillaOffline(
        stabilizer_generators=[
            "IZZ",
            "ZZI",
        ],
        logical_observables=["ZZZ"],
        noise_model=Noise.CC(0.2),
        data=qs,
        syn=anc,
        n_rounds=1,
    )

    print(str(experiment.generate()))
    assert (
        str(experiment.generate())
        == """R 0 1 2 3 4 5 6
CX 1 3
TICK
CX 2 3
TICK
MR 3
TICK
CX 0 4
TICK
CX 1 4
TICK
MR 4
TICK
CX 0 5
TICK
CX 1 5
TICK
CX 2 5
TICK
MR 5
TICK
DETECTOR rec[-3]
DETECTOR rec[-2]
DETECTOR rec[-1]
CX 1 3
TICK
CX 2 3
TICK
MR 3
TICK
CX 0 4
TICK
CX 1 4
TICK
MR 4
TICK
CX 0 5
TICK
CX 1 5
TICK
CX 2 5
TICK
MR 5
TICK
DETECTOR rec[-3] rec[-6]
DETECTOR rec[-2] rec[-5]
DETECTOR rec[-1] rec[-4]
DEPOLARIZE1(0.2) 0 1 2
TICK
CX 1 3
TICK
CX 2 3
TICK
MR 3
TICK
CX 0 4
TICK
CX 1 4
TICK
MR 4
TICK
CX 0 5
TICK
CX 1 5
TICK
CX 2 5
TICK
MR 5
TICK
DETECTOR rec[-3] rec[-9]
DETECTOR rec[-2] rec[-8]
DETECTOR rec[-1] rec[-7]
CX 1 3
TICK
CX 2 3
TICK
MR 3
TICK
CX 0 4
TICK
CX 1 4
TICK
MR 4
TICK
CX 0 5
TICK
CX 1 5
TICK
CX 2 5
TICK
MR 5
TICK
DETECTOR rec[-3] rec[-6]
DETECTOR rec[-2] rec[-5]
DETECTOR rec[-1] rec[-4]"""
    )


def test_pheno_extraction():
    qs = cirq.LineQubit.range(3)
    anc = cirq.LineQubit.range(3, 7)
    experiment = BareAncillaOffline(
        stabilizer_generators=["IZZ", "ZZI"],
        logical_observables=["ZZZ"],
        noise_model=Noise.PHENO(0.2),
        data=qs,
        syn=anc,
        n_rounds=2,
    )

    print(str(experiment.generate()))
    assert (
        str(experiment.generate())
        == """R 0 1 2 3 4 5 6
CX 1 3
TICK
CX 2 3
TICK
MR 3
TICK
CX 0 4
TICK
CX 1 4
TICK
MR 4
TICK
CX 0 5
TICK
CX 1 5
TICK
CX 2 5
TICK
MR 5
TICK
DETECTOR rec[-3]
DETECTOR rec[-2]
DETECTOR rec[-1]
CX 1 3
TICK
CX 2 3
TICK
MR 3
TICK
CX 0 4
TICK
CX 1 4
TICK
MR 4
TICK
CX 0 5
TICK
CX 1 5
TICK
CX 2 5
TICK
MR 5
TICK
DETECTOR rec[-3] rec[-6]
DETECTOR rec[-2] rec[-5]
DETECTOR rec[-1] rec[-4]
REPEAT 2 {
    DEPOLARIZE1(0.2) 0 1 2
    TICK
    CX 1 3
    TICK
    CX 2 3
    TICK
    X_ERROR(0.2) 3
    TICK
    MR 3
    TICK
    CX 0 4
    TICK
    CX 1 4
    TICK
    X_ERROR(0.2) 4
    TICK
    MR 4
    TICK
    CX 0 5
    TICK
    CX 1 5
    TICK
    CX 2 5
    TICK
    MR 5
    TICK
    DETECTOR rec[-3] rec[-9]
    DETECTOR rec[-2] rec[-8]
    DETECTOR rec[-1] rec[-7]
    CX 1 3
    TICK
    CX 2 3
    TICK
    MR 3
    TICK
    CX 0 4
    TICK
    CX 1 4
    TICK
    MR 4
    TICK
    CX 0 5
    TICK
    CX 1 5
    TICK
    CX 2 5
    TICK
    MR 5
    TICK
    DETECTOR rec[-3] rec[-6]
    DETECTOR rec[-2] rec[-5]
    DETECTOR rec[-1] rec[-4]
}"""
    )
