import stim
from typing import List

# ========================================================================================
# STEANE [[7,1,3]] CODE CONFIGURATION
# ========================================================================================

# Qubit assignments
DATA_QUBITS = list(range(7))      # Data qubits: 0-6
ANCILLA_QUBITS = [7, 8, 9]        # Ancilla qubits for stabilizer measurements  
FLAG_QUBITS = [10, 11, 12]        # Flag qubits for single-flag design

# Stabilizer groups (which data qubits participate in each measurement)
X_STABILIZERS = [
    [0, 1, 2, 6],    # X stabilizer 1
    [2, 3, 4, 6],    # X stabilizer 2  
    [4, 5, 0, 6],    # X stabilizer 3
]

Z_STABILIZERS = [
    [0, 1, 2, 6],    # Z stabilizer 1
    [2, 3, 4, 6],    # Z stabilizer 2
    [4, 5, 0, 6],    # Z stabilizer 3
]

# Logical operators (X and Z on all data qubits)
LOGICAL_X_QUBITS = list(range(7))
LOGICAL_Z_QUBITS = list(range(7))

# ========================================================================================
# DISTANCE 5 [[488]] CODE CONFIGURATION  
# ========================================================================================

# Qubit assignments for distance 5 code
D5_DATA_QUBITS = list(range(17))           # Data qubits: 0-16
D5_ANCILLA_QUBITS = list(range(17, 25))    # Ancilla qubits: 17-24 (8 stabilizers)
D5_FLAG_QUBITS = list(range(25, 33))       # Flag qubits: 25-32 (8 flags)

# Stabilizer groups from the parity check matrix
# From OrderedParityCheckMatrix: {{0,1,3,2}, {0,2,5,4}, {4,5,9,8}, {8,9,13,12}, 
#                                 {7,16,15,11}, {6,7,11,10}, {10,11,15,14}, {2,6,14,9,3,10,13,5}}
D5_STABILIZERS = [
    [0, 1, 2, 3],           # Stabilizer 1
    [0, 2, 4, 5],           # Stabilizer 2
    [4, 5, 8, 9],           # Stabilizer 3
    [8, 9, 12, 13],         # Stabilizer 4
    [7, 11, 15, 16],        # Stabilizer 5
    [6, 7, 10, 11],         # Stabilizer 6
    [10, 11, 14, 15],       # Stabilizer 7
    [2, 3, 5, 6, 9, 10, 13, 14],  # Stabilizer 8 (weight 8)
]

# For distance 5 code, we'll use the same stabilizers for both X and Z measurements
# This code has the same stabilizer structure for X and Z (but it's not a CSS code)
D5_X_STABILIZERS = D5_STABILIZERS
D5_Z_STABILIZERS = D5_STABILIZERS

# Logical operators for distance 5 code (weight 5: qubits {0,1,4,8,12})
D5_LOGICAL_X_QUBITS = [0, 1, 4, 8, 12]
D5_LOGICAL_Z_QUBITS = [0, 1, 4, 8, 12]

# ========================================================================================
# BASIC CIRCUIT OPERATIONS
# ========================================================================================

def reset_with_noise(circuit: stim.Circuit, qubit: int, error_rate: float) -> None:
    """
    Reset a qubit to the |0⟩ state with optional post-reset bit-flip noise.
    
    The reset operation is fundamental for initializing ancilla and flag qubits
    at the beginning of each stabilizer measurement round.
    
    Args:
        circuit: The quantum circuit to append operations to
        qubit: Index of the qubit to reset
        error_rate: Probability of bit-flip error after reset
    """
    circuit.append("R", [qubit])
    if error_rate > 0:
        circuit.append("X_ERROR", [qubit], error_rate)

def hadamard_with_noise(circuit: stim.Circuit, qubit: int, error_rate: float) -> None:
    """
    Apply Hadamard gate with optional single-qubit depolarizing noise.
    
    Hadamard gates are used to:
    - Change measurement basis from Z to X (for X-type stabilizers)
    - Prepare ancilla qubits in superposition states
    - Transform between computational and Hadamard bases
    
    Args:
        circuit: The quantum circuit to append operations to
        qubit: Index of the target qubit
        error_rate: Probability of single-qubit depolarizing error
    """
    circuit.append("H", [qubit])
    if error_rate > 0:
        circuit.append("DEPOLARIZE1", [qubit], error_rate)

def cnot_with_noise(circuit: stim.Circuit, control: int, target: int, error_rate: float) -> None:
    """
    Apply CNOT gate with optional two-qubit depolarizing noise.
    
    CNOT gates are the primary entangling operations used in stabilizer measurements.
    This implementation uses a unified direction: data/flag qubits control, ancilla target.
    
    Args:
        circuit: The quantum circuit to append operations to
        control: Index of the control qubit (always data or flag qubit)
        target: Index of the target qubit (always ancilla qubit)
        error_rate: Probability of two-qubit depolarizing error
    """
    circuit.append("CX", [control, target])
    if error_rate > 0:
        circuit.append("DEPOLARIZE2", [control, target], error_rate)

def measure_with_noise(circuit: stim.Circuit, qubit: int, measurement_error_rate: float) -> None:
    """
    Measure qubit in Z-basis with optional pre-measurement bit-flip error.
    
    Measurement errors can cause syndrome extraction failures, leading to
    incorrect error diagnosis. The error is applied before measurement
    to simulate readout errors.
    
    Args:
        circuit: The quantum circuit to append operations to
        qubit: Index of the qubit to measure
        measurement_error_rate: Probability of measurement error
    """
    if measurement_error_rate > 0:
        circuit.append("X_ERROR", [qubit], measurement_error_rate)
    circuit.append("M", [qubit])

# ========================================================================================
# STABILIZER MEASUREMENT PROTOCOLS
# ========================================================================================

