import stim
from typing import List

# Handle both module import and direct execution
if __name__ == "__main__" or "." not in __name__:
    import sys
    import os

    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from circuits.base import (
        compute_distance,
        print_trivial_syndrome_logical_faults,
        reset_with_noise,
        hadamard_with_noise,
        cnot_with_noise,
        measure_with_noise,
    )
else:
    from .base import (
        compute_distance,
        print_trivial_syndrome_logical_faults,
        reset_with_noise,
        hadamard_with_noise,
        cnot_with_noise,
        measure_with_noise,
    )

# ========================================================================================
# DISTANCE 5 [[488]] CODE WITH 2-FLAG AND 3-FLAG IMPLEMENTATIONS (CORRECTED)
# ========================================================================================

# Qubit assignments for distance 5 code
D5_DATA_QUBITS = list(range(17))  # Data qubits: 0-16
D5_ANCILLA_QUBITS = list(range(17, 25))  # Ancilla qubits: 17-24 (8 stabilizers)
D5_FLAG_QUBITS = list(range(25, 35))  # Flag qubits: 25-34 (10 flags total)

# Stabilizer groups from the parity check matrix
D5_STABILIZERS = [
    [0, 1, 2, 3],  # Stabilizer 1 (weight 4)
    [0, 2, 4, 5],  # Stabilizer 2 (weight 4)
    [4, 5, 8, 9],  # Stabilizer 3 (weight 4)
    [8, 9, 12, 13],  # Stabilizer 4 (weight 4)
    [7, 11, 15, 16],  # Stabilizer 5 (weight 4)
    [6, 7, 10, 11],  # Stabilizer 6 (weight 4)
    [10, 11, 14, 15],  # Stabilizer 7 (weight 4)
    [2, 3, 5, 6, 9, 10, 13, 14],  # Stabilizer 8 (weight 8)
]

D5_X_STABILIZERS = D5_STABILIZERS
D5_Z_STABILIZERS = D5_STABILIZERS

# Logical operators for distance 5 code
D5_LOGICAL_X_QUBITS = [0, 1, 4, 8, 12]
D5_LOGICAL_Z_QUBITS = [0, 1, 4, 8, 12]


# ========================================================================================
# FAULT-TOLERANT STABILIZER MEASUREMENT PROTOCOLS
# ========================================================================================


def measure_weight4_stabilizer_single_flag(
    circuit: stim.Circuit,
    data_qubits: List[int],
    ancilla: int,
    flag: int,
    gate_error_rate: float,
    measurement_error_rate: float,
    stabilizer_type: str = "X",
) -> None:
    """
    Measure a weight-4 stabilizer using the single-flag fault-tolerant protocol.

    The single-flag protocol can detect single-qubit errors that occur during
    stabilizer measurement, preventing them from propagating into logical errors.
    The flag qubit detects when an error has occurred during measurement.

    Protocol Structure:
    1. Reset ancilla and flag qubits to |0⟩
    2. Apply basis rotation (H gate) if measuring X-type stabilizer
    3. Entangle data qubits with ancilla using CNOT chain with flag insertions
    4. Measure ancilla (syndrome) and flag (error detection)

    CNOT Pattern for weight-4:
    D0 → A, F → A, D1 → A, D2 → A, F → A, D3 → A

    Args:
        circuit: Quantum circuit to append operations to
        data_qubits: List of 4 data qubits participating in this stabilizer
        ancilla: Ancilla qubit for syndrome measurement
        flag: Flag qubit for error detection
        gate_error_rate: Probability of gate errors during CNOTs
        measurement_error_rate: Probability of measurement readout errors
        stabilizer_type: 'X' for X-type stabilizer, 'Z' for Z-type stabilizer

    Returns:
        None (modifies circuit in-place)

    Measurements Generated:
        - ancilla measurement (syndrome bit)
        - flag measurement (error detection bit)
    """
    assert len(data_qubits) == 4, f"Expected 4 data qubits, got {len(data_qubits)}"

    # Reset qubits
    reset_with_noise(circuit, ancilla, gate_error_rate)
    reset_with_noise(circuit, flag, gate_error_rate)

    if stabilizer_type == "X":
        # For X stabilizer, apply H to ancilla
        hadamard_with_noise(circuit, ancilla, gate_error_rate)

        # X stabilizer flag protocol: data is control for CNOTs to ancilla (unified direction)
        cnot_with_noise(circuit, ancilla, data_qubits[0], gate_error_rate)
        cnot_with_noise(circuit, ancilla, flag, gate_error_rate)
        cnot_with_noise(circuit, ancilla, data_qubits[1], gate_error_rate)
        cnot_with_noise(circuit, ancilla, data_qubits[2], gate_error_rate)
        cnot_with_noise(circuit, ancilla, flag, gate_error_rate)
        cnot_with_noise(circuit, ancilla, data_qubits[3], gate_error_rate)

        # Final H on ancilla
        hadamard_with_noise(circuit, ancilla, gate_error_rate)
    else:  # Z stabilizer
        # For Z stabilizer, apply H to flag
        hadamard_with_noise(circuit, flag, gate_error_rate)

        # Z stabilizer flag protocol: data is control for CNOTs to ancilla
        cnot_with_noise(circuit, data_qubits[0], ancilla, gate_error_rate)
        cnot_with_noise(circuit, flag, ancilla, gate_error_rate)
        cnot_with_noise(circuit, data_qubits[1], ancilla, gate_error_rate)
        cnot_with_noise(circuit, data_qubits[2], ancilla, gate_error_rate)
        cnot_with_noise(circuit, flag, ancilla, gate_error_rate)
        cnot_with_noise(circuit, data_qubits[3], ancilla, gate_error_rate)

        # Final H on flag
        hadamard_with_noise(circuit, flag, gate_error_rate)

    # Measurements: always ancilla first, then flag
    measure_with_noise(circuit, ancilla, measurement_error_rate)
    measure_with_noise(circuit, flag, measurement_error_rate)


