import stim
from typing import List, Dict, Tuple
import itertools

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
# DISTANCE 7 CODE WITH 2-FLAG IMPLEMENTATION
# ========================================================================================

# Qubit assignments for distance 7 code
D7_DATA_QUBITS = list(range(31))           # Data qubits: 0-30 (31 total)
D7_ANCILLA_QUBITS = list(range(31, 46))    # Ancilla qubits: 31-45 (15 stabilizers)
D7_FLAG_QUBITS = list(range(46, 76))       # Flag qubits: 46-75 (30 flags total)

# Stabilizer groups from stabilizer.txt - Distance 7
# [[0, 1, 3, 2], [0, 2, 5, 4], [2, 3, 6, 10, 15, 14, 9, 5], [4, 5, 9, 8], [8, 9, 14, 20, 27, 26, 19, 13], 
#  [6, 7, 11, 10], [10, 11, 16, 22, 29, 28, 21, 15], [7, 17, 16, 11], [14, 15, 21, 20], [13, 19, 18, 12], 
#  [12, 18, 25, 24], [16, 17, 23, 22], [18, 19, 26, 25], [20, 21, 28, 27], [22, 23, 30, 29]]

D7_STABILIZERS = [
    [0, 1, 2, 3],           # Stabilizer 1 (weight 4)
    [0, 2, 4, 5],           # Stabilizer 2 (weight 4)
    [2, 3, 5, 6, 9, 10, 14, 15],  # Stabilizer 3 (weight 8)
    [4, 5, 8, 9],           # Stabilizer 4 (weight 4)
    [8, 9, 13, 14, 19, 20, 26, 27],  # Stabilizer 5 (weight 8)
    [6, 7, 10, 11],         # Stabilizer 6 (weight 4)
    [10, 11, 15, 16, 21, 22, 28, 29],  # Stabilizer 7 (weight 8)
    [7, 11, 16, 17],        # Stabilizer 8 (weight 4)
    [14, 15, 20, 21],       # Stabilizer 9 (weight 4)
    [12, 13, 18, 19],       # Stabilizer 10 (weight 4)
    [12, 18, 24, 25],       # Stabilizer 11 (weight 4)
    [16, 17, 22, 23],       # Stabilizer 12 (weight 4)
    [18, 19, 25, 26],       # Stabilizer 13 (weight 4)
    [20, 21, 27, 28],       # Stabilizer 14 (weight 4)
    [22, 23, 29, 30],       # Stabilizer 15 (weight 4)
]

D7_X_STABILIZERS = D7_STABILIZERS
D7_Z_STABILIZERS = D7_STABILIZERS

# Logical operators for distance 7 code (weight 7)
D7_LOGICAL_X_QUBITS = [0, 3, 5, 9, 15, 21, 27]
D7_LOGICAL_Z_QUBITS = [0, 3, 5, 9, 15, 21, 27]

# ========================================================================================
# FAULT-TOLERANT STABILIZER MEASUREMENT PROTOCOLS
# ========================================================================================

