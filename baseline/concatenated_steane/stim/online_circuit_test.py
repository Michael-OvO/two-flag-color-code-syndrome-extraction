###############################################################################
# Created by Balint Pato on 23/11/2022.
# Copyright (c) 2022 Balint Pato. All rights reserved.
###############################################################################


import json
import cirq

import pytest
from concatenated_steane.noise import Noise
from concatenated_steane.stim.filter import filter_ticks
from concatenated_steane.stim.online_circuit import SingleFlagOnlineCircuit


def test_provides_parity_check_matrix():
    expected_checks = [
        [0, 2, 4, 6],
        [1, 2, 5, 6],
        [3, 4, 5, 6],
    ]
    obj = SingleFlagOnlineCircuit(
        checks=expected_checks,
        indices={
            "red": [0],
            "green": [1],
            "blue": [2],
        },
        noise_model=Noise.ITI(p=0.1),
    ).generate_obj()

    assert "checks" in obj

    assert obj["checks"] == expected_checks


def test_provides_parity_check_matrix_with_indices():
    expected_checks = [
        [0, 4, 2, 6],
        [1, 2, 5, 6],
        [3, 4, 5, 6],
    ]
    expected_indices = {
        "red": [0],
        "green": [1],
        "blue": [2],
    }
    obj = SingleFlagOnlineCircuit(
        checks=expected_checks,
        indices=expected_indices,
    ).generate_obj()

    assert "checks" in obj
    assert obj["checks"] == expected_checks

    assert "indices" in obj
    assert obj["indices"] == expected_indices


def test_measure_noisy_measure_x():
    expected_checks = [
        [0, 2, 1],
        [1, 2, 3],
    ]
    obj = SingleFlagOnlineCircuit(
        checks=expected_checks, noise_model=Noise.ITI(0.3)
    ).generate_obj()
    print(filter_ticks(obj["noisy_measure_x"]))
    assert (
        str(filter_ticks(obj["noisy_measure_x"]))
        == """H 4
DEPOLARIZE1(0.3) 4
CX 4 0
DEPOLARIZE2(0.3) 4 0
CX 4 6
DEPOLARIZE2(0.3) 4 6
CX 4 2
DEPOLARIZE2(0.3) 4 2
CX 4 6
DEPOLARIZE2(0.3) 4 6
CX 4 1
DEPOLARIZE2(0.3) 4 1
H 4
DEPOLARIZE1(0.3) 4
X_ERROR(0.3) 4
MR 4
X_ERROR(0.3) 4 6
MR 6
X_ERROR(0.3) 6
H 5
DEPOLARIZE1(0.3) 5
CX 5 1
DEPOLARIZE2(0.3) 5 1
CX 5 7
DEPOLARIZE2(0.3) 5 7
CX 5 2
DEPOLARIZE2(0.3) 5 2
CX 5 7
DEPOLARIZE2(0.3) 5 7
CX 5 3
DEPOLARIZE2(0.3) 5 3
H 5
DEPOLARIZE1(0.3) 5
X_ERROR(0.3) 5
MR 5
X_ERROR(0.3) 5 7
MR 7
X_ERROR(0.3) 7"""
    )


def test_measure_noisy_measure_z():
    expected_checks = [
        [0, 1, 2],
        [1, 2, 3],
    ]
    obj = SingleFlagOnlineCircuit(
        checks=expected_checks, noise_model=Noise.ITI(0.3)
    ).generate_obj()
    print(filter_ticks(obj["noisy_measure_z"]))
    assert (
        str(filter_ticks(obj["noisy_measure_z"]))
        == """H 6
DEPOLARIZE1(0.3) 6
CX 0 4
DEPOLARIZE2(0.3) 0 4
CX 6 4
DEPOLARIZE2(0.3) 6 4
CX 1 4
DEPOLARIZE2(0.3) 1 4
CX 6 4
DEPOLARIZE2(0.3) 6 4
CX 2 4
DEPOLARIZE2(0.3) 2 4
X_ERROR(0.3) 4
MR 4
X_ERROR(0.3) 4
H 6
DEPOLARIZE1(0.3) 6
X_ERROR(0.3) 6
MR 6
X_ERROR(0.3) 6
H 7
DEPOLARIZE1(0.3) 7
CX 1 5
DEPOLARIZE2(0.3) 1 5
CX 7 5
DEPOLARIZE2(0.3) 7 5
CX 2 5
DEPOLARIZE2(0.3) 2 5
CX 7 5
DEPOLARIZE2(0.3) 7 5
CX 3 5
DEPOLARIZE2(0.3) 3 5
X_ERROR(0.3) 5
MR 5
X_ERROR(0.3) 5
H 7
DEPOLARIZE1(0.3) 7
X_ERROR(0.3) 7
MR 7
X_ERROR(0.3) 7"""
    )