def measure_weight8_stabilizer_2flag(
    circuit: stim.Circuit,
    data_qubits: List[int],
    ancilla: int,
    flag1: int,
    flag2: int,
    gate_error_rate: float,
    measurement_error_rate: float,
    stabilizer_type: str = "X",
) -> None:
    """
    Measure a weight-8 stabilizer using the 2-flag fault-tolerant protocol.

    For higher-weight stabilizers, multiple flag qubits are needed to achieve
    fault-tolerance. The 2-flag protocol uses two flag qubits strategically
    placed within the CNOT sequence to detect errors that could propagate
    to logical errors.

    Protocol Structure:
    1. Reset ancilla and both flag qubits to |0⟩
    2. Apply basis rotation if measuring X-type stabilizer
    3. Execute CNOT sequence with strategic flag placements
    4. Measure ancilla and both flags

    CNOT Pattern for weight-8 (2-flag):
    D0 → A, F1 → A, D1 → A, D2 → A, F2 → A, D3 → A,
    D4 → A, D5 → A, F1 → A, D6 → A, F2 → A, D7 → A

    Flag Placement Strategy:
    - Flag1: Early detection after D0, late detection after D5
    - Flag2: Mid-sequence detection after D2, late detection after D6
    - This pattern ensures comprehensive error detection coverage

    Args:
        circuit: Quantum circuit to append operations to
        data_qubits: List of 8 data qubits participating in this stabilizer
        ancilla: Ancilla qubit for syndrome measurement
        flag1: First flag qubit for error detection
        flag2: Second flag qubit for error detection
        gate_error_rate: Probability of gate errors during CNOTs
        measurement_error_rate: Probability of measurement readout errors
        stabilizer_type: 'X' for X-type stabilizer, 'Z' for Z-type stabilizer

    Returns:
        None (modifies circuit in-place)

    Measurements Generated:
        - ancilla measurement (syndrome bit)
        - flag1 measurement (error detection bit)
        - flag2 measurement (error detection bit)
    """
    assert len(data_qubits) == 8, f"Expected 8 data qubits, got {len(data_qubits)}"

    # Reset ancilla
    reset_with_noise(circuit, ancilla, gate_error_rate)

    # Reset and prepare flags
    reset_with_noise(circuit, flag1, gate_error_rate)
    reset_with_noise(circuit, flag2, gate_error_rate)

    if stabilizer_type == "X":
        # For X stabilizer, apply H to ancilla
        hadamard_with_noise(circuit, ancilla, gate_error_rate)

        # X stabilizer pattern: data/flags control CNOTs to ancilla (unified direction)
        cnot_with_noise(circuit, ancilla, data_qubits[0], gate_error_rate)
        cnot_with_noise(circuit, ancilla, flag1, gate_error_rate)
        cnot_with_noise(circuit, ancilla, data_qubits[1], gate_error_rate)
        cnot_with_noise(circuit, ancilla, data_qubits[2], gate_error_rate)
        cnot_with_noise(circuit, ancilla, flag2, gate_error_rate)
        cnot_with_noise(circuit, ancilla, data_qubits[3], gate_error_rate)
        cnot_with_noise(circuit, ancilla, data_qubits[4], gate_error_rate)
        cnot_with_noise(circuit, ancilla, data_qubits[5], gate_error_rate)
        cnot_with_noise(circuit, ancilla, flag1, gate_error_rate)
        cnot_with_noise(circuit, ancilla, data_qubits[6], gate_error_rate)
        cnot_with_noise(circuit, ancilla, flag2, gate_error_rate)
        cnot_with_noise(circuit, ancilla, data_qubits[7], gate_error_rate)

        # Final H on ancilla
        hadamard_with_noise(circuit, ancilla, gate_error_rate)
    else:  # Z stabilizer
        # For Z stabilizer, apply H to flags
        hadamard_with_noise(circuit, flag1, gate_error_rate)
        hadamard_with_noise(circuit, flag2, gate_error_rate)

        # Z stabilizer pattern: data/flags control CNOTs to ancilla
        cnot_with_noise(circuit, data_qubits[0], ancilla, gate_error_rate)
        cnot_with_noise(circuit, flag1, ancilla, gate_error_rate)
        cnot_with_noise(circuit, data_qubits[1], ancilla, gate_error_rate)
        cnot_with_noise(circuit, data_qubits[2], ancilla, gate_error_rate)
        cnot_with_noise(circuit, flag2, ancilla, gate_error_rate)
        cnot_with_noise(circuit, data_qubits[3], ancilla, gate_error_rate)
        cnot_with_noise(circuit, data_qubits[4], ancilla, gate_error_rate)
        cnot_with_noise(circuit, data_qubits[5], ancilla, gate_error_rate)
        cnot_with_noise(circuit, flag1, ancilla, gate_error_rate)
        cnot_with_noise(circuit, data_qubits[6], ancilla, gate_error_rate)
        cnot_with_noise(circuit, flag2, ancilla, gate_error_rate)
        cnot_with_noise(circuit, data_qubits[7], ancilla, gate_error_rate)

        # Final H on flags
        hadamard_with_noise(circuit, flag1, gate_error_rate)
        hadamard_with_noise(circuit, flag2, gate_error_rate)

    # Measurements: always ancilla first, then flags
    measure_with_noise(circuit, ancilla, measurement_error_rate)
    measure_with_noise(circuit, flag1, measurement_error_rate)
    measure_with_noise(circuit, flag2, measurement_error_rate)


def measure_weight8_stabilizer_1flag(
    circuit: stim.Circuit,
    data_qubits: List[int],
    ancilla: int,
    flag: int,
    gate_error_rate: float,
    measurement_error_rate: float,
    stabilizer_type: str = "X",
) -> None:
    """
    Measure a weight-8 stabilizer using the 1-flag fault-tolerant protocol.

    The 1-flag protocol provides basic error detection for weight-8 stabilizers
    using a single flag qubit strategically placed within the CNOT sequence.
    This follows the pattern from steane_circuit_level.py for weight-8 stabilizers.

    Protocol Structure:
    1. Reset ancilla and flag qubit to |0⟩
    2. Apply basis rotation if measuring X-type stabilizer
    3. Execute CNOT sequence with strategic flag placement
    4. Measure ancilla and flag

    CNOT Pattern for weight-8 (1-flag):
    For X: A → D0, A → F, A → D1, ..., A → D6, A → F, A → D7
    For Z: D0 → A, F → A, D1 → A, ..., D6 → A, F → A, D7 → A

    Flag Placement Strategy (from steane_circuit_level.py):
    - Flag after position 0 and before position 7
    - This is the "HACK from C++ code" pattern that works for weight-8

    Args:
        circuit: Quantum circuit to append operations to
        data_qubits: List of 8 data qubits participating in this stabilizer
        ancilla: Ancilla qubit for syndrome measurement
        flag: Flag qubit for error detection
        gate_error_rate: Probability of gate errors during CNOTs
        measurement_error_rate: Probability of measurement readout errors
        stabilizer_type: 'X' for X-type stabilizer, 'Z' for Z-type stabilizer

    Returns:
        None (modifies circuit in-place)

    Measurements Generated:
        - ancilla measurement (syndrome bit)
        - flag measurement (error detection bit)
    """
    assert len(data_qubits) == 8, f"Expected 8 data qubits, got {len(data_qubits)}"

    if stabilizer_type == "X":
        # X stabilizer pattern (from steane_circuit_level.py)
        reset_with_noise(circuit, flag, gate_error_rate)
        reset_with_noise(circuit, ancilla, gate_error_rate)
        hadamard_with_noise(circuit, ancilla, gate_error_rate)

        # Weight-8 stabilizer: use HACK from C++ code - flag after position 0 and before position 7
        cnot_sequence = (
            [data_qubits[0], flag] + data_qubits[1:7] + [flag, data_qubits[7]]
        )

        for target in cnot_sequence:
            cnot_with_noise(circuit, ancilla, target, gate_error_rate)

        hadamard_with_noise(circuit, ancilla, gate_error_rate)
        measure_with_noise(circuit, ancilla, measurement_error_rate)
        measure_with_noise(circuit, flag, measurement_error_rate)

    else:  # Z stabilizer pattern (from steane_circuit_level.py)
        reset_with_noise(circuit, flag, gate_error_rate)
        hadamard_with_noise(circuit, flag, gate_error_rate)
        reset_with_noise(circuit, ancilla, gate_error_rate)

        # Weight-8 stabilizer: use HACK from C++ code - flag after position 0 and before position 7
        cnot_sequence = [(data_qubits[0], ancilla), (flag, ancilla)]
        cnot_sequence.extend([(qubit, ancilla) for qubit in data_qubits[1:7]])
        cnot_sequence.extend([(flag, ancilla), (data_qubits[7], ancilla)])

        for control, target in cnot_sequence:
            cnot_with_noise(circuit, control, target, gate_error_rate)

        measure_with_noise(circuit, ancilla, measurement_error_rate)
        hadamard_with_noise(circuit, flag, gate_error_rate)
        measure_with_noise(circuit, flag, measurement_error_rate)