def measure_x_stabilizer_bare(circuit: stim.Circuit, data_qubits: List[int], ancilla: int, 
                              gate_error_rate: float, measurement_error_rate: float):
    """Measure X stabilizer using bare ancilla (no flag qubits)."""
    reset_with_noise(circuit, ancilla, gate_error_rate)
    hadamard_with_noise(circuit, ancilla, gate_error_rate)
    
    # Entangle ancilla with data qubits
    for data_qubit in data_qubits:
        cnot_with_noise(circuit, ancilla, data_qubit, gate_error_rate)
    
    hadamard_with_noise(circuit, ancilla, gate_error_rate)
    measure_with_noise(circuit, ancilla, measurement_error_rate)

def measure_z_stabilizer_bare(circuit: stim.Circuit, data_qubits: List[int], ancilla: int, 
                              gate_error_rate: float, measurement_error_rate: float):
    """Measure Z stabilizer using bare ancilla (no flag qubits)."""
    reset_with_noise(circuit, ancilla, gate_error_rate)
    
    # Entangle ancilla with data qubits
    for data_qubit in data_qubits:
        cnot_with_noise(circuit, data_qubit, ancilla, gate_error_rate)
    
    measure_with_noise(circuit, ancilla, measurement_error_rate)

def measure_x_stabilizer_flag(circuit: stim.Circuit, data_qubits: List[int], ancilla: int, flag: int, 
                              gate_error_rate: float, measurement_error_rate: float):
    """Measure X stabilizer using single flag qubit for hook error detection."""
    reset_with_noise(circuit, flag, gate_error_rate)
    reset_with_noise(circuit, ancilla, gate_error_rate)
    hadamard_with_noise(circuit, ancilla, gate_error_rate)
    
    # Handle different stabilizer weights
    if len(data_qubits) == 4:
        # Standard weight-4 stabilizer: flag after position 0 and before position 3
        cnot_sequence = [data_qubits[0], flag, data_qubits[1], data_qubits[2], flag, data_qubits[3]]
    elif len(data_qubits) == 8:
        # Weight-8 stabilizer: use HACK from C++ code - flag after position 0 and before position 7
        cnot_sequence = [data_qubits[0], flag] + data_qubits[1:7] + [flag, data_qubits[7]]
    else:
        raise ValueError(f"Unsupported stabilizer weight: {len(data_qubits)}. Only weights 4 and 8 are supported.")
    
    for target in cnot_sequence:
        cnot_with_noise(circuit, ancilla, target, gate_error_rate)
    
    hadamard_with_noise(circuit, ancilla, gate_error_rate)
    measure_with_noise(circuit, ancilla, measurement_error_rate)
    measure_with_noise(circuit, flag, measurement_error_rate)

def measure_z_stabilizer_flag(circuit: stim.Circuit, data_qubits: List[int], ancilla: int, flag: int, 
                              gate_error_rate: float, measurement_error_rate: float):
    """Measure Z stabilizer using single flag qubit for hook error detection."""
    reset_with_noise(circuit, flag, gate_error_rate)
    hadamard_with_noise(circuit, flag, gate_error_rate)
    reset_with_noise(circuit, ancilla, gate_error_rate)
    
    # Handle different stabilizer weights
    if len(data_qubits) == 4:
        # Standard weight-4 stabilizer: flag after position 0 and before position 3
        cnot_sequence = [(data_qubits[0], ancilla), (flag, ancilla), (data_qubits[1], ancilla), 
                        (data_qubits[2], ancilla), (flag, ancilla), (data_qubits[3], ancilla)]
    elif len(data_qubits) == 8:
        # Weight-8 stabilizer: use HACK from C++ code - flag after position 0 and before position 7
        cnot_sequence = [(data_qubits[0], ancilla), (flag, ancilla)]
        cnot_sequence.extend([(qubit, ancilla) for qubit in data_qubits[1:7]])
        cnot_sequence.extend([(flag, ancilla), (data_qubits[7], ancilla)])
    else:
        raise ValueError(f"Unsupported stabilizer weight: {len(data_qubits)}. Only weights 4 and 8 are supported.")
    
    for control, target in cnot_sequence:
        cnot_with_noise(circuit, control, target, gate_error_rate)
    
    measure_with_noise(circuit, ancilla, measurement_error_rate)
    hadamard_with_noise(circuit, flag, gate_error_rate)
    measure_with_noise(circuit, flag, measurement_error_rate)

# ========================================================================================
# CIRCUIT-LEVEL CONSTRUCTORS
# ========================================================================================