def test_measure_noisy_measure_z_separate_measure_reset():
    expected_checks = [
        [0, 1, 2],
        [1, 2, 3],
    ]
    obj = SingleFlagOnlineCircuit(
        checks=expected_checks, noise_model=Noise.ITI(0.3), separate_measure_reset=True
    ).generate_obj()
    import stimcirq

    print("=" * 50)
    print("ideal Z:")
    print("=" * 50)
    print(stimcirq.stim_circuit_to_cirq_circuit(obj["ideal_measure_z"]))

    print("=" * 50)
    print("ideal X:")
    print("=" * 50)
    print(stimcirq.stim_circuit_to_cirq_circuit(obj["ideal_measure_x"]))

    print("=" * 50)
    print("noisy Z:")
    print("=" * 50)
    print(stimcirq.stim_circuit_to_cirq_circuit(obj["noisy_measure_z"]))

    print("=" * 50)
    print("noisy X:")
    print("=" * 50)
    print(stimcirq.stim_circuit_to_cirq_circuit(obj["noisy_measure_x"]))

    print("=" * 50)
    print(filter_ticks(obj["noisy_measure_z"]))

    assert (
        str(filter_ticks(obj["noisy_measure_z"]))
        == """R 6
X_ERROR(0.3) 6
H 6
DEPOLARIZE1(0.3) 6
R 4
X_ERROR(0.3) 4
CX 0 4
DEPOLARIZE2(0.3) 0 4
CX 6 4
DEPOLARIZE2(0.3) 6 4
CX 1 4
DEPOLARIZE2(0.3) 1 4
CX 6 4
DEPOLARIZE2(0.3) 6 4
CX 2 4
DEPOLARIZE2(0.3) 2 4
X_ERROR(0.3) 4
M 4
H 6
DEPOLARIZE1(0.3) 6
X_ERROR(0.3) 6
M 6
R 7
X_ERROR(0.3) 7
H 7
DEPOLARIZE1(0.3) 7
R 5
X_ERROR(0.3) 5
CX 1 5
DEPOLARIZE2(0.3) 1 5
CX 7 5
DEPOLARIZE2(0.3) 7 5
CX 2 5
DEPOLARIZE2(0.3) 2 5
CX 7 5
DEPOLARIZE2(0.3) 7 5
CX 3 5
DEPOLARIZE2(0.3) 3 5
X_ERROR(0.3) 5
M 5
H 7
DEPOLARIZE1(0.3) 7
X_ERROR(0.3) 7
M 7"""
    )


def test_measure_ideal_measure_z():
    expected_checks = [
        [0, 1, 2],
        [1, 2, 3],
    ]
    obj = SingleFlagOnlineCircuit(
        checks=expected_checks, noise_model=Noise.ITI(0.2)
    ).generate_obj()
    print(filter_ticks(obj["ideal_measure_z"]))
    assert (
        str(filter_ticks(obj["ideal_measure_z"]))
        == """R 4 6 5 7
H 6
CX 0 4 6 4 1 4 6 4 2 4
MR 4
H 6
MR 6
H 7
CX 1 5 7 5 2 5 7 5 3 5
MR 5
H 7
MR 7"""
    )


def test_measure_ideal_measure_z_separate_measure_reset():
    expected_checks = [
        [0, 1, 2],
        [1, 2, 3],
    ]
    obj = SingleFlagOnlineCircuit(
        checks=expected_checks,
        noise_model=Noise.ITI(0.2),
        separate_measure_reset=True,
    ).generate_obj()

    print(filter_ticks(obj["ideal_measure_z"]))
    assert (
        str(filter_ticks(obj["ideal_measure_z"]))
        == """R 6
H 6
R 4
CX 0 4 6 4 1 4 6 4 2 4
M 4
H 6
M 6
R 7
H 7
R 5
CX 1 5 7 5 2 5 7 5 3 5
M 5
H 7
M 7"""
    )