def measure_weight8_stabilizer_3flag(
    circuit: stim.Circuit,
    data_qubits: List[int],
    ancilla: int,
    flag1: int,
    flag2: int,
    flag3: int,
    gate_error_rate: float,
    measurement_error_rate: float,
    stabilizer_type: str = "X",
) -> None:
    """
    Measure a weight-8 stabilizer using the 3-flag fault-tolerant protocol.

    The 3-flag protocol provides enhanced error detection capabilities for weight-8
    stabilizers by using three strategically placed flag qubits. This protocol
    offers improved fault-tolerance compared to the 2-flag approach.

    Protocol Structure:
    1. Reset ancilla and all three flag qubits to |0⟩
    2. Apply basis rotation if measuring X-type stabilizer
    3. Execute CNOT sequence with optimized 3-flag placements
    4. Measure ancilla and all three flags

    CNOT Pattern for weight-8 (3-flag):
    D0 → A, F1 → A, D1 → A, F2 → A, D2 → A, D3 → A, F3 → A,
    D4 → A, D5 → A, F1 → A, D6 → A, F3 → A, F2 → A, D7 → A

    Advanced Flag Placement Strategy:
    - Flag1: Early detection (after D0) and mid-late detection (after D5)
    - Flag2: Early-mid detection (after D1) and final detection (before D7)
    - Flag3: Mid detection (after D3) and late detection (after D6)
    - Triple overlap provides redundant error detection

    Args:
        circuit: Quantum circuit to append operations to
        data_qubits: List of 8 data qubits participating in this stabilizer
        ancilla: Ancilla qubit for syndrome measurement
        flag1: First flag qubit for error detection
        flag2: Second flag qubit for error detection
        flag3: Third flag qubit for error detection
        gate_error_rate: Probability of gate errors during CNOTs
        measurement_error_rate: Probability of measurement readout errors
        stabilizer_type: 'X' for X-type stabilizer, 'Z' for Z-type stabilizer

    Returns:
        None (modifies circuit in-place)

    Measurements Generated:
        - ancilla measurement (syndrome bit)
        - flag1 measurement (error detection bit)
        - flag2 measurement (error detection bit)
        - flag3 measurement (error detection bit)
    """
    assert len(data_qubits) == 8, f"Expected 8 data qubits, got {len(data_qubits)}"

    # Reset ancilla
    reset_with_noise(circuit, ancilla, gate_error_rate)

    # Reset flags
    reset_with_noise(circuit, flag1, gate_error_rate)
    reset_with_noise(circuit, flag2, gate_error_rate)
    reset_with_noise(circuit, flag3, gate_error_rate)

    if stabilizer_type == "X":
        # For X stabilizer, apply H to ancilla
        hadamard_with_noise(circuit, ancilla, gate_error_rate)

        # X stabilizer pattern with 3 flags (unified direction)
        cnot_with_noise(circuit, ancilla, data_qubits[0], gate_error_rate)
        cnot_with_noise(circuit, ancilla, flag1, gate_error_rate)
        cnot_with_noise(circuit, ancilla, data_qubits[1], gate_error_rate)
        cnot_with_noise(circuit, ancilla, flag2, gate_error_rate)
        cnot_with_noise(circuit, ancilla, data_qubits[2], gate_error_rate)
        cnot_with_noise(circuit, ancilla, data_qubits[3], gate_error_rate)
        cnot_with_noise(circuit, ancilla, flag3, gate_error_rate)
        cnot_with_noise(circuit, ancilla, data_qubits[4], gate_error_rate)
        cnot_with_noise(circuit, ancilla, data_qubits[5], gate_error_rate)
        cnot_with_noise(circuit, ancilla, flag1, gate_error_rate)
        cnot_with_noise(circuit, ancilla, data_qubits[6], gate_error_rate)
        cnot_with_noise(circuit, ancilla, flag3, gate_error_rate)
        cnot_with_noise(circuit, ancilla, flag2, gate_error_rate)
        cnot_with_noise(circuit, ancilla, data_qubits[7], gate_error_rate)

        # Final H on ancilla
        hadamard_with_noise(circuit, ancilla, gate_error_rate)
    else:  # Z stabilizer
        # For Z stabilizer, apply H to flags
        hadamard_with_noise(circuit, flag1, gate_error_rate)
        hadamard_with_noise(circuit, flag2, gate_error_rate)
        hadamard_with_noise(circuit, flag3, gate_error_rate)

        # Z stabilizer pattern with 3 flags
        cnot_with_noise(circuit, data_qubits[0], ancilla, gate_error_rate)
        cnot_with_noise(circuit, flag1, ancilla, gate_error_rate)
        cnot_with_noise(circuit, data_qubits[1], ancilla, gate_error_rate)
        cnot_with_noise(circuit, flag2, ancilla, gate_error_rate)
        cnot_with_noise(circuit, data_qubits[2], ancilla, gate_error_rate)
        cnot_with_noise(circuit, data_qubits[3], ancilla, gate_error_rate)
        cnot_with_noise(circuit, flag3, ancilla, gate_error_rate)
        cnot_with_noise(circuit, data_qubits[4], ancilla, gate_error_rate)
        cnot_with_noise(circuit, data_qubits[5], ancilla, gate_error_rate)
        cnot_with_noise(circuit, flag1, ancilla, gate_error_rate)
        cnot_with_noise(circuit, data_qubits[6], ancilla, gate_error_rate)
        cnot_with_noise(circuit, flag3, ancilla, gate_error_rate)
        cnot_with_noise(circuit, flag2, ancilla, gate_error_rate)
        cnot_with_noise(circuit, data_qubits[7], ancilla, gate_error_rate)

        # Final H on flags
        hadamard_with_noise(circuit, flag1, gate_error_rate)
        hadamard_with_noise(circuit, flag2, gate_error_rate)
        hadamard_with_noise(circuit, flag3, gate_error_rate)

    # Measurements: always ancilla first, then flags
    measure_with_noise(circuit, ancilla, measurement_error_rate)
    measure_with_noise(circuit, flag1, measurement_error_rate)
    measure_with_noise(circuit, flag2, measurement_error_rate)
    measure_with_noise(circuit, flag3, measurement_error_rate)


# ========================================================================================
# COMPLETE QUANTUM ERROR CORRECTION CIRCUIT CONSTRUCTORS
# ========================================================================================