def measure_weight4_stabilizer_single_flag_d7(
    circuit: stim.Circuit,
    data_qubits: List[int],
    ancilla: int,
    flag: int,
    gate_error_rate: float,
    measurement_error_rate: float,
    stabilizer_type: str = "X",
) -> None:
    """
    Measure a weight-4 stabilizer using the single-flag fault-tolerant protocol for D7.

    The single-flag protocol can detect single-qubit errors that occur during
    stabilizer measurement, preventing them from propagating into logical errors.
    The flag qubit detects when an error has occurred during measurement.

    Protocol Structure:
    1. Reset ancilla and flag qubits to |0⟩
    2. Apply basis rotation (H gate) if measuring X-type stabilizer
    3. Entangle data qubits with ancilla using CNOT chain with flag insertions
    4. Measure ancilla (syndrome) and flag (error detection)

    CNOT Pattern for weight-4:
    For X: A → D0, A → F, A → D1, A → D2, A → F, A → D3
    For Z: D0 → A, F → A, D1 → A, D2 → A, F → A, D3 → A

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

        # X stabilizer flag protocol: ancilla controls CNOTs to data/flag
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

        # Z stabilizer flag protocol: data/flag control CNOTs to ancilla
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


def measure_weight8_stabilizer_2flag_d7(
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
    Measure a weight-8 stabilizer using the 2-flag fault-tolerant protocol for D7.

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
    For X: A → D0, A → F1, A → D1, A → D2, A → F2, A → D3,
           A → D4, A → D5, A → F1, A → D6, A → F2, A → D7
    For Z: D0 → A, F1 → A, D1 → A, D2 → A, F2 → A, D3 → A,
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

        # X stabilizer pattern: ancilla controls CNOTs to data/flags
        cnot_with_noise(circuit, ancilla, data_qubits[0], gate_error_rate)
        cnot_with_noise(circuit, ancilla, flag1, gate_error_rate)  # After D0
        cnot_with_noise(circuit, ancilla, data_qubits[1], gate_error_rate)
        cnot_with_noise(circuit, ancilla, data_qubits[2], gate_error_rate)
        cnot_with_noise(circuit, ancilla, flag2, gate_error_rate)  # After D2
        cnot_with_noise(circuit, ancilla, data_qubits[3], gate_error_rate)
        cnot_with_noise(circuit, ancilla, data_qubits[4], gate_error_rate)
        cnot_with_noise(circuit, ancilla, data_qubits[5], gate_error_rate)
        cnot_with_noise(circuit, ancilla, flag1, gate_error_rate)  # After D5
        cnot_with_noise(circuit, ancilla, data_qubits[6], gate_error_rate)
        cnot_with_noise(circuit, ancilla, flag2, gate_error_rate)  # After D6
        cnot_with_noise(circuit, ancilla, data_qubits[7], gate_error_rate)

        # Final H on ancilla
        hadamard_with_noise(circuit, ancilla, gate_error_rate)
    else:  # Z stabilizer
        # For Z stabilizer, apply H to flags
        hadamard_with_noise(circuit, flag1, gate_error_rate)
        hadamard_with_noise(circuit, flag2, gate_error_rate)

        # Z stabilizer pattern: data/flags control CNOTs to ancilla
        cnot_with_noise(circuit, data_qubits[0], ancilla, gate_error_rate)
        cnot_with_noise(circuit, flag1, ancilla, gate_error_rate)  # After D0
        cnot_with_noise(circuit, data_qubits[1], ancilla, gate_error_rate)
        cnot_with_noise(circuit, data_qubits[2], ancilla, gate_error_rate)
        cnot_with_noise(circuit, flag2, ancilla, gate_error_rate)  # After D2
        cnot_with_noise(circuit, data_qubits[3], ancilla, gate_error_rate)
        cnot_with_noise(circuit, data_qubits[4], ancilla, gate_error_rate)
        cnot_with_noise(circuit, data_qubits[5], ancilla, gate_error_rate)
        cnot_with_noise(circuit, flag1, ancilla, gate_error_rate)  # After D5
        cnot_with_noise(circuit, data_qubits[6], ancilla, gate_error_rate)
        cnot_with_noise(circuit, flag2, ancilla, gate_error_rate)  # After D6
        cnot_with_noise(circuit, data_qubits[7], ancilla, gate_error_rate)

        # Final H on flags
        hadamard_with_noise(circuit, flag1, gate_error_rate)
        hadamard_with_noise(circuit, flag2, gate_error_rate)

    # Measurements: always ancilla first, then flags
    measure_with_noise(circuit, ancilla, measurement_error_rate)
    measure_with_noise(circuit, flag1, measurement_error_rate)
    measure_with_noise(circuit, flag2, measurement_error_rate)


def measure_weight8_stabilizer_flexible_d7(
    circuit: stim.Circuit,
    data_qubits: List[int],
    ancilla: int,
    flag1: int,
    flag2: int,
    gate_error_rate: float,
    measurement_error_rate: float,
    stabilizer_type: str = "X",
    flag_positions: List[int] = [0, 5, 2, 6],  # [flag1_after_D0, flag1_after_D5, flag2_after_D2, flag2_after_D6]
) -> None:
    """
    Measure weight-8 stabilizer with flexible flag placement for D7.

    This function allows configurable flag positions for exploring different
    fault-tolerant measurement strategies. The flag positions specify after
    which data qubit index each flag CNOT is inserted.

    CNOT Pattern (configurable):
    For X: A → D[i], A → F (at configured positions)
    For Z: D[i] → A, F → A (at configured positions)

    Args:
        circuit: Quantum circuit to append operations to
        data_qubits: List of 8 data qubits participating in this stabilizer
        ancilla: Ancilla qubit for syndrome measurement
        flag1: First flag qubit for error detection
        flag2: Second flag qubit for error detection
        gate_error_rate: Probability of gate errors during CNOTs
        measurement_error_rate: Probability of measurement readout errors
        stabilizer_type: 'X' for X-type stabilizer, 'Z' for Z-type stabilizer
        flag_positions: [pos1, pos2, pos3, pos4] where flag1 appears after pos1,pos2
                       and flag2 after pos3,pos4

    Returns:
        None (modifies circuit in-place)

    Measurements Generated:
        - ancilla measurement (syndrome bit)
        - flag1 measurement (error detection bit)
        - flag2 measurement (error detection bit)
    """
    # Reset qubits
    reset_with_noise(circuit, ancilla, gate_error_rate)
    reset_with_noise(circuit, flag1, gate_error_rate)
    reset_with_noise(circuit, flag2, gate_error_rate)

    # Setup for X or Z stabilizer
    if stabilizer_type == "X":
        hadamard_with_noise(circuit, ancilla, gate_error_rate)
    else:  # Z stabilizer
        hadamard_with_noise(circuit, flag1, gate_error_rate)
        hadamard_with_noise(circuit, flag2, gate_error_rate)

    # Apply CNOTs with flags at specified positions
    flag1_positions = set(flag_positions[:2])
    flag2_positions = set(flag_positions[2:])

    for i in range(8):
        # Data qubit CNOT - direction depends on stabilizer type
        if stabilizer_type == "X":
            cnot_with_noise(circuit, ancilla, data_qubits[i], gate_error_rate)
        else:
            cnot_with_noise(circuit, data_qubits[i], ancilla, gate_error_rate)

        # Check if we need to insert flags after this data qubit
        if i in flag1_positions:
            if stabilizer_type == "X":
                cnot_with_noise(circuit, ancilla, flag1, gate_error_rate)
            else:
                cnot_with_noise(circuit, flag1, ancilla, gate_error_rate)
        if i in flag2_positions:
            if stabilizer_type == "X":
                cnot_with_noise(circuit, ancilla, flag2, gate_error_rate)
            else:
                cnot_with_noise(circuit, flag2, ancilla, gate_error_rate)

    # Finish X or Z stabilizer
    if stabilizer_type == "X":
        hadamard_with_noise(circuit, ancilla, gate_error_rate)
    else:  # Z stabilizer
        hadamard_with_noise(circuit, flag1, gate_error_rate)
        hadamard_with_noise(circuit, flag2, gate_error_rate)

    # Measure all qubits
    measure_with_noise(circuit, ancilla, measurement_error_rate)
    measure_with_noise(circuit, flag1, measurement_error_rate)
    measure_with_noise(circuit, flag2, measurement_error_rate)


# ========================================================================================
# COMPLETE QUANTUM ERROR CORRECTION CIRCUIT CONSTRUCTORS
# ========================================================================================

def create_d7_circuit_level_2flag(
    error_rate: float = 0.001, 
    measurement_error: bool = True, 
    initial_observable: bool = False
) -> stim.Circuit:
    """
    Construct a complete distance-7 quantum error correction circuit using 2-flag protocol.
    
    Circuit Architecture:
    - 11 weight-4 stabilizers measured with single-flag protocol
    - 4 weight-8 stabilizers measured with 2-flag protocol
    - Both X and Z type measurements
    - Comprehensive detector network for syndrome comparison
    
    Args:
        error_rate: Physical error rate for gates and measurements (default: 0.1%)
        measurement_error: Whether to include measurement errors (default: True)
        initial_observable: Whether to measure logical observable initially (default: False)
    
    Returns:
        stim.Circuit: Complete QEC circuit ready for distance calculation
    """
    circuit = stim.Circuit()
    measurement_error_rate = error_rate if measurement_error else 0.0
    
    # Initialize data qubits in |0⟩ state
    for qubit in D7_DATA_QUBITS:
        reset_with_noise(circuit, qubit, 0.0)
    circuit.append("TICK")
    
    # First round of stabilizer measurements (no noise)
    # Identify weight-4 and weight-8 stabilizers
    weight4_indices = [i for i, stab in enumerate(D7_STABILIZERS) if len(stab) == 4]
    weight8_indices = [i for i, stab in enumerate(D7_STABILIZERS) if len(stab) == 8]
    
    # X stabilizers
    for i in weight4_indices:
        ancilla = D7_ANCILLA_QUBITS[i]
        flag = D7_FLAG_QUBITS[i]
        x_qubits = D7_X_STABILIZERS[i]
        measure_weight4_stabilizer_single_flag_d7(circuit, x_qubits, ancilla, flag, 0.0, 0.0, "X")

    for i in weight8_indices:
        ancilla = D7_ANCILLA_QUBITS[i]
        flag1 = D7_FLAG_QUBITS[i * 2]
        flag2 = D7_FLAG_QUBITS[i * 2 + 1]
        x_qubits = D7_X_STABILIZERS[i]
        measure_weight8_stabilizer_2flag_d7(circuit, x_qubits, ancilla, flag1, flag2, 0.0, 0.0, "X")

    # Z stabilizers
    for i in weight4_indices:
        ancilla = D7_ANCILLA_QUBITS[i]
        flag = D7_FLAG_QUBITS[i]
        z_qubits = D7_Z_STABILIZERS[i]
        measure_weight4_stabilizer_single_flag_d7(circuit, z_qubits, ancilla, flag, 0.0, 0.0, "Z")

    for i in weight8_indices:
        ancilla = D7_ANCILLA_QUBITS[i]
        flag1 = D7_FLAG_QUBITS[i * 2]
        flag2 = D7_FLAG_QUBITS[i * 2 + 1]
        z_qubits = D7_Z_STABILIZERS[i]
        measure_weight8_stabilizer_2flag_d7(circuit, z_qubits, ancilla, flag1, flag2, 0.0, 0.0, "Z")
    
    circuit.append("TICK")

    # Optional initial logical observable
    if initial_observable:
        z_targets = []
        for i, qubit in enumerate(D7_LOGICAL_Z_QUBITS):
            z_targets.append(stim.target_z(qubit))
            if i < len(D7_LOGICAL_Z_QUBITS) - 1:
                z_targets.append(stim.target_combiner())
        circuit.append("MPP", z_targets)
        circuit.append("OBSERVABLE_INCLUDE", [stim.target_rec(-1)], 1)
        circuit.append("TICK")

    # Apply noise to data qubits
    for qubit in D7_DATA_QUBITS:
        if error_rate > 0:
            circuit.append("DEPOLARIZE1", [qubit], error_rate)
    circuit.append("TICK")
    
    # Second round with noise
    for i in weight4_indices:
        ancilla = D7_ANCILLA_QUBITS[i]
        flag = D7_FLAG_QUBITS[i]
        x_qubits = D7_X_STABILIZERS[i]
        measure_weight4_stabilizer_single_flag_d7(
            circuit, x_qubits, ancilla, flag, error_rate, measurement_error_rate, "X"
        )

    for i in weight8_indices:
        ancilla = D7_ANCILLA_QUBITS[i]
        flag1 = D7_FLAG_QUBITS[i * 2]
        flag2 = D7_FLAG_QUBITS[i * 2 + 1]
        x_qubits = D7_X_STABILIZERS[i]
        measure_weight8_stabilizer_2flag_d7(
            circuit, x_qubits, ancilla, flag1, flag2, error_rate, measurement_error_rate, "X"
        )

    for i in weight4_indices:
        ancilla = D7_ANCILLA_QUBITS[i]
        flag = D7_FLAG_QUBITS[i]
        z_qubits = D7_Z_STABILIZERS[i]
        measure_weight4_stabilizer_single_flag_d7(
            circuit, z_qubits, ancilla, flag, error_rate, measurement_error_rate, "Z"
        )

    for i in weight8_indices:
        ancilla = D7_ANCILLA_QUBITS[i]
        flag1 = D7_FLAG_QUBITS[i * 2]
        flag2 = D7_FLAG_QUBITS[i * 2 + 1]
        z_qubits = D7_Z_STABILIZERS[i]
        measure_weight8_stabilizer_2flag_d7(
            circuit, z_qubits, ancilla, flag1, flag2, error_rate, measurement_error_rate, "Z"
        )
    
    # Add detectors
    # Total measurements per round: 11×2 + 4×3 = 34 for X, 34 for Z = 68 total
    measurements_per_round = len(weight4_indices) * 2 + len(weight8_indices) * 3
    total_measurements = measurements_per_round * 2  # X + Z
    
    first_round_offset = -total_measurements
    if initial_observable:
        first_round_offset -= 1
    
    for i in range(total_measurements):
        circuit.append(
            "DETECTOR",
            [stim.target_rec(-total_measurements + i), stim.target_rec(first_round_offset - total_measurements + i)],
        )
    
    circuit.append("TICK")
    
    # Final round (no noise)
    for i in weight4_indices:
        ancilla = D7_ANCILLA_QUBITS[i]
        flag = D7_FLAG_QUBITS[i]
        x_qubits = D7_X_STABILIZERS[i]
        measure_weight4_stabilizer_single_flag_d7(circuit, x_qubits, ancilla, flag, 0.0, 0.0, "X")

    for i in weight8_indices:
        ancilla = D7_ANCILLA_QUBITS[i]
        flag1 = D7_FLAG_QUBITS[i * 2]
        flag2 = D7_FLAG_QUBITS[i * 2 + 1]
        x_qubits = D7_X_STABILIZERS[i]
        measure_weight8_stabilizer_2flag_d7(circuit, x_qubits, ancilla, flag1, flag2, 0.0, 0.0, "X")

    for i in weight4_indices:
        ancilla = D7_ANCILLA_QUBITS[i]
        flag = D7_FLAG_QUBITS[i]
        z_qubits = D7_Z_STABILIZERS[i]
        measure_weight4_stabilizer_single_flag_d7(circuit, z_qubits, ancilla, flag, 0.0, 0.0, "Z")

    for i in weight8_indices:
        ancilla = D7_ANCILLA_QUBITS[i]
        flag1 = D7_FLAG_QUBITS[i * 2]
        flag2 = D7_FLAG_QUBITS[i * 2 + 1]
        z_qubits = D7_Z_STABILIZERS[i]
        measure_weight8_stabilizer_2flag_d7(circuit, z_qubits, ancilla, flag1, flag2, 0.0, 0.0, "Z")
    
    # Add detectors comparing rounds 2 and 3
    for i in range(total_measurements):
        circuit.append(
            "DETECTOR",
            [stim.target_rec(-total_measurements + i), stim.target_rec(-2 * total_measurements + i)],
        )
    
    circuit.append("TICK")
    
    # Final logical observable
    z_targets = []
    for i, qubit in enumerate(D7_LOGICAL_Z_QUBITS):
        z_targets.append(stim.target_z(qubit))
        if i < len(D7_LOGICAL_Z_QUBITS) - 1:
            z_targets.append(stim.target_combiner())
    circuit.append("MPP", z_targets)
    circuit.append("OBSERVABLE_INCLUDE", [stim.target_rec(-1)], 1)
    
    return circuit


# ========================================================================================
# FLAG PERMUTATION TESTING FRAMEWORK
# ========================================================================================

def create_circuit_with_flag_positions_d7(
    flag_positions: List[int], error_rate: float = 0.001
) -> stim.Circuit:
    """Create a D7 circuit with custom flag positions for weight-8 stabilizers."""

    # Store original function
    original_func = globals().get("measure_weight8_stabilizer_2flag_d7")

    def custom_measure(
        circuit, data_qubits, ancilla, flag1, flag2, gate_error_rate, measurement_error_rate, stabilizer_type
    ):
        return measure_weight8_stabilizer_flexible_d7(
            circuit,
            data_qubits,
            ancilla,
            flag1,
            flag2,
            gate_error_rate,
            measurement_error_rate,
            stabilizer_type,
            flag_positions=flag_positions,
        )

    # Temporarily replace the function
    globals()["measure_weight8_stabilizer_2flag_d7"] = custom_measure

    try:
        circuit = create_d7_circuit_level_2flag(error_rate, measurement_error=True, initial_observable=False)
    finally:
        # Restore original function
        globals()["measure_weight8_stabilizer_2flag_d7"] = original_func

    return circuit


def test_all_flag_positions_d7() -> Dict[Tuple[int, ...], int]:
    """Test all possible flag position combinations for D7 and find the best ones."""
    results = {}
    
    print("Testing D7 flag position combinations for weight-8 stabilizers...")
    
    # Generate all ways to choose 4 positions from 8
    total_combinations = 0
    for positions in itertools.combinations(range(8), 4):
        # Try all ways to split these 4 positions between flag1 (2) and flag2 (2)
        for flag1_pair in itertools.combinations(positions, 2):
            flag2_pair = [p for p in positions if p not in flag1_pair]
            flag_positions = list(flag1_pair) + flag2_pair
            total_combinations += 1
            
            try:
                # Create and test circuit
                circuit = create_circuit_with_flag_positions_d7(flag_positions)
                distance = compute_distance(circuit)
                results[tuple(flag_positions)] = distance
                
                if total_combinations % 50 == 0:
                    print(f"Tested {total_combinations} combinations...")
                
                # Save specific interesting configurations
                if flag_positions == [1, 5, 3, 7] or distance >= 7:
                    import os
                    os.makedirs("../../circuit_diagrams/circuits_base", exist_ok=True)
                    diagram = circuit.diagram("timeline-svg")
                    filename = f"../../circuit_diagrams/circuits_base/d7_2flag_permutation_{flag_positions}.svg"
                    with open(filename, "w") as f:
                        f.write(str(diagram))
                    print(f"Positions {flag_positions}: distance = {distance} (diagram saved)")
                
            except Exception as e:
                print(f"Failed for positions {flag_positions}: {e}")
    
    # Find best results
    successful_results = {k: v for k, v in results.items() if v > 0}
    if successful_results:
        best_distance = max(successful_results.values())
        best_configs = [pos for pos, dist in successful_results.items() if dist == best_distance]
        
        print(f"\n=== D7 RESULTS ===")
        print(f"Total combinations tested: {len(results)}")
        print(f"Successful combinations: {len(successful_results)}")
        print(f"Best distance: {best_distance}")
        print(f"Best configurations ({len(best_configs)} found):")
        for config in best_configs[:10]:  # Show top 10
            print(f"  Flag1 after D{config[0]},D{config[1]} | Flag2 after D{config[2]},D{config[3]}")
    
    return results


def test_parameter_combinations_d7():
    """Test D7 circuits with different parameter combinations."""
    print("Testing D7 parameter combinations...")
    
    results = {}
    
    # Test different combinations of parameters
    test_configs = [
        {"measurement_error": False, "initial_observable": False},
        {"measurement_error": False, "initial_observable": True},
        {"measurement_error": True, "initial_observable": False},
        {"measurement_error": True, "initial_observable": True},
    ]
    
    for i, config in enumerate(test_configs):
        config_name = f"D7_meas_{config['measurement_error']}_obs_{config['initial_observable']}"
        print(f"Testing {config_name}...")
        
        try:
            circuit = create_d7_circuit_level_2flag(
                error_rate=0.001,
                measurement_error=config["measurement_error"],
                initial_observable=config["initial_observable"]
            )
            
            distance = compute_distance(circuit)
            results[config_name] = distance
            
            print(f"  Distance: {distance}")
            
            # Generate diagram for successful circuits
            if distance > 0:
                import os
                os.makedirs("../../circuit_diagrams/circuits_base", exist_ok=True)
                diagram = circuit.diagram("timeline-svg")
                filename = f"../../circuit_diagrams/circuits_base/{config_name.lower()}.svg"
                with open(filename, "w") as f:
                    f.write(str(diagram))
                print(f"  Diagram saved: {filename}")
            
        except Exception as e:
            print(f"  Failed: {e}")
            results[config_name] = -1
    
    return results


# ========================================================================================
# MAIN EXECUTION
# ========================================================================================

if __name__ == "__main__":
    print("DISTANCE 7 [[7,1,7]] CODE: 2-FLAG PROTOCOL TESTING")
    print("=" * 60)
    
    # Test basic circuit creation
    print("\n1. Basic Circuit Creation Test")
    print("-" * 30)
    try:
        circuit = create_d7_circuit_level_2flag()
        distance = compute_distance(circuit)
        print(f"D7 2-flag circuit created successfully")
        print(f"Circuit has {circuit.num_qubits} qubits, {circuit.num_measurements} measurements")
        print(f"Computed distance: {distance}")
    except Exception as e:
        print(f"Failed to create basic D7 circuit: {e}")
    
    # Test parameter combinations
    print("\n2. Parameter Combination Testing")
    print("-" * 30)
    param_results = test_parameter_combinations_d7()
    
    print("\nParameter test results:")
    for config, distance in param_results.items():
        print(f"  {config}: distance = {distance}")
    
    # Test flag permutations (limited subset for performance)
    print("\n3. Flag Permutation Testing")
    print("-" * 30)
    print("Testing subset of flag permutations (this may take several minutes)...")
    
    # Test a smaller subset first
    interesting_positions = [
        [1, 5, 3, 7],  # Default
        [0, 6, 2, 4],  # Alternative 1
        [1, 7, 2, 6],  # Alternative 2
        [0, 4, 3, 7],  # Alternative 3
    ]
    
    perm_results = {}
    for positions in interesting_positions:
        try:
            circuit = create_circuit_with_flag_positions_d7(positions)
            distance = compute_distance(circuit)
            perm_results[tuple(positions)] = distance
            print(f"Positions {positions}: distance = {distance}")
        except Exception as e:
            print(f"Failed for positions {positions}: {e}")
    
    # Uncomment for full permutation testing (warning: computationally intensive)
    # full_perm_results = test_all_flag_positions_d7()
    
    print("\n" + "=" * 60)
    print("D7 TESTING COMPLETED")
    print("=" * 60)
    print(f"Check '../../circuit_diagrams/circuits_base/' for generated SVG files")