def test_json_serialization():
    expected_checks = [
        [0, 2, 4, 6],
        [1, 2, 5, 6],
        [3, 4, 5, 6],
    ]
    j = SingleFlagOnlineCircuit(
        checks=expected_checks,
        indices={
            "red": [0],
            "green": [1],
            "blue": [2],
        },
        noise_model=Noise.ITI(p=0.1),
    ).generate_json()

    print(j)
    expected_json = json.loads(
        r"""{"checks": [[0, 2, 4, 6], [1, 2, 5, 6], [3, 4, 5, 6]], "ideal_measure_x": "R 7 10 8 11 9 12\nH 7\nCX 7 0 7 10 7 2 7 4 7 10 7 6\nH 7\nMR 7 10\nH 8\nCX 8 1 8 11 8 2 8 5 8 11 8 6\nH 8\nMR 8 11\nH 9\nCX 9 3 9 12 9 4 9 5 9 12 9 6\nH 9\nMR 9 12", "ideal_measure_z": "R 7 10 8 11 9 12\nH 10\nCX 0 7 10 7 2 7 4 7 10 7 6 7\nMR 7\nH 10\nMR 10\nH 11\nCX 1 8 11 8 2 8 5 8 11 8 6 8\nMR 8\nH 11\nMR 11\nH 12\nCX 3 9 12 9 4 9 5 9 12 9 6 9\nMR 9\nH 12\nMR 12", "indices": {"blue": [2], "green": [1], "red": [0]}, "input_noise": "", "noisy_measure_x": "H 7\nDEPOLARIZE1(0.1) 7\nCX 7 0\nDEPOLARIZE2(0.1) 7 0\nCX 7 10\nDEPOLARIZE2(0.1) 7 10\nCX 7 2\nDEPOLARIZE2(0.1) 7 2\nCX 7 4\nDEPOLARIZE2(0.1) 7 4\nCX 7 10\nDEPOLARIZE2(0.1) 7 10\nCX 7 6\nDEPOLARIZE2(0.1) 7 6\nH 7\nDEPOLARIZE1(0.1) 7\nX_ERROR(0.1) 7\nMR 7\nX_ERROR(0.1) 7 10\nMR 10\nX_ERROR(0.1) 10\nH 8\nDEPOLARIZE1(0.1) 8\nCX 8 1\nDEPOLARIZE2(0.1) 8 1\nCX 8 11\nDEPOLARIZE2(0.1) 8 11\nCX 8 2\nDEPOLARIZE2(0.1) 8 2\nCX 8 5\nDEPOLARIZE2(0.1) 8 5\nCX 8 11\nDEPOLARIZE2(0.1) 8 11\nCX 8 6\nDEPOLARIZE2(0.1) 8 6\nH 8\nDEPOLARIZE1(0.1) 8\nX_ERROR(0.1) 8\nMR 8\nX_ERROR(0.1) 8 11\nMR 11\nX_ERROR(0.1) 11\nH 9\nDEPOLARIZE1(0.1) 9\nCX 9 3\nDEPOLARIZE2(0.1) 9 3\nCX 9 12\nDEPOLARIZE2(0.1) 9 12\nCX 9 4\nDEPOLARIZE2(0.1) 9 4\nCX 9 5\nDEPOLARIZE2(0.1) 9 5\nCX 9 12\nDEPOLARIZE2(0.1) 9 12\nCX 9 6\nDEPOLARIZE2(0.1) 9 6\nH 9\nDEPOLARIZE1(0.1) 9\nX_ERROR(0.1) 9\nMR 9\nX_ERROR(0.1) 9 12\nMR 12\nX_ERROR(0.1) 12", "noisy_measure_z": "H 10\nDEPOLARIZE1(0.1) 10\nCX 0 7\nDEPOLARIZE2(0.1) 0 7\nCX 10 7\nDEPOLARIZE2(0.1) 10 7\nCX 2 7\nDEPOLARIZE2(0.1) 2 7\nCX 4 7\nDEPOLARIZE2(0.1) 4 7\nCX 10 7\nDEPOLARIZE2(0.1) 10 7\nCX 6 7\nDEPOLARIZE2(0.1) 6 7\nX_ERROR(0.1) 7\nMR 7\nX_ERROR(0.1) 7\nH 10\nDEPOLARIZE1(0.1) 10\nX_ERROR(0.1) 10\nMR 10\nX_ERROR(0.1) 10\nH 11\nDEPOLARIZE1(0.1) 11\nCX 1 8\nDEPOLARIZE2(0.1) 1 8\nCX 11 8\nDEPOLARIZE2(0.1) 11 8\nCX 2 8\nDEPOLARIZE2(0.1) 2 8\nCX 5 8\nDEPOLARIZE2(0.1) 5 8\nCX 11 8\nDEPOLARIZE2(0.1) 11 8\nCX 6 8\nDEPOLARIZE2(0.1) 6 8\nX_ERROR(0.1) 8\nMR 8\nX_ERROR(0.1) 8\nH 11\nDEPOLARIZE1(0.1) 11\nX_ERROR(0.1) 11\nMR 11\nX_ERROR(0.1) 11\nH 12\nDEPOLARIZE1(0.1) 12\nCX 3 9\nDEPOLARIZE2(0.1) 3 9\nCX 12 9\nDEPOLARIZE2(0.1) 12 9\nCX 4 9\nDEPOLARIZE2(0.1) 4 9\nCX 5 9\nDEPOLARIZE2(0.1) 5 9\nCX 12 9\nDEPOLARIZE2(0.1) 12 9\nCX 6 9\nDEPOLARIZE2(0.1) 6 9\nX_ERROR(0.1) 9\nMR 9\nX_ERROR(0.1) 9\nH 12\nDEPOLARIZE1(0.1) 12\nX_ERROR(0.1) 12\nMR 12\nX_ERROR(0.1) 12", "reset_all": "R 0 1 2 3 4 5 6"}"""
    )

    print("====")

    for k, v in json.loads(j).items():
        print(f"{k}:")
        print(v)
        assert k in expected_json
        assert expected_json[k] == v