def create_d5_circuit_level_2flag(
    error_rate: float = 0.001,
    measurement_error: bool = True,
    initial_observable: bool = False,
    experiment_type_logical_z: bool = True,
    skip_x_stabilizers: bool = False,
    construct_full: bool = False,
) -> stim.Circuit:
    """
    Construct a complete distance-5 [[488]] quantum error correction circuit using 2-flag protocol.

    This function builds a full QEC circuit with three measurement rounds:
    1. Initial syndrome measurement (no noise, establishes baseline)
    2. Noisy measurement round (detects errors that occurred on data qubits)
    3. Final syndrome measurement (no noise, for final error syndrome)

    Circuit Architecture:
    - 7 weight-4 stabilizers measured with single-flag protocol
    - 1 weight-8 stabilizer measured with 2-flag protocol
    - Both X and Z type measurements (CSS code structure)
    - Comprehensive detector network for syndrome comparison

    Error Model:
    - Depolarizing noise on data qubits between rounds
    - Gate errors during CNOT operations
    - Measurement errors during readout

    Args:
        error_rate: Physical error rate for gates and measurements (default: 0.1%)
        measurement_error: Whether to include measurement errors (default: True)
        initial_observable: Whether to measure logical observable initially (default: False)
        experiment_type_logical_z: Whether to perform Z-type or X-type experiment (default: True)
        skip_x_stabilizers: Whether to skip X stabilizer measurements (default: False)
        construct_full: When True, ensures both logical X and Z are not skipped (overrides skip_x_stabilizers) (default: False)

    Returns:
        stim.Circuit: Complete QEC circuit ready for distance calculation

    Circuit Flow:
        Data Init → Round 1 (noiseless) → [Observable] → Noise → Round 2 → Round 3 → Logical Observable
    """
    circuit = stim.Circuit()
    measurement_error_rate = error_rate if measurement_error else 0.0
    
    # If construct_full is True, override skip_x_stabilizers to False
    effective_skip_x = False if construct_full else skip_x_stabilizers

    # Initialize data qubits in |0⟩ state
    for qubit in D5_DATA_QUBITS:
        reset_with_noise(circuit, qubit, 0.0)
    circuit.append("TICK")

    if not experiment_type_logical_z:
        for q in D5_DATA_QUBITS:
            hadamard_with_noise(circuit, q, 0.0)

    # First round of stabilizer measurements (no noise)
    # Weight-4 stabilizers with single flag
    if not effective_skip_x:
        for i in range(7):
            ancilla = D5_ANCILLA_QUBITS[i]
            flag = D5_FLAG_QUBITS[i]
            x_qubits = D5_X_STABILIZERS[i]
            measure_weight4_stabilizer_single_flag(
                circuit, x_qubits, ancilla, flag, 0.0, 0.0, "X"
            )

    # Weight-8 stabilizer with 2-flag protocol
    weight8_ancilla = D5_ANCILLA_QUBITS[7]
    weight8_flags = D5_FLAG_QUBITS[7:9]
    weight8_data = D5_X_STABILIZERS[7]
    if not effective_skip_x:
        measure_weight8_stabilizer_2flag(
            circuit,
            weight8_data,
            weight8_ancilla,
            weight8_flags[0],
            weight8_flags[1],
            0.0,
            0.0,
            "X",
        )

    # Z stabilizers
    for i in range(7):
        ancilla = D5_ANCILLA_QUBITS[i]
        flag = D5_FLAG_QUBITS[i]
        z_qubits = D5_Z_STABILIZERS[i]
        measure_weight4_stabilizer_single_flag(
            circuit, z_qubits, ancilla, flag, 0.0, 0.0, "Z"
        )

    measure_weight8_stabilizer_2flag(
        circuit,
        weight8_data,
        weight8_ancilla,
        weight8_flags[0],
        weight8_flags[1],
        0.0,
        0.0,
        "Z",
    )
    circuit.append("TICK")

    # Optional initial logical observable
    if initial_observable:
        z_targets = []
        for i, qubit in enumerate(D5_LOGICAL_Z_QUBITS):
            z_targets.append(stim.target_z(qubit))
            if i < len(D5_LOGICAL_Z_QUBITS) - 1:
                z_targets.append(stim.target_combiner())
        circuit.append("MPP", z_targets)
        circuit.append("OBSERVABLE_INCLUDE", [stim.target_rec(-1)], 1)
        circuit.append("TICK")

    # Apply noise to data qubits
    for qubit in D5_DATA_QUBITS:
        if error_rate > 0:
            circuit.append("DEPOLARIZE1", [qubit], error_rate)
    circuit.append("TICK")


    # # Second round with noise (same structure as first round)
    if not effective_skip_x:
        for i in range(7):
            ancilla = D5_ANCILLA_QUBITS[i]
            flag = D5_FLAG_QUBITS[i]
            x_qubits = D5_X_STABILIZERS[i]
            measure_weight4_stabilizer_single_flag(
                circuit, x_qubits, ancilla, flag, error_rate, measurement_error_rate, "X"
            )

        measure_weight8_stabilizer_2flag(
            circuit,
            weight8_data,
            weight8_ancilla,
            weight8_flags[0],
            weight8_flags[1],
            error_rate,
            measurement_error_rate,
            "X",
        )

    for i in range(7):
        ancilla = D5_ANCILLA_QUBITS[i]
        flag = D5_FLAG_QUBITS[i]
        z_qubits = D5_Z_STABILIZERS[i]
        measure_weight4_stabilizer_single_flag(
            circuit, z_qubits, ancilla, flag, error_rate, measurement_error_rate, "Z"
        )

    measure_weight8_stabilizer_2flag(
        circuit,
        weight8_data,
        weight8_ancilla,
        weight8_flags[0],
        weight8_flags[1],
        error_rate,
        measurement_error_rate,
        "Z",
    )

    # Add detectors
    # Total measurements per round: 7×2 + 1×3 = 17 for X, 17 for Z = 34 total
    measurements_per_round = 17 if effective_skip_x else 34
    first_round_offset = -measurements_per_round
    if initial_observable:
        first_round_offset -= 1

    for i in range(measurements_per_round):
        circuit.append(
            "DETECTOR",
            [stim.target_rec(-measurements_per_round + i), stim.target_rec(first_round_offset - measurements_per_round + i)],
        )

    circuit.append("TICK")

    if not effective_skip_x:
    # # Final round (no noise)
        for i in range(7):
            ancilla = D5_ANCILLA_QUBITS[i]
            flag = D5_FLAG_QUBITS[i]
            x_qubits = D5_X_STABILIZERS[i]
            measure_weight4_stabilizer_single_flag(
                circuit, x_qubits, ancilla, flag, 0.0, 0.0, "X"
            )

        measure_weight8_stabilizer_2flag(
            circuit,
            weight8_data,
            weight8_ancilla,
            weight8_flags[0],
            weight8_flags[1],
            0.0,
            0.0,
            "X",
        )

    for i in range(7):
        ancilla = D5_ANCILLA_QUBITS[i]
        flag = D5_FLAG_QUBITS[i]
        z_qubits = D5_Z_STABILIZERS[i]
        measure_weight4_stabilizer_single_flag(
            circuit, z_qubits, ancilla, flag, 0.0, 0.0, "Z"
        )

    measure_weight8_stabilizer_2flag(
        circuit,
        weight8_data,
        weight8_ancilla,
        weight8_flags[0],
        weight8_flags[1],
        0.0,
        0.0,
        "Z",
    )

    # Add detectors comparing rounds 2 and 3
    for i in range(measurements_per_round):
        circuit.append(
            "DETECTOR",
            [stim.target_rec(-measurements_per_round + i), stim.target_rec(-2*measurements_per_round + i)],
        )

    circuit.append("TICK")

    # Final logical observable
    z_targets = []
    for i, qubit in enumerate(D5_LOGICAL_Z_QUBITS):
        z_targets.append(
            stim.target_z(qubit) if experiment_type_logical_z else stim.target_x(qubit)
        )
        if i < len(D5_LOGICAL_Z_QUBITS) - 1:
            z_targets.append(stim.target_combiner())
    circuit.append("MPP", z_targets)
    circuit.append("OBSERVABLE_INCLUDE", [stim.target_rec(-1)], 1)

    return circuit


