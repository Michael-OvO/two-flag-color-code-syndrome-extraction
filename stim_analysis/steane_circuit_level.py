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
# BASIC CIRCUIT OPERATIONS
# ========================================================================================

def reset_with_noise(circuit: stim.Circuit, qubit: int, error_rate: float):
    """Reset a qubit to |0>> with optional bit-flip error."""
    circuit.append("R", [qubit])
    if error_rate > 0:
        circuit.append("X_ERROR", [qubit], error_rate)

def hadamard_with_noise(circuit: stim.Circuit, qubit: int, error_rate: float):
    """Apply Hadamard gate with optional depolarizing noise."""
    circuit.append("H", [qubit])
    if error_rate > 0:
        circuit.append("DEPOLARIZE1", [qubit], error_rate)

def cnot_with_noise(circuit: stim.Circuit, control: int, target: int, error_rate: float):
    """Apply CNOT gate with optional two-qubit depolarizing noise."""
    circuit.append("CX", [control, target])
    if error_rate > 0:
        circuit.append("DEPOLARIZE2", [control, target], error_rate)

def measure_with_noise(circuit: stim.Circuit, qubit: int, measurement_error_rate: float):
    """Measure qubit in Z basis with optional measurement error."""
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
    
    # Flag-based measurement sequence
    cnot_sequence = [data_qubits[0], flag, data_qubits[1], data_qubits[2], flag, data_qubits[3]]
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
    
    # Flag-based measurement sequence  
    cnot_sequence = [(data_qubits[0], ancilla), (flag, ancilla), (data_qubits[1], ancilla), 
                    (data_qubits[2], ancilla), (flag, ancilla), (data_qubits[3], ancilla)]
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
    
    # Initialize data qubits in |0>⟩ state
    for qubit in DATA_QUBITS:
        reset_with_noise(circuit, qubit, error_rate)
    circuit.append("TICK")
    

    
    # First round of stabilizer measurements
    for ancilla, x_qubits in zip(ANCILLA_QUBITS, X_STABILIZERS):
        measure_x_stabilizer_bare(circuit, x_qubits, ancilla, error_rate, measurement_error_rate)
    for ancilla, z_qubits in zip(ANCILLA_QUBITS, Z_STABILIZERS):
        measure_z_stabilizer_bare(circuit, z_qubits, ancilla, error_rate, measurement_error_rate)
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
    
    # Add detectors to compare measurement rounds
    # Adjust offsets if an initial logical observable measurement was inserted
    first_round_offset = -12
    if initial_observable:
        first_round_offset -= 1

    for i in range(6):  # 3 X + 3 Z stabilizers
        circuit.append(
            "DETECTOR",
            [stim.target_rec(-6 + i), stim.target_rec(first_round_offset + i)],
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
    
    # Initialize data qubits in |0>⟩ state
    for qubit in DATA_QUBITS:
        reset_with_noise(circuit, qubit, error_rate)
    circuit.append("TICK")
    

    
    # First round of stabilizer measurements with flags
    for ancilla, flag, x_qubits in zip(ANCILLA_QUBITS, FLAG_QUBITS, X_STABILIZERS):
        measure_x_stabilizer_flag(circuit, x_qubits, ancilla, flag, error_rate, measurement_error_rate)
    for ancilla, flag, z_qubits in zip(ANCILLA_QUBITS, FLAG_QUBITS, Z_STABILIZERS):
        measure_z_stabilizer_flag(circuit, z_qubits, ancilla, flag, error_rate, measurement_error_rate)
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
    
    # Repeat stabilizer measurements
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
        
        error_mechanisms = circuit.search_for_undetectable_logical_errors(
            dont_explore_edges_increasing_symptom_degree=False,
            dont_explore_detection_event_sets_with_size_above=9999,
            dont_explore_edges_with_degree_above=9999,
            canonicalize_circuit_errors=False,
        )
        
        if error_mechanisms is None:
            return 0
            
        distance = len(error_mechanisms)
        if distance == 0:
            return 0
        
        return distance
        
    except Exception as e:
        return -1


def print_trivial_syndrome_logical_faults(circuits: dict[str, stim.Circuit]) -> None:
    """Print single faults causing logical errors with no triggered detectors.

    Args:
        circuits: Mapping from circuit names to ``stim.Circuit`` objects.
    """
    print("\nSingle-fault logical errors with trivial syndrome:")
    for name, circuit in circuits.items():
        print(f"\n{name}:")
        try:
            faults = circuit.search_for_undetectable_logical_errors(
                dont_explore_edges_increasing_symptom_degree=False,
                dont_explore_detection_event_sets_with_size_above=0,
                dont_explore_edges_with_degree_above=1,
                canonicalize_circuit_errors=True,
            )
        except Exception as exc:  # pragma: no cover - Stim may not be installed
            print(f"  Error during search: {exc}")
            continue

        if not faults:
            print("  No logical faults found.")
            continue

        found = False
        for fault in faults:
            fault_str = str(fault)
            tokens = fault_str.split()
            dets = [t for t in tokens if t.startswith("D")]
            obs = [t for t in tokens if t.startswith("L")]
            if len(dets) == 0 and len(obs) > 0:
                print(f"  {fault_str}")
                found = True
        if not found:
            print("  None.")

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
        "Phenomenological": create_phenomenological_circuit(),
        "Code capacity": create_code_capacity_circuit(),
    }
    
    print("\nDistance Analysis:")
    for name, circuit in circuits.items():
        distance = compute_distance(circuit)
        print(f"  {name}: {distance}")
    
    # Generate diagrams
    import os
    diagrams_dir = os.path.join(os.path.dirname(__file__), "diagrams")
    os.makedirs(diagrams_dir, exist_ok=True)
    
    for name, circuit in circuits.items():
        filename = name.lower().replace(" ", "_").replace("(", "").replace(")", "").replace(",", "")
        diagram = circuit.diagram("timeline-svg")
        with open(os.path.join(diagrams_dir, f"{filename}.svg"), "w") as f:
            f.write(str(diagram))

    print_trivial_syndrome_logical_faults(circuits)