def create_circuit_level_bare_ancilla(error_rate: float = 0.001, measurement_error: bool = True, initial_observable: bool = False) -> stim.Circuit:
    """
    Create Steane code circuit using bare ancilla measurements (circuit-level model).
    
    Args:
        error_rate: Gate error rate and measurement error rate when enabled
        measurement_error: Whether to include measurement errors
        initial_observable: Whether to include an initial logical measurement.
            The observable is measured after the first stabilizer round so the
            prepared state is projected onto a random stabilizer coset.
    """
    circuit = stim.Circuit()
    measurement_error_rate = error_rate if measurement_error else 0.0
    
    # Initialize data qubits in |0⟩ state
    for qubit in DATA_QUBITS:
        reset_with_noise(circuit, qubit, 0.0)
    circuit.append("TICK")
    
    # First round of stabilizer measurements (no noise to establish baseline)
    for ancilla, x_qubits in zip(ANCILLA_QUBITS, X_STABILIZERS):
        measure_x_stabilizer_bare(circuit, x_qubits, ancilla, 0.0, 0.0)
    for ancilla, z_qubits in zip(ANCILLA_QUBITS, Z_STABILIZERS):
        measure_z_stabilizer_bare(circuit, z_qubits, ancilla, 0.0, 0.0)
    circuit.append("TICK")

    # Optional initial logical observable measurements after the first
    # stabilizer round. This places the observable after projection to a
    # random stabilizer coset so that its baseline is correct.
    if initial_observable:
        z_targets = []
        for i, qubit in enumerate(LOGICAL_Z_QUBITS):
            z_targets.append(stim.target_z(qubit))
            if i < len(LOGICAL_Z_QUBITS) - 1:
                z_targets.append(stim.target_combiner())
        circuit.append("MPP", z_targets)
        circuit.append("OBSERVABLE_INCLUDE", [stim.target_rec(-1)], 1)
        circuit.append("TICK")

    # Apply noise to data qubits
    for qubit in DATA_QUBITS:
        if error_rate > 0:
            circuit.append("DEPOLARIZE1", [qubit], error_rate)
    circuit.append("TICK")
    
    # Second round of stabilizer measurements  
    for ancilla, x_qubits in zip(ANCILLA_QUBITS, X_STABILIZERS):
        measure_x_stabilizer_bare(circuit, x_qubits, ancilla, error_rate, measurement_error_rate)
    for ancilla, z_qubits in zip(ANCILLA_QUBITS, Z_STABILIZERS):
        measure_z_stabilizer_bare(circuit, z_qubits, ancilla, error_rate, measurement_error_rate)
    
    # Final round of ideal stabilizer measurements (no noise)
    for ancilla, x_qubits in zip(ANCILLA_QUBITS, X_STABILIZERS):
        measure_x_stabilizer_bare(circuit, x_qubits, ancilla, 0.0, 0.0)
    for ancilla, z_qubits in zip(ANCILLA_QUBITS, Z_STABILIZERS):
        measure_z_stabilizer_bare(circuit, z_qubits, ancilla, 0.0, 0.0)
    
    # Add detectors to compare rounds 2 and 3 only
    round_2_offset = -12
    # No adjustment needed for initial_observable because Round 2 position doesn't change
    # Round 2 is always at positions [-12 to -7] regardless of initial_observable
        
    for i in range(6):  # 3 X + 3 Z stabilizers
        circuit.append(
            "DETECTOR",
            [stim.target_rec(-6 + i), stim.target_rec(round_2_offset + i)],
        )
    circuit.append("TICK")
    
    # Final logical observable measurements
    z_targets = []
    for i, qubit in enumerate(LOGICAL_Z_QUBITS):
        z_targets.append(stim.target_z(qubit))
        if i < len(LOGICAL_Z_QUBITS) - 1:
            z_targets.append(stim.target_combiner())
    circuit.append("MPP", z_targets)
    circuit.append("OBSERVABLE_INCLUDE", [stim.target_rec(-1)], 1)
    
    return circuit

def create_circuit_level_single_flag(error_rate: float = 0.001, measurement_error: bool = True, initial_observable: bool = False) -> stim.Circuit:
    """
    Create Steane code circuit using single flag measurements (circuit-level model).
    
    Args:
        error_rate: Gate error rate and measurement error rate when enabled
        measurement_error: Whether to include measurement errors
        initial_observable: Whether to include an initial logical measurement.
            The observable is measured after the first stabilizer round so the
            prepared state is projected onto a random stabilizer coset.
    """
    circuit = stim.Circuit()
    measurement_error_rate = error_rate if measurement_error else 0.0
    
    # Initialize data qubits in |0⟩ state
    for qubit in DATA_QUBITS:
        reset_with_noise(circuit, qubit, 0.0)
    circuit.append("TICK")
    
    # First round of stabilizer measurements with flags (minimal noise to establish baseline)
    for ancilla, flag, x_qubits in zip(ANCILLA_QUBITS, FLAG_QUBITS, X_STABILIZERS):
        measure_x_stabilizer_flag(circuit, x_qubits, ancilla, flag, 0.0, 0.0)
    for ancilla, flag, z_qubits in zip(ANCILLA_QUBITS, FLAG_QUBITS, Z_STABILIZERS):
        measure_z_stabilizer_flag(circuit, z_qubits, ancilla, flag, 0.0, 0.0)
    circuit.append("TICK")

    # Optional initial logical observable measurements after the first flag
    # round. This ensures the logical baseline is measured after the state is
    # projected into a random stabilizer coset.
    if initial_observable:
        z_targets = []
        for i, qubit in enumerate(LOGICAL_Z_QUBITS):
            z_targets.append(stim.target_z(qubit))
            if i < len(LOGICAL_Z_QUBITS) - 1:
                z_targets.append(stim.target_combiner())
        circuit.append("MPP", z_targets)
        circuit.append("OBSERVABLE_INCLUDE", [stim.target_rec(-1)], 1)
        circuit.append("TICK")

    # Apply noise to data qubits
    for qubit in DATA_QUBITS:
        if error_rate > 0:
            circuit.append("DEPOLARIZE1", [qubit], error_rate)
    circuit.append("TICK")
    
    # Second round of stabilizer measurements with flags
    for ancilla, flag, x_qubits in zip(ANCILLA_QUBITS, FLAG_QUBITS, X_STABILIZERS):
        measure_x_stabilizer_flag(circuit, x_qubits, ancilla, flag, error_rate, measurement_error_rate)
    for ancilla, flag, z_qubits in zip(ANCILLA_QUBITS, FLAG_QUBITS, Z_STABILIZERS):
        measure_z_stabilizer_flag(circuit, z_qubits, ancilla, flag, error_rate, measurement_error_rate)
    
    # Add detectors to compare measurement rounds (2 measurements per stabilizer: ancilla + flag)
    first_round_offset = -24
    if initial_observable:
        first_round_offset -= 1

    for i in range(12):  # 6 stabilizers x 2 measurements each
        circuit.append(
            "DETECTOR",
            [stim.target_rec(-12 + i), stim.target_rec(first_round_offset + i)],
        )
    circuit.append("TICK")
    
    # Final round of ideal stabilizer measurements with flags (no noise)
    for ancilla, flag, x_qubits in zip(ANCILLA_QUBITS, FLAG_QUBITS, X_STABILIZERS):
        measure_x_stabilizer_flag(circuit, x_qubits, ancilla, flag, 0.0, 0.0)
    for ancilla, flag, z_qubits in zip(ANCILLA_QUBITS, FLAG_QUBITS, Z_STABILIZERS):
        measure_z_stabilizer_flag(circuit, z_qubits, ancilla, flag, 0.0, 0.0)
    
    # Add detectors to compare rounds 2 and 3 only (2 measurements per stabilizer)
    round_2_offset = -24
    # No adjustment needed for initial_observable because Round 2 position doesn't change
    # Round 2 is always at positions [-24 to -13] regardless of initial_observable
        
    for i in range(12):  # 6 stabilizers x 2 measurements each
        circuit.append(
            "DETECTOR",
            [stim.target_rec(-12 + i), stim.target_rec(round_2_offset + i)],
        )
    circuit.append("TICK")
    
    # Final logical observable measurements
    z_targets = []
    for i, qubit in enumerate(LOGICAL_Z_QUBITS):
        z_targets.append(stim.target_z(qubit))
        if i < len(LOGICAL_Z_QUBITS) - 1:
            z_targets.append(stim.target_combiner())
    circuit.append("MPP", z_targets)
    circuit.append("OBSERVABLE_INCLUDE", [stim.target_rec(-1)], 1)
    
    return circuit