def create_d5_circuit_level_1flag(
    error_rate: float = 0.001,
    measurement_error: bool = True,
    initial_observable: bool = False,
) -> stim.Circuit:
    """
    Construct a complete distance-5 [[488]] quantum error correction circuit using 1-flag protocol.

    This basic version uses a 1-flag protocol for the weight-8 stabilizer, providing
    minimal fault-tolerance for higher-weight stabilizers while keeping resource
    requirements low.

    Circuit Architecture:
    - 7 weight-4 stabilizers measured with single-flag protocol
    - 1 weight-8 stabilizer measured with 1-flag protocol (basic)
    - Both X and Z type measurements (CSS code structure)
    - Basic detector network for syndrome comparison

    Features:
    - Minimal resource overhead for weight-8 stabilizer
    - Basic error detection capability
    - Lowest complexity flag protocol

    Args:
        error_rate: Physical error rate for gates and measurements (default: 0.1%)
        measurement_error: Whether to include measurement errors (default: True)
        initial_observable: Whether to measure logical observable initially (default: False)

    Returns:
        stim.Circuit: Complete QEC circuit with basic 1-flag protocol

    Comparison with multi-flag:
        - Fewer measurements per round: 32 vs 34/36 (fewer flag measurements)
        - Basic error detection for weight-8 stabilizer
        - Lower resource requirements
    """
    circuit = stim.Circuit()
    measurement_error_rate = error_rate if measurement_error else 0.0

    # Initialize data qubits
    for qubit in D5_DATA_QUBITS:
        reset_with_noise(circuit, qubit, 0.0)
    circuit.append("TICK")

    # First round (no noise)
    for i in range(7):
        ancilla = D5_ANCILLA_QUBITS[i]
        flag = D5_FLAG_QUBITS[i]
        x_qubits = D5_X_STABILIZERS[i]
        measure_weight4_stabilizer_single_flag(
            circuit, x_qubits, ancilla, flag, 0.0, 0.0, "X"
        )

    weight8_ancilla = D5_ANCILLA_QUBITS[7]
    weight8_flag = D5_FLAG_QUBITS[7]  # Only 1 flag
    weight8_data = D5_X_STABILIZERS[7]
    measure_weight8_stabilizer_1flag(
        circuit, weight8_data, weight8_ancilla, weight8_flag, 0.0, 0.0, "X"
    )

    for i in range(7):
        ancilla = D5_ANCILLA_QUBITS[i]
        flag = D5_FLAG_QUBITS[i]
        z_qubits = D5_Z_STABILIZERS[i]
        measure_weight4_stabilizer_single_flag(
            circuit, z_qubits, ancilla, flag, 0.0, 0.0, "Z"
        )

    measure_weight8_stabilizer_1flag(
        circuit, weight8_data, weight8_ancilla, weight8_flag, 0.0, 0.0, "Z"
    )
    circuit.append("TICK")

    if initial_observable:
        z_targets = []
        for i, qubit in enumerate(D5_LOGICAL_Z_QUBITS):
            z_targets.append(stim.target_z(qubit))
            if i < len(D5_LOGICAL_Z_QUBITS) - 1:
                z_targets.append(stim.target_combiner())
        circuit.append("MPP", z_targets)
        circuit.append("OBSERVABLE_INCLUDE", [stim.target_rec(-1)], 1)
        circuit.append("TICK")

    # Apply noise
    for qubit in D5_DATA_QUBITS:
        if error_rate > 0:
            circuit.append("DEPOLARIZE1", [qubit], error_rate)
    circuit.append("TICK")

    # Second round with noise
    for i in range(7):
        ancilla = D5_ANCILLA_QUBITS[i]
        flag = D5_FLAG_QUBITS[i]
        x_qubits = D5_X_STABILIZERS[i]
        measure_weight4_stabilizer_single_flag(
            circuit, x_qubits, ancilla, flag, error_rate, measurement_error_rate, "X"
        )

    measure_weight8_stabilizer_1flag(
        circuit,
        weight8_data,
        weight8_ancilla,
        weight8_flag,
        error_rate,
        measurement_error_rate,
        "X",
    )

    for i in range(7):
        ancilla = D5_ANCILLA_QUBITS[i]
        flag = D5_FLAG_QUBITS[i]
        z_qubits = D5_Z_STABILIZERS[i]
        measure_weight4_stabilizer_single_flag(
            circuit, z_qubits, ancilla, flag, error_rate, measurement_error_rate, "Z"
        )

    measure_weight8_stabilizer_1flag(
        circuit,
        weight8_data,
        weight8_ancilla,
        weight8_flag,
        error_rate,
        measurement_error_rate,
        "Z",
    )

    # Add detectors
    # Total: 7×2 + 1×2 = 16 for X, 16 for Z = 32 total
    first_round_offset = -32
    if initial_observable:
        first_round_offset -= 1

    for i in range(32):
        circuit.append(
            "DETECTOR",
            [stim.target_rec(-32 + i), stim.target_rec(first_round_offset - 32 + i)],
        )

    circuit.append("TICK")

    # Final round (no noise)
    for i in range(7):
        ancilla = D5_ANCILLA_QUBITS[i]
        flag = D5_FLAG_QUBITS[i]
        x_qubits = D5_X_STABILIZERS[i]
        measure_weight4_stabilizer_single_flag(
            circuit, x_qubits, ancilla, flag, 0.0, 0.0, "X"
        )

    measure_weight8_stabilizer_1flag(
        circuit, weight8_data, weight8_ancilla, weight8_flag, 0.0, 0.0, "X"
    )

    for i in range(7):
        ancilla = D5_ANCILLA_QUBITS[i]
        flag = D5_FLAG_QUBITS[i]
        z_qubits = D5_Z_STABILIZERS[i]
        measure_weight4_stabilizer_single_flag(
            circuit, z_qubits, ancilla, flag, 0.0, 0.0, "Z"
        )

    measure_weight8_stabilizer_1flag(
        circuit, weight8_data, weight8_ancilla, weight8_flag, 0.0, 0.0, "Z"
    )

    # Add detectors comparing rounds 2 and 3
    for i in range(32):
        circuit.append(
            "DETECTOR",
            [stim.target_rec(-32 + i), stim.target_rec(-64 + i)],
        )

    circuit.append("TICK")

    # Final logical observable
    z_targets = []
    for i, qubit in enumerate(D5_LOGICAL_Z_QUBITS):
        z_targets.append(stim.target_z(qubit))
        if i < len(D5_LOGICAL_Z_QUBITS) - 1:
            z_targets.append(stim.target_combiner())
    circuit.append("MPP", z_targets)
    circuit.append("OBSERVABLE_INCLUDE", [stim.target_rec(-1)], 1)

    return circuit


def create_d5_circuit_level_3flag(
    error_rate: float = 0.001,
    measurement_error: bool = True,
    initial_observable: bool = False,
) -> stim.Circuit:
    """
    Construct a complete distance-5 [[488]] quantum error correction circuit using 3-flag protocol.

    This advanced version uses a 3-flag protocol for the weight-8 stabilizer, providing
    enhanced fault-tolerance compared to the 2-flag version. The additional flag qubit
    offers more sophisticated error detection capabilities.

    Circuit Architecture:
    - 7 weight-4 stabilizers measured with single-flag protocol
    - 1 weight-8 stabilizer measured with 3-flag protocol (enhanced)
    - Both X and Z type measurements (CSS code structure)
    - Advanced detector network for comprehensive syndrome tracking

    Enhanced Features:
    - Triple-redundant error detection for weight-8 stabilizer
    - Improved fault-tolerance threshold
    - More detailed error syndrome information

    Args:
        error_rate: Physical error rate for gates and measurements (default: 0.1%)
        measurement_error: Whether to include measurement errors (default: True)
        initial_observable: Whether to measure logical observable initially (default: False)

    Returns:
        stim.Circuit: Complete QEC circuit with enhanced 3-flag protocol

    Comparison with 2-flag:
        - More measurements per round: 36 vs 34 (additional flag measurements)
        - Enhanced error detection for weight-8 stabilizer
        - Potentially higher fault-tolerance threshold
    """
    circuit = stim.Circuit()
    measurement_error_rate = error_rate if measurement_error else 0.0

    # Initialize data qubits
    for qubit in D5_DATA_QUBITS:
        reset_with_noise(circuit, qubit, 0.0)
    circuit.append("TICK")

    # First round (no noise)
    for i in range(7):
        ancilla = D5_ANCILLA_QUBITS[i]
        flag = D5_FLAG_QUBITS[i]
        x_qubits = D5_X_STABILIZERS[i]
        measure_weight4_stabilizer_single_flag(
            circuit, x_qubits, ancilla, flag, 0.0, 0.0, "X"
        )

    weight8_ancilla = D5_ANCILLA_QUBITS[7]
    weight8_flags = D5_FLAG_QUBITS[7:10]  # 3 flags
    weight8_data = D5_X_STABILIZERS[7]
    measure_weight8_stabilizer_3flag(
        circuit,
        weight8_data,
        weight8_ancilla,
        weight8_flags[0],
        weight8_flags[1],
        weight8_flags[2],
        0.0,
        0.0,
        "X",
    )

    for i in range(7):
        ancilla = D5_ANCILLA_QUBITS[i]
        flag = D5_FLAG_QUBITS[i]
        z_qubits = D5_Z_STABILIZERS[i]
        measure_weight4_stabilizer_single_flag(
            circuit, z_qubits, ancilla, flag, 0.0, 0.0, "Z"
        )

    measure_weight8_stabilizer_3flag(
        circuit,
        weight8_data,
        weight8_ancilla,
        weight8_flags[0],
        weight8_flags[1],
        weight8_flags[2],
        0.0,
        0.0,
        "Z",
    )
    circuit.append("TICK")

    if initial_observable:
        z_targets = []
        for i, qubit in enumerate(D5_LOGICAL_Z_QUBITS):
            z_targets.append(stim.target_z(qubit))
            if i < len(D5_LOGICAL_Z_QUBITS) - 1:
                z_targets.append(stim.target_combiner())
        circuit.append("MPP", z_targets)
        circuit.append("OBSERVABLE_INCLUDE", [stim.target_rec(-1)], 1)
        circuit.append("TICK")

    # Apply noise
    for qubit in D5_DATA_QUBITS:
        if error_rate > 0:
            circuit.append("DEPOLARIZE1", [qubit], error_rate)
    circuit.append("TICK")

    # Second round with noise
    for i in range(7):
        ancilla = D5_ANCILLA_QUBITS[i]
        flag = D5_FLAG_QUBITS[i]
        x_qubits = D5_X_STABILIZERS[i]
        measure_weight4_stabilizer_single_flag(
            circuit, x_qubits, ancilla, flag, error_rate, measurement_error_rate, "X"
        )

    measure_weight8_stabilizer_3flag(
        circuit,
        weight8_data,
        weight8_ancilla,
        weight8_flags[0],
        weight8_flags[1],
        weight8_flags[2],
        error_rate,
        measurement_error_rate,
        "X",
    )

    for i in range(7):
        ancilla = D5_ANCILLA_QUBITS[i]
        flag = D5_FLAG_QUBITS[i]
        z_qubits = D5_Z_STABILIZERS[i]
        measure_weight4_stabilizer_single_flag(
            circuit, z_qubits, ancilla, flag, error_rate, measurement_error_rate, "Z"
        )

    measure_weight8_stabilizer_3flag(
        circuit,
        weight8_data,
        weight8_ancilla,
        weight8_flags[0],
        weight8_flags[1],
        weight8_flags[2],
        error_rate,
        measurement_error_rate,
        "Z",
    )

    # Add detectors
    # Total: 7×2 + 1×4 = 18 for X, 18 for Z = 36 total
    first_round_offset = -36
    if initial_observable:
        first_round_offset -= 1

    for i in range(36):
        circuit.append(
            "DETECTOR",
            [stim.target_rec(-36 + i), stim.target_rec(first_round_offset - 36 + i)],
        )

    circuit.append("TICK")

    # Final round (no noise)
    for i in range(7):
        ancilla = D5_ANCILLA_QUBITS[i]
        flag = D5_FLAG_QUBITS[i]
        x_qubits = D5_X_STABILIZERS[i]
        measure_weight4_stabilizer_single_flag(
            circuit, x_qubits, ancilla, flag, 0.0, 0.0, "X"
        )

    measure_weight8_stabilizer_3flag(
        circuit,
        weight8_data,
        weight8_ancilla,
        weight8_flags[0],
        weight8_flags[1],
        weight8_flags[2],
        0.0,
        0.0,
        "X",
    )

    for i in range(7):
        ancilla = D5_ANCILLA_QUBITS[i]
        flag = D5_FLAG_QUBITS[i]
        z_qubits = D5_Z_STABILIZERS[i]
        measure_weight4_stabilizer_single_flag(
            circuit, z_qubits, ancilla, flag, 0.0, 0.0, "Z"
        )

    measure_weight8_stabilizer_3flag(
        circuit,
        weight8_data,
        weight8_ancilla,
        weight8_flags[0],
        weight8_flags[1],
        weight8_flags[2],
        0.0,
        0.0,
        "Z",
    )

    # Add detectors comparing rounds 2 and 3
    for i in range(36):
        circuit.append(
            "DETECTOR",
            [stim.target_rec(-36 + i), stim.target_rec(-72 + i)],
        )

    circuit.append("TICK")

    # Final logical observable
    z_targets = []
    for i, qubit in enumerate(D5_LOGICAL_Z_QUBITS):
        z_targets.append(stim.target_z(qubit))
        if i < len(D5_LOGICAL_Z_QUBITS) - 1:
            z_targets.append(stim.target_combiner())
    circuit.append("MPP", z_targets)
    circuit.append("OBSERVABLE_INCLUDE", [stim.target_rec(-1)], 1)

    return circuit


# ========================================================================================
# COMPREHENSIVE TESTING AND ANALYSIS FRAMEWORK
# ========================================================================================


def main() -> None:
    """
    Execute comprehensive testing of the distance-5 [[488]] quantum error correction code.

    This main function performs:
    1. Circuit generation with different flag protocols (2-flag vs 3-flag)
    2. Distance calculation and verification
    3. Error analysis and syndrome debugging
    4. Circuit diagram generation for visualization
    5. Comparative performance analysis

    Test Matrix:
    - 2 flag protocols (2-flag, 3-flag)
    - 2 measurement error settings (with/without)
    - 2 initial observable settings (with/without)
    = 8 total circuit configurations tested
    """
    print("Distance-5 [[488]] Quantum Error Correction Code Analysis")
    print("Multi-Flag Protocol Comparison (1-Flag, 2-Flag, 3-Flag)")
    print("-" * 60)

    # Generate circuit configurations
    print("Generating circuit configurations...")

    # 1-Flag Protocol Test Suite
    d5_1flag_circuits = {
        "D5 1-Flag (no meas err, no init obs)": create_d5_circuit_level_1flag(
            measurement_error=False, initial_observable=False
        ),
        "D5 1-Flag (no meas err, with init obs)": create_d5_circuit_level_1flag(
            measurement_error=False, initial_observable=True
        ),
        "D5 1-Flag (with meas err, no init obs)": create_d5_circuit_level_1flag(
            measurement_error=True, initial_observable=False
        ),
        "D5 1-Flag (with meas err, with init obs)": create_d5_circuit_level_1flag(
            measurement_error=True, initial_observable=True
        ),
    }

    # 2-Flag Protocol Test Suite
    d5_2flag_circuits = {
        "D5 2-Flag (no meas err, no init obs)": create_d5_circuit_level_2flag(
            measurement_error=False, initial_observable=False
        ),
        "D5 2-Flag (no meas err, with init obs)": create_d5_circuit_level_2flag(
            measurement_error=False, initial_observable=True
        ),
        "D5 2-Flag (with meas err, no init obs)": create_d5_circuit_level_2flag(
            measurement_error=True, initial_observable=False
        ),
        "D5 2-Flag (with meas err, with init obs)": create_d5_circuit_level_2flag(
            measurement_error=True, initial_observable=True
        ),
    }

    # 3-Flag Protocol Test Suite
    d5_3flag_circuits = {
        "D5 3-Flag (no meas err, no init obs)": create_d5_circuit_level_3flag(
            measurement_error=False, initial_observable=False
        ),
        "D5 3-Flag (no meas err, with init obs)": create_d5_circuit_level_3flag(
            measurement_error=False, initial_observable=True
        ),
        "D5 3-Flag (with meas err, no init obs)": create_d5_circuit_level_3flag(
            measurement_error=True, initial_observable=False
        ),
        "D5 3-Flag (with meas err, with init obs)": create_d5_circuit_level_3flag(
            measurement_error=True, initial_observable=True
        ),
    }

    # Combine all circuits
    all_circuits = {**d5_1flag_circuits, **d5_2flag_circuits, **d5_3flag_circuits}
    print(f"Generated {len(all_circuits)} circuit configurations")

    # Distance calculations
    print("\nDistance Analysis:")
    print("-" * 30)

    print("\n1-Flag Protocol:")
    flag1_distances = {}
    for name, circuit in d5_1flag_circuits.items():
        distance = compute_distance(circuit)
        flag1_distances[name] = distance
        print(f"  {name}: {distance}")

    print("\n2-Flag Protocol:")
    flag2_distances = {}
    for name, circuit in d5_2flag_circuits.items():
        distance = compute_distance(circuit)
        flag2_distances[name] = distance
        print(f"  {name}: {distance}")

    print("\n3-Flag Protocol:")
    flag3_distances = {}
    for name, circuit in d5_3flag_circuits.items():
        distance = compute_distance(circuit)
        flag3_distances[name] = distance
        print(f"  {name}: {distance}")

    # Error analysis
    print("\nError Analysis:")
    print("-" * 20)
    print_trivial_syndrome_logical_faults(all_circuits)

    # Generate circuit diagrams
    print("\nGenerating circuit diagrams...")
    import os

    # Use diagrams folder in root directory
    circuit_diagrams_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
        "diagrams",
    )
    os.makedirs(circuit_diagrams_dir, exist_ok=True)

    successful_diagrams = 0
    for name, circuit in all_circuits.items():
        try:
            filename = (
                name.lower()
                .replace(" ", "_")
                .replace("(", "")
                .replace(")", "")
                .replace(",", "")
                .replace("err", "error")
            )

            diagram = circuit.diagram("timeline-svg")
            filepath = os.path.join(
                circuit_diagrams_dir, f"{filename}_unified_cnot.svg"
            )
            with open(filepath, "w") as f:
                f.write(str(diagram))
            print(f"Generated: {filename}_unified_cnot.svg")
            successful_diagrams += 1
        except Exception as e:
            print(f"Failed to generate {name}: {e}")

    print(f"\nSummary:")
    print(f"Circuits tested: {len(all_circuits)}")
    print(f"Diagrams generated: {successful_diagrams}/{len(all_circuits)}")
    print(f"Diagrams saved to: {circuit_diagrams_dir}")