# Legacy function names for backward compatibility
def create_bare_ancilla_circuit(error_rate: float = 0.001, measurement_error: bool = True) -> stim.Circuit:
    """Legacy wrapper for create_circuit_level_bare_ancilla."""
    return create_circuit_level_bare_ancilla(error_rate, measurement_error)

def create_single_flag_circuit(error_rate: float = 0.001, measurement_error: bool = True) -> stim.Circuit:
    """Legacy wrapper for create_circuit_level_single_flag."""
    return create_circuit_level_single_flag(error_rate, measurement_error)

# ========================================================================================
# DISTANCE 5 [[488]] CODE CIRCUIT CONSTRUCTORS
# ========================================================================================

def create_d5_circuit_level_bare_ancilla(error_rate: float = 0.001, measurement_error: bool = True, initial_observable: bool = False) -> stim.Circuit:
    """
    Create distance 5 [[488]] code circuit using bare ancilla measurements (circuit-level model).
    
    Args:
        error_rate: Gate error rate and measurement error rate when enabled
        measurement_error: Whether to include measurement errors
        initial_observable: Whether to include an initial logical measurement.
            The observable is measured after the first stabilizer round so the
            prepared state is projected onto a random stabilizer coset.
    """
    circuit = stim.Circuit()
    measurement_error_rate = error_rate if measurement_error else 0.0
    
    # Initialize data qubits in |0⟩ state
    for qubit in D5_DATA_QUBITS:
        reset_with_noise(circuit, qubit, 0.0)
    circuit.append("TICK")
    
    # First round of stabilizer measurements (no noise to establish baseline)
    for ancilla, x_qubits in zip(D5_ANCILLA_QUBITS, D5_X_STABILIZERS):
        measure_x_stabilizer_bare(circuit, x_qubits, ancilla, 0.0, 0.0)
    for ancilla, z_qubits in zip(D5_ANCILLA_QUBITS, D5_Z_STABILIZERS):
        measure_z_stabilizer_bare(circuit, z_qubits, ancilla, 0.0, 0.0)
    circuit.append("TICK")

    # Optional initial logical observable measurements after the first
    # stabilizer round. This places the observable after projection to a
    # random stabilizer coset so that its baseline is correct.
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
    
    # Second round of stabilizer measurements  
    for ancilla, x_qubits in zip(D5_ANCILLA_QUBITS, D5_X_STABILIZERS):
        measure_x_stabilizer_bare(circuit, x_qubits, ancilla, error_rate, measurement_error_rate)
    for ancilla, z_qubits in zip(D5_ANCILLA_QUBITS, D5_Z_STABILIZERS):
        measure_z_stabilizer_bare(circuit, z_qubits, ancilla, error_rate, measurement_error_rate)
    
    # Final round of ideal stabilizer measurements (no noise)
    for ancilla, x_qubits in zip(D5_ANCILLA_QUBITS, D5_X_STABILIZERS):
        measure_x_stabilizer_bare(circuit, x_qubits, ancilla, 0.0, 0.0)
    for ancilla, z_qubits in zip(D5_ANCILLA_QUBITS, D5_Z_STABILIZERS):
        measure_z_stabilizer_bare(circuit, z_qubits, ancilla, 0.0, 0.0)
    
    # Add detectors to compare rounds 2 and 3 only
    round_2_offset = -16  # 8 X + 8 Z stabilizers = 16 measurements
    # No adjustment needed for initial_observable because Round 2 position doesn't change
    # Round 2 is always at positions [-16 to -1] regardless of initial_observable
        
    for i in range(16):  # 8 X + 8 Z stabilizers
        circuit.append(
            "DETECTOR",
            [stim.target_rec(-16 + i), stim.target_rec(round_2_offset + i)],
        )
    circuit.append("TICK")
    
    # Final logical observable measurements
    z_targets = []
    for i, qubit in enumerate(D5_LOGICAL_Z_QUBITS):
        z_targets.append(stim.target_z(qubit))
        if i < len(D5_LOGICAL_Z_QUBITS) - 1:
            z_targets.append(stim.target_combiner())
    circuit.append("MPP", z_targets)
    circuit.append("OBSERVABLE_INCLUDE", [stim.target_rec(-1)], 1)
    
    return circuit