def measure_weight8_ken_configuration(
    circuit: stim.Circuit,
    data_qubits: List[int],
    ancilla: int,
    flag1: int,
    flag2: int,
    gate_error_rate: float,
    measurement_error_rate: float,
    stabilizer_type: str = "X",
) -> None:
    """
    Measure weight-8 stabilizer using Ken configuration from unordered search.

    Ken configuration:
    - Flag positions: (0, 1, 1, 2) meaning:
      - Flag1 appears at gap 0 (before CNOT 0) and gap 1 (before CNOT 1)
      - Flag2 appears at gap 1 (before CNOT 1) and gap 2 (before CNOT 2)
    - CNOT ordering: (0, 2, 4, 6, 1, 3, 5, 7) meaning:
      - Access data qubits in order: D0, D2, D4, D6, D1, D3, D5, D7
    """
    assert len(data_qubits) == 8, f"Expected 8 data qubits, got {len(data_qubits)}"

    # Ken configuration parameters
    KEN_FLAGS = (0, 1, 1, 2)  # Flag positions as gaps
    KEN_CNOT = (0, 2, 4, 6, 1, 3, 5, 7)  # CNOT ordering permutation

    # Reset qubits
    reset_with_noise(circuit, ancilla, gate_error_rate)
    reset_with_noise(circuit, flag1, gate_error_rate)
    reset_with_noise(circuit, flag2, gate_error_rate)

    if stabilizer_type == "X":
        # For X stabilizer, apply H to ancilla
        hadamard_with_noise(circuit, ancilla, gate_error_rate)

        # Build CNOT sequence with Ken configuration (X: data control, ancilla target)
        # Gap 0: Insert flags before CNOT 0
        if KEN_FLAGS[0] == 0:  # Flag1 at gap 0
            cnot_with_noise(circuit, flag1, ancilla, gate_error_rate)

        # CNOT 0 (from data qubit at position KEN_CNOT[0] to ancilla)
        cnot_with_noise(circuit, data_qubits[KEN_CNOT[0]], ancilla, gate_error_rate)

        # Gap 1: Insert flags before CNOT 1
        if KEN_FLAGS[1] == 1:  # Flag1 at gap 1
            cnot_with_noise(circuit, flag1, ancilla, gate_error_rate)
        if KEN_FLAGS[2] == 1:  # Flag2 at gap 1
            cnot_with_noise(circuit, flag2, ancilla, gate_error_rate)

        # CNOT 1
        cnot_with_noise(circuit, data_qubits[KEN_CNOT[1]], ancilla, gate_error_rate)

        # Gap 2: Insert flags before CNOT 2
        if KEN_FLAGS[3] == 2:  # Flag2 at gap 2
            cnot_with_noise(circuit, flag2, ancilla, gate_error_rate)

        # CNOT 2-7
        for i in range(2, 8):
            cnot_with_noise(circuit, data_qubits[KEN_CNOT[i]], ancilla, gate_error_rate)

        # Final H on ancilla
        hadamard_with_noise(circuit, ancilla, gate_error_rate)

    else:  # Z stabilizer
        # For Z stabilizer, apply H to flags
        hadamard_with_noise(circuit, flag1, gate_error_rate)
        hadamard_with_noise(circuit, flag2, gate_error_rate)

        # Build CNOT sequence with Ken configuration (data/flags control to ancilla)
        # Gap 0: Insert flags before CNOT 0
        if KEN_FLAGS[0] == 0:  # Flag1 at gap 0
            cnot_with_noise(circuit, flag1, ancilla, gate_error_rate)

        # CNOT 0 (from data qubit at position KEN_CNOT[0])
        cnot_with_noise(circuit, data_qubits[KEN_CNOT[0]], ancilla, gate_error_rate)

        # Gap 1: Insert flags before CNOT 1
        if KEN_FLAGS[1] == 1:  # Flag1 at gap 1
            cnot_with_noise(circuit, flag1, ancilla, gate_error_rate)
        if KEN_FLAGS[2] == 1:  # Flag2 at gap 1
            cnot_with_noise(circuit, flag2, ancilla, gate_error_rate)

        # CNOT 1
        cnot_with_noise(circuit, data_qubits[KEN_CNOT[1]], ancilla, gate_error_rate)

        # Gap 2: Insert flags before CNOT 2
        if KEN_FLAGS[3] == 2:  # Flag2 at gap 2
            cnot_with_noise(circuit, flag2, ancilla, gate_error_rate)

        # CNOT 2-7
        for i in range(2, 8):
            cnot_with_noise(circuit, data_qubits[KEN_CNOT[i]], ancilla, gate_error_rate)

        # Final H on flags
        hadamard_with_noise(circuit, flag1, gate_error_rate)
        hadamard_with_noise(circuit, flag2, gate_error_rate)

    # Measurements: always ancilla first, then flags
    measure_with_noise(circuit, ancilla, measurement_error_rate)
    measure_with_noise(circuit, flag1, measurement_error_rate)
    measure_with_noise(circuit, flag2, measurement_error_rate)