def create_d5_circuit_level_single_flag(error_rate: float = 0.001, measurement_error: bool = True, initial_observable: bool = False) -> stim.Circuit:
    """
    Create distance 5 [[488]] code circuit using single flag measurements (circuit-level model).
    
    Args:
        error_rate: Gate error rate and measurement error rate when enabled
        measurement_error: Whether to include measurement errors
        initial_observable: Whether to include an initial logical measurement.
            The observable is measured after the first stabilizer round so the
            prepared state is projected onto a random stabilizer coset.
    """
    circuit = stim.Circuit()
    measurement_error_rate = error_rate if measurement_error else 0.0
    
    # Initialize data qubits in |0⟩ state
    for qubit in D5_DATA_QUBITS:
        reset_with_noise(circuit, qubit, 0.0)
    circuit.append("TICK")
    
    # First round of stabilizer measurements with flags (no noise to establish baseline)
    for ancilla, flag, x_qubits in zip(D5_ANCILLA_QUBITS, D5_FLAG_QUBITS, D5_X_STABILIZERS):
        measure_x_stabilizer_flag(circuit, x_qubits, ancilla, flag, 0.0, 0.0)
    for ancilla, flag, z_qubits in zip(D5_ANCILLA_QUBITS, D5_FLAG_QUBITS, D5_Z_STABILIZERS):
        measure_z_stabilizer_flag(circuit, z_qubits, ancilla, flag, 0.0, 0.0)
    circuit.append("TICK")

    # Optional initial logical observable measurements after the first
    # stabilizer round. This places the observable after projection to a
    # random stabilizer coset so that its baseline is correct.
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
    
    # Second round of stabilizer measurements with flags
    for ancilla, flag, x_qubits in zip(D5_ANCILLA_QUBITS, D5_FLAG_QUBITS, D5_X_STABILIZERS):
        measure_x_stabilizer_flag(circuit, x_qubits, ancilla, flag, error_rate, measurement_error_rate)
    for ancilla, flag, z_qubits in zip(D5_ANCILLA_QUBITS, D5_FLAG_QUBITS, D5_Z_STABILIZERS):
        measure_z_stabilizer_flag(circuit, z_qubits, ancilla, flag, error_rate, measurement_error_rate)
    
    # Add detectors to compare first and second rounds (2 measurements per stabilizer)
    # We have 8 X stabilizers + 8 Z stabilizers = 16 total, each producing 2 measurements = 32 measurements per round
    first_round_offset = -64  # First round is 64 positions back (32 from round 2 + 32 from round 1)
    if initial_observable:
        first_round_offset -= 1  # Account for the initial observable measurement
    
    for i in range(32):  # 16 stabilizers x 2 measurements each
        circuit.append(
            "DETECTOR",
            [stim.target_rec(-32 + i), stim.target_rec(first_round_offset + i)],
        )
    circuit.append("TICK")
    
    # Final round of ideal stabilizer measurements with flags (no noise)
    for ancilla, flag, x_qubits in zip(D5_ANCILLA_QUBITS, D5_FLAG_QUBITS, D5_X_STABILIZERS):
        measure_x_stabilizer_flag(circuit, x_qubits, ancilla, flag, 0.0, 0.0)
    for ancilla, flag, z_qubits in zip(D5_ANCILLA_QUBITS, D5_FLAG_QUBITS, D5_Z_STABILIZERS):
        measure_z_stabilizer_flag(circuit, z_qubits, ancilla, flag, 0.0, 0.0)
    
    # Add detectors to compare rounds 2 and 3 only (2 measurements per stabilizer)
    round_2_offset = -64  # Round 2 is 64 positions back from round 3
    # No adjustment needed for initial_observable because Round 2 position is relative to Round 3
        
    for i in range(32):  # 16 stabilizers x 2 measurements each
        circuit.append(
            "DETECTOR",
            [stim.target_rec(-32 + i), stim.target_rec(round_2_offset + i)],
        )
    circuit.append("TICK")
    
    # Final logical observable measurements
    z_targets = []
    for i, qubit in enumerate(D5_LOGICAL_Z_QUBITS):
        z_targets.append(stim.target_z(qubit))
        if i < len(D5_LOGICAL_Z_QUBITS) - 1:
            z_targets.append(stim.target_combiner())
    circuit.append("MPP", z_targets)
    circuit.append("OBSERVABLE_INCLUDE", [stim.target_rec(-1)], 1)
    
    return circuit

# ========================================================================================
# DISTANCE ANALYSIS CIRCUITS
# ========================================================================================

def create_code_capacity_circuit(error_rate: float = 0.001) -> stim.Circuit:
    """
    Create simplified circuit for distance analysis using code capacity model.
    Uses direct MPP measurements with only data qubit noise - no measurement errors.
    This matches the approach in code_capacity.py for comparison.
    """
    circuit = stim.Circuit()
    
    # Logical Z observable (Z on all data qubits)
    z_targets = []
    for i, qubit in enumerate(LOGICAL_Z_QUBITS):
        z_targets.append(stim.target_z(qubit))
        if i < len(LOGICAL_Z_QUBITS) - 1:
            z_targets.append(stim.target_combiner())
    circuit.append("MPP", z_targets)
    circuit.append("OBSERVABLE_INCLUDE", [stim.target_rec(-1)], 1)
    circuit.append("TICK")
    
    # Stabilizer measurements using MPP
    for x_qubits in X_STABILIZERS:
        targets = []
        for i, qubit in enumerate(x_qubits):
            targets.append(stim.target_x(qubit))
            if i < len(x_qubits) - 1:
                targets.append(stim.target_combiner())
        circuit.append("MPP", targets)
    
    for z_qubits in Z_STABILIZERS:
        targets = []
        for i, qubit in enumerate(z_qubits):
            targets.append(stim.target_z(qubit))
            if i < len(z_qubits) - 1:
                targets.append(stim.target_combiner())
        circuit.append("MPP", targets)
    circuit.append("TICK")
    
    # Apply noise to data qubits only
    circuit.append("DEPOLARIZE1", DATA_QUBITS, error_rate)
    circuit.append("TICK")
    
    # Repeat stabilizer measurements using MPP
    for x_qubits in X_STABILIZERS:
        targets = []
        for i, qubit in enumerate(x_qubits):
            targets.append(stim.target_x(qubit))
            if i < len(x_qubits) - 1:
                targets.append(stim.target_combiner())
        circuit.append("MPP", targets)
    
    for z_qubits in Z_STABILIZERS:
        targets = []
        for i, qubit in enumerate(z_qubits):
            targets.append(stim.target_z(qubit))
            if i < len(z_qubits) - 1:
                targets.append(stim.target_combiner())
        circuit.append("MPP", targets)
    
    # Add detectors
    for i in range(6):
        circuit.append("DETECTOR", [stim.target_rec(-6 + i), stim.target_rec(-12 + i)])
    circuit.append("TICK")
    
    # Final logical measurements
    circuit.append("MPP", z_targets)
    circuit.append("OBSERVABLE_INCLUDE", [stim.target_rec(-1)], 1)
    
    return circuit

def create_phenomenological_circuit(error_rate: float = 0.001) -> stim.Circuit:
    """
    Create circuit for distance analysis using phenomenological model.
    Uses direct MPP measurements with measurement errors included.
    This includes both data qubit noise and measurement errors.
    """
    circuit = stim.Circuit()
    
    # Logical Z observable (Z on all data qubits)
    z_targets = []
    for i, qubit in enumerate(LOGICAL_Z_QUBITS):
        z_targets.append(stim.target_z(qubit))
        if i < len(LOGICAL_Z_QUBITS) - 1:
            z_targets.append(stim.target_combiner())
    circuit.append("MPP", z_targets, error_rate)  # Add measurement error
    circuit.append("OBSERVABLE_INCLUDE", [stim.target_rec(-1)], 1)
    circuit.append("TICK")
    
    # Stabilizer measurements using MPP with measurement errors
    for x_qubits in X_STABILIZERS:
        targets = []
        for i, qubit in enumerate(x_qubits):
            targets.append(stim.target_x(qubit))
            if i < len(x_qubits) - 1:
                targets.append(stim.target_combiner())
        circuit.append("MPP", targets, error_rate)  # Add measurement error
    
    for z_qubits in Z_STABILIZERS:
        targets = []
        for i, qubit in enumerate(z_qubits):
            targets.append(stim.target_z(qubit))
            if i < len(z_qubits) - 1:
                targets.append(stim.target_combiner())
        circuit.append("MPP", targets, error_rate)  # Add measurement error
    circuit.append("TICK")
    
    # Apply noise to data qubits
    circuit.append("DEPOLARIZE1", DATA_QUBITS, error_rate)
    circuit.append("TICK")
    
    # Repeat stabilizer measurements with measurement errors
    for x_qubits in X_STABILIZERS:
        targets = []
        for i, qubit in enumerate(x_qubits):
            targets.append(stim.target_x(qubit))
            if i < len(x_qubits) - 1:
                targets.append(stim.target_combiner())
        circuit.append("MPP", targets, error_rate)  # Add measurement error
    
    for z_qubits in Z_STABILIZERS:
        targets = []
        for i, qubit in enumerate(z_qubits):
            targets.append(stim.target_z(qubit))
            if i < len(z_qubits) - 1:
                targets.append(stim.target_combiner())
        circuit.append("MPP", targets, error_rate)  # Add measurement error
    
    # Add detectors
    for i in range(6):
        circuit.append("DETECTOR", [stim.target_rec(-6 + i), stim.target_rec(-12 + i)])
    circuit.append("TICK")
    
    # Final logical measurements with measurement errors
    circuit.append("MPP", z_targets, error_rate)  # Add measurement error
    circuit.append("OBSERVABLE_INCLUDE", [stim.target_rec(-1)], 1)
    
    return circuit

def create_d5_code_capacity_circuit(error_rate: float = 0.001) -> stim.Circuit:
    """
    Create distance 5 [[488]] code circuit for distance analysis using code capacity model.
    Uses direct MPP measurements with only data qubit noise - no measurement errors.
    """
    circuit = stim.Circuit()
    
    # Logical Z observable (Z on logical qubits)
    z_targets = []
    for i, qubit in enumerate(D5_LOGICAL_Z_QUBITS):
        z_targets.append(stim.target_z(qubit))
        if i < len(D5_LOGICAL_Z_QUBITS) - 1:
            z_targets.append(stim.target_combiner())
    circuit.append("MPP", z_targets)
    circuit.append("OBSERVABLE_INCLUDE", [stim.target_rec(-1)], 1)
    circuit.append("TICK")
    
    # Stabilizer measurements using MPP
    for x_qubits in D5_X_STABILIZERS:
        targets = []
        for i, qubit in enumerate(x_qubits):
            targets.append(stim.target_x(qubit))
            if i < len(x_qubits) - 1:
                targets.append(stim.target_combiner())
        circuit.append("MPP", targets)
    
    for z_qubits in D5_Z_STABILIZERS:
        targets = []
        for i, qubit in enumerate(z_qubits):
            targets.append(stim.target_z(qubit))
            if i < len(z_qubits) - 1:
                targets.append(stim.target_combiner())
        circuit.append("MPP", targets)
    circuit.append("TICK")
    
    # Apply noise to data qubits only
    circuit.append("DEPOLARIZE1", D5_DATA_QUBITS, error_rate)
    circuit.append("TICK")
    
    # Repeat stabilizer measurements using MPP
    for x_qubits in D5_X_STABILIZERS:
        targets = []
        for i, qubit in enumerate(x_qubits):
            targets.append(stim.target_x(qubit))
            if i < len(x_qubits) - 1:
                targets.append(stim.target_combiner())
        circuit.append("MPP", targets)
    
    for z_qubits in D5_Z_STABILIZERS:
        targets = []
        for i, qubit in enumerate(z_qubits):
            targets.append(stim.target_z(qubit))
            if i < len(z_qubits) - 1:
                targets.append(stim.target_combiner())
        circuit.append("MPP", targets)
    
    # Add detectors
    for i in range(16):  # 8 X + 8 Z stabilizers
        circuit.append("DETECTOR", [stim.target_rec(-16 + i), stim.target_rec(-32 + i)])
    circuit.append("TICK")
    
    # Final logical measurements
    circuit.append("MPP", z_targets)
    circuit.append("OBSERVABLE_INCLUDE", [stim.target_rec(-1)], 1)
    
    return circuit