def create_d5_circuit_ken_configuration(
    error_rate: float = 0.001,
    measurement_error: bool = True,
    initial_observable: bool = False,
) -> stim.Circuit:
    """
    Create a D5 circuit using the Ken configuration for the weight-8 stabilizer.
    This tests a specific flag placement and CNOT ordering from the unordered search.
    """
    circuit = stim.Circuit()
    measurement_error_rate = error_rate if measurement_error else 0.0

    # Initialize data qubits in |0⟩ state
    for qubit in D5_DATA_QUBITS:
        reset_with_noise(circuit, qubit, 0.0)
    circuit.append("TICK")

    # First round of stabilizer measurements (no noise)
    # Weight-4 stabilizers with single flag (unchanged)
    for i in range(7):
        ancilla = D5_ANCILLA_QUBITS[i]
        flag = D5_FLAG_QUBITS[i]
        x_qubits = D5_X_STABILIZERS[i]
        measure_weight4_stabilizer_single_flag(
            circuit, x_qubits, ancilla, flag, 0.0, 0.0, "X"
        )

    # Weight-8 stabilizer with Ken configuration
    weight8_ancilla = D5_ANCILLA_QUBITS[7]
    weight8_flags = D5_FLAG_QUBITS[7:9]
    weight8_data = D5_X_STABILIZERS[7]
    measure_weight8_ken_configuration(
        circuit,
        weight8_data,
        weight8_ancilla,
        weight8_flags[0],
        weight8_flags[1],
        0.0,
        0.0,
        "X",
    )

    # Z stabilizers
    for i in range(7):
        ancilla = D5_ANCILLA_QUBITS[i]
        flag = D5_FLAG_QUBITS[i]
        z_qubits = D5_Z_STABILIZERS[i]
        measure_weight4_stabilizer_single_flag(
            circuit, z_qubits, ancilla, flag, 0.0, 0.0, "Z"
        )

    measure_weight8_ken_configuration(
        circuit,
        weight8_data,
        weight8_ancilla,
        weight8_flags[0],
        weight8_flags[1],
        0.0,
        0.0,
        "Z",
    )
    circuit.append("TICK")

    # Optional initial logical observable
    if initial_observable:
        z_targets = []
        for i, qubit in enumerate(D5_LOGICAL_Z_QUBITS):
            z_targets.append(stim.target_z(qubit))
            if i < len(D5_LOGICAL_Z_QUBITS) - 1:
                z_targets.append(stim.target_combiner())
        circuit.append("MPP", z_targets)
        circuit.append("OBSERVABLE_INCLUDE", [stim.target_rec(-1)], 1)
        circuit.append("TICK")

    # Apply noise to data qubits
    for qubit in D5_DATA_QUBITS:
        if error_rate > 0:
            circuit.append("DEPOLARIZE1", [qubit], error_rate)
    circuit.append("TICK")

    # Second round with noise
    for i in range(7):
        ancilla = D5_ANCILLA_QUBITS[i]
        flag = D5_FLAG_QUBITS[i]
        x_qubits = D5_X_STABILIZERS[i]
        measure_weight4_stabilizer_single_flag(
            circuit, x_qubits, ancilla, flag, error_rate, measurement_error_rate, "X"
        )

    measure_weight8_ken_configuration(
        circuit,
        weight8_data,
        weight8_ancilla,
        weight8_flags[0],
        weight8_flags[1],
        error_rate,
        measurement_error_rate,
        "X",
    )

    for i in range(7):
        ancilla = D5_ANCILLA_QUBITS[i]
        flag = D5_FLAG_QUBITS[i]
        z_qubits = D5_Z_STABILIZERS[i]
        measure_weight4_stabilizer_single_flag(
            circuit, z_qubits, ancilla, flag, error_rate, measurement_error_rate, "Z"
        )

    measure_weight8_ken_configuration(
        circuit,
        weight8_data,
        weight8_ancilla,
        weight8_flags[0],
        weight8_flags[1],
        error_rate,
        measurement_error_rate,
        "Z",
    )

    # Add detectors (same as 2-flag: 34 measurements per round)
    first_round_offset = -34
    if initial_observable:
        first_round_offset -= 1

    for i in range(34):
        circuit.append(
            "DETECTOR",
            [stim.target_rec(-34 + i), stim.target_rec(first_round_offset - 34 + i)],
        )

    circuit.append("TICK")

    # Final round (no noise)
    for i in range(7):
        ancilla = D5_ANCILLA_QUBITS[i]
        flag = D5_FLAG_QUBITS[i]
        x_qubits = D5_X_STABILIZERS[i]
        measure_weight4_stabilizer_single_flag(
            circuit, x_qubits, ancilla, flag, 0.0, 0.0, "X"
        )

    measure_weight8_ken_configuration(
        circuit,
        weight8_data,
        weight8_ancilla,
        weight8_flags[0],
        weight8_flags[1],
        0.0,
        0.0,
        "X",
    )

    for i in range(7):
        ancilla = D5_ANCILLA_QUBITS[i]
        flag = D5_FLAG_QUBITS[i]
        z_qubits = D5_Z_STABILIZERS[i]
        measure_weight4_stabilizer_single_flag(
            circuit, z_qubits, ancilla, flag, 0.0, 0.0, "Z"
        )

    measure_weight8_ken_configuration(
        circuit,
        weight8_data,
        weight8_ancilla,
        weight8_flags[0],
        weight8_flags[1],
        0.0,
        0.0,
        "Z",
    )

    # Add detectors comparing rounds 2 and 3
    for i in range(34):
        circuit.append(
            "DETECTOR",
            [stim.target_rec(-34 + i), stim.target_rec(-68 + i)],
        )

    circuit.append("TICK")

    # Final logical observable
    z_targets = []
    for i, qubit in enumerate(D5_LOGICAL_Z_QUBITS):
        z_targets.append(stim.target_z(qubit))
        if i < len(D5_LOGICAL_Z_QUBITS) - 1:
            z_targets.append(stim.target_combiner())
    circuit.append("MPP", z_targets)
    circuit.append("OBSERVABLE_INCLUDE", [stim.target_rec(-1)], 1)

    return circuit


def test_ken_configuration():
    """
    Test the Ken configuration from the unordered search file.
    This uses flag positions (0, 1, 1, 2) and CNOT ordering (0, 2, 4, 6, 1, 3, 5, 7).
    """
    print("Testing Ken Configuration")
    print("=" * 60)
    print("Flag positions: (0, 1, 1, 2)")
    print("  - Flag1 at gaps: 0, 1")
    print("  - Flag2 at gaps: 1, 2")
    print("CNOT ordering: (0, 2, 4, 6, 1, 3, 5, 7)")
    print("  - Access order: D0, D2, D4, D6, D1, D3, D5, D7")
    print("-" * 60)

    # Test with different error settings
    test_cases = [
        ("No measurement error, no initial observable", False, False),
        ("No measurement error, with initial observable", False, True),
        ("With measurement error, no initial observable", True, False),
        ("With measurement error, with initial observable", True, True),
    ]

    for description, meas_err, init_obs in test_cases:
        print(f"\nTest: {description}")
        circuit = create_d5_circuit_ken_configuration(
            error_rate=0.001, measurement_error=meas_err, initial_observable=init_obs
        )
        distance = compute_distance(circuit)
        print(f"  Distance: {distance}")

    print("\n" + "=" * 60)
    print("Ken configuration test complete")


if __name__ == "__main__":
    import os
    
    # Create diagrams directory in root
    root_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    # diagrams_dir = os.path.join(root_dir, "diagrams")
    # os.makedirs(diagrams_dir, exist_ok=True)
    
    skipx = True  # Set to True to skip X stabilizers and test only Z stabilizers
    
    # Create circuit for Z error experiment (X type experiment)
    c = create_d5_circuit_level_2flag(
        error_rate=0.001,
        measurement_error=True,
        initial_observable=False,
        experiment_type_logical_z=False,
        skip_x_stabilizers=skipx
    )

    # Save circuit diagram
    filename_suffix = "no_skipx" if not skipx else "skipx"
    # diagram_path = os.path.join(diagrams_dir, f"d5_2flag_circuit_z_error_{filename_suffix}.svg")
    # with open(diagram_path, "w") as f:
    #     f.write(str(c.diagram("timeline-svg")))
    # print(f"Saved diagram: {diagram_path}")
    
    print(f"Z Distance (X type experiment): {compute_distance(c)}")  # Expected output: 5
    
    # Create circuit for X error experiment (Z type experiment)
    c = create_d5_circuit_level_2flag(
        error_rate=0.001,
        measurement_error=True,
        initial_observable=False,
        experiment_type_logical_z=True,
        skip_x_stabilizers=skipx
    )
    
    print(f"X Distance (Z type experiment): {compute_distance(c)}")  # Expected output: 5

    # Create circuit for full construction
    c = create_d5_circuit_level_2flag(
        error_rate=0.001,
        measurement_error=True,
        initial_observable=False,
        construct_full=True
    )

    print(f"Distance for Full Construction: {compute_distance(c)}")

    # # Save circuit diagram for full construction
    # diagram_path = os.path.join(diagrams_dir, f"d5_2flag_circuit_full.svg")
    # with open(diagram_path, "w") as f:
    #     f.write(str(c.diagram("timeline-svg")))
    # print(f"Saved diagram: {diagram_path}")

    # Test Ken configuration
    print("\n" + "=" * 80)
    # test_ken_configuration()

    c = create_d5_circuit_level_3flag(
        error_rate=0.001,
        measurement_error=True,
        initial_observable=False,
    )

    print(f"Distance for 3-Flag Construction: {compute_distance(c)}")

    # # Save circuit diagram for 3-Flag Construction
    # diagram_path = os.path.join(diagrams_dir, "d5_3flag_circuit_construction.svg")
    # with open(diagram_path, "w") as f:
    #     f.write(str(c.diagram("timeline-svg")))
    # print(f"Saved diagram: {diagram_path}")