def create_d5_phenomenological_circuit(error_rate: float = 0.001) -> stim.Circuit:
    """
    Create distance 5 [[488]] code circuit for distance analysis using phenomenological model.
    Uses direct MPP measurements with measurement errors included.
    This includes both data qubit noise and measurement errors.
    """
    circuit = stim.Circuit()
    
    # Logical Z observable (Z on logical qubits)
    z_targets = []
    for i, qubit in enumerate(D5_LOGICAL_Z_QUBITS):
        z_targets.append(stim.target_z(qubit))
        if i < len(D5_LOGICAL_Z_QUBITS) - 1:
            z_targets.append(stim.target_combiner())
    circuit.append("MPP", z_targets, error_rate)  # Add measurement error
    circuit.append("OBSERVABLE_INCLUDE", [stim.target_rec(-1)], 1)
    circuit.append("TICK")
    
    # Stabilizer measurements using MPP with measurement errors
    for x_qubits in D5_X_STABILIZERS:
        targets = []
        for i, qubit in enumerate(x_qubits):
            targets.append(stim.target_x(qubit))
            if i < len(x_qubits) - 1:
                targets.append(stim.target_combiner())
        circuit.append("MPP", targets, error_rate)  # Add measurement error
    
    for z_qubits in D5_Z_STABILIZERS:
        targets = []
        for i, qubit in enumerate(z_qubits):
            targets.append(stim.target_z(qubit))
            if i < len(z_qubits) - 1:
                targets.append(stim.target_combiner())
        circuit.append("MPP", targets, error_rate)  # Add measurement error
    circuit.append("TICK")
    
    # Apply noise to data qubits
    circuit.append("DEPOLARIZE1", D5_DATA_QUBITS, error_rate)
    circuit.append("TICK")
    
    # Repeat stabilizer measurements with measurement errors
    for x_qubits in D5_X_STABILIZERS:
        targets = []
        for i, qubit in enumerate(x_qubits):
            targets.append(stim.target_x(qubit))
            if i < len(x_qubits) - 1:
                targets.append(stim.target_combiner())
        circuit.append("MPP", targets, error_rate)  # Add measurement error
    
    for z_qubits in D5_Z_STABILIZERS:
        targets = []
        for i, qubit in enumerate(z_qubits):
            targets.append(stim.target_z(qubit))
            if i < len(z_qubits) - 1:
                targets.append(stim.target_combiner())
        circuit.append("MPP", targets, error_rate)  # Add measurement error
    
    # Add detectors
    for i in range(16):  # 8 X + 8 Z stabilizers
        circuit.append("DETECTOR", [stim.target_rec(-16 + i), stim.target_rec(-32 + i)])
    circuit.append("TICK")
    
    # Final logical measurements with measurement errors
    circuit.append("MPP", z_targets, error_rate)  # Add measurement error
    circuit.append("OBSERVABLE_INCLUDE", [stim.target_rec(-1)], 1)
    
    return circuit

def compute_distance(circuit: stim.Circuit) -> int:
    """Compute the minimum number of errors that cause undetectable logical errors."""
    try:
        # First, let's check if the circuit has observables and detectors
        num_observables = circuit.num_observables
        num_detectors = circuit.num_detectors
        
        if num_observables == 0:
            return -1
            
        if num_detectors == 0:
            return -1
        
        error_mechanism: List[stim.ExplainedError] = circuit.search_for_undetectable_logical_errors(
        # For bigger codes, you will likely want to do a truncated search where these parameters
        # are tuned to only explore smaller potential errors.
        # For the 9 4 8 8 code, the best parameters found are:
        #   - dont_explore_edges_increasing_symptom_degree=True: This restricts the search to only consider error sets that reduce the number of detection events at each step, making the search more efficient and focused on minimal errors.
        #   - dont_explore_detection_event_sets_with_size_above=8: This limits the search to error sets that produce at most 8 detection events, which matches the code's stabilizer structure and avoids exploring unnecessarily large error sets.
        #   - dont_explore_edges_with_degree_above=8: This restricts the search to edges (errors) that affect at most 8 detection events, again matching the code's structure and focusing on relevant errors.
        #   - canonicalize_circuit_errors=True: This ensures that only one representative is returned for each unique error syndrome, making the results concise and easier to interpret.
        dont_explore_edges_increasing_symptom_degree=False,
        dont_explore_detection_event_sets_with_size_above=99999,
        dont_explore_edges_with_degree_above=99999,
        canonicalize_circuit_errors=True,
    )
        
        if error_mechanism is None:
            return 0
        
        # shortest_graphlike_error returns a single error mechanism, not a list
        # For distance calculation, we need to count the number of physical errors
        error_str = str(error_mechanism)
        
        # Count physical error instructions by looking for error patterns
        # This is a simplified approach since shortest_graphlike_error gives us the minimal error
        tokens = error_str.split()
        
        # Look for actual error instructions (X_ERROR, Y_ERROR, Z_ERROR, DEPOLARIZE1, etc.)
        error_patterns = ['X_ERROR', 'Y_ERROR', 'Z_ERROR', 'DEPOLARIZE1', 'DEPOLARIZE2', 'PAULI_CHANNEL_1']
        error_count = sum(1 for token in tokens if any(pattern in token for pattern in error_patterns))
        
        # If no specific error patterns found, use a heuristic based on the error mechanism structure
        if error_count == 0:
            # The shortest graphlike error represents the minimum distance
            # If we found an error mechanism, the distance is at least 1
            error_count = 1

        assert len(error_mechanism) == error_count, f"Mismatch in error count calculation: {len(error_mechanism)} vs {error_count} - {error_mechanism}"

        return error_count
        
    except Exception as e:
        print(f"Error computing distance: {e}")
        return -1

def print_trivial_syndrome_logical_faults(circuits: dict[str, stim.Circuit]) -> None:
    """Print single faults causing logical errors with no triggered detectors.

    Args:
        circuits: Mapping from circuit names to ``stim.Circuit`` objects.
    """
    print("\nShortest graphlike logical errors:")
    for name, circuit in circuits.items():
        print(f"\n{name}:")
        try:
            fault = circuit.shortest_graphlike_error(
                canonicalize_circuit_errors=True,
                ignore_ungraphlike_errors=True
            )
        except Exception as exc:  # pragma: no cover - Stim may not be installed
            print(f"  Error during search: {exc}")
            continue

        if not fault:
            print("  No logical faults found.")
            continue

        print(f"  Shortest error: {len(fault)}")
        
        fault_str = str(fault)
        tokens = fault_str.split()
        dets = [t for t in tokens if t.startswith("D")]
        obs = [t for t in tokens if t.startswith("L")]

# ========================================================================================
# MAIN EXECUTION
# ========================================================================================

if __name__ == "__main__":
    print("STEANE [[7,1,3]] CODE: PARAMETER TESTING")
    print("=" * 60)
    
    # Test parameter combinations
    circuits = {
        "Bare (no meas, no init obs)": create_circuit_level_bare_ancilla(measurement_error=False, initial_observable=False),
        "Bare (no meas, with init obs)": create_circuit_level_bare_ancilla(measurement_error=False, initial_observable=True),
        "Flag (no meas, no init obs)": create_circuit_level_single_flag(measurement_error=False, initial_observable=False),
        "Flag (no meas, with init obs)": create_circuit_level_single_flag(measurement_error=False, initial_observable=True),
        "Flag (meas, no init obs)": create_circuit_level_single_flag(measurement_error=True, initial_observable=False),
        "Flag (meas, with init obs)": create_circuit_level_single_flag(measurement_error=True, initial_observable=True),
        "Phenomenological": create_phenomenological_circuit(),
        "Code capacity": create_code_capacity_circuit(),
    }
    
    print("\nDISTANCE 5 [[488]] CODE: PARAMETER TESTING")
    print("=" * 60)
    
    # Test distance 5 parameter combinations
    d5_circuits = {
        "D5 Bare (no meas, no init obs)": create_d5_circuit_level_bare_ancilla(measurement_error=False, initial_observable=False),
        "D5 Bare (no meas, with init obs)": create_d5_circuit_level_bare_ancilla(measurement_error=False, initial_observable=True),
        "D5 Flag (no meas, no init obs)": create_d5_circuit_level_single_flag(measurement_error=False, initial_observable=False),
        "D5 Flag (no meas, with init obs)": create_d5_circuit_level_single_flag(measurement_error=False, initial_observable=True),
        "D5 Flag (meas, no init obs)": create_d5_circuit_level_single_flag(measurement_error=True, initial_observable=False),
        "D5 Flag (meas, with init obs)": create_d5_circuit_level_single_flag(measurement_error=True, initial_observable=True),
        "D5 Phenomenological": create_d5_phenomenological_circuit(),
        "D5 Code capacity": create_d5_code_capacity_circuit(),
    }
    
    # Combine all circuits for analysis
    all_circuits = {**circuits, **d5_circuits}
    
    print("\nDistance Analysis:")
    print("\nSteane [[7,1,3]] Code:")
    for name, circuit in circuits.items():
        distance = compute_distance(circuit)
        print(f"  {name}: {distance}")
    
    print("\nDistance 5 [[488]] Code:")
    for name, circuit in d5_circuits.items():
        distance = compute_distance(circuit)
        print(f"  {name}: {distance}")
    
    # Generate diagrams
    import os
    diagrams_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "circuit_diagrams", "circuits_base")
    os.makedirs(diagrams_dir, exist_ok=True)
    
    for name, circuit in all_circuits.items():
        filename = name.lower().replace(" ", "_").replace("(", "").replace(")", "").replace(",", "")
        diagram = circuit.diagram("timeline-svg")
        with open(os.path.join(diagrams_dir, f"{filename}.svg"), "w") as f:
            f.write(str(diagram))

    print_trivial_syndrome_logical_faults(all_circuits)
    
    # Generate circuit diagrams in separate directory
    print("\nGenerating circuit diagrams...")
    circuit_diagrams_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "circuit_diagrams", "circuits_base")
    os.makedirs(circuit_diagrams_dir, exist_ok=True)
    
    for name, circuit in all_circuits.items():
        try:
            filename = name.lower().replace(" ", "_").replace("(", "").replace(")", "").replace(",", "")
            diagram = circuit.diagram("timeline-svg")
            filepath = os.path.join(circuit_diagrams_dir, f"{filename}.svg")
            with open(filepath, "w") as f:
                f.write(str(diagram))
            print(f"Generated: {filename}.svg")
        except Exception as e:
            print(f"Failed to generate {name}: {e}")
    
    print(f"\nCircuit diagrams saved to: {circuit_diagrams_dir}")

