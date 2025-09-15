#!/usr/bin/env python3
"""
Ken's Exact Implementation
=========================

Implement Ken's counterexample with his specific requirements:
1. Ordering where last 4 qubits are 3, 6, 10, 14
2. Flags around data qubit 2 and around qubit 5
3. Leave 3, 6, 10, 14 unflagged

This means the ordering should be: [2, 5, 9, 13, 3, 6, 10, 14]
"""

import stim
from typing import List
import sys
import os
sys.path.append(os.path.dirname(__file__))

from circuits.base import (
    compute_distance, 
    print_trivial_syndrome_logical_faults,
    reset_with_noise,
    hadamard_with_noise,
    cnot_with_noise,
    measure_with_noise
)

# Distance 5 code configuration
D5_DATA_QUBITS = list(range(17))           # Data qubits: 0-16
D5_ANCILLA_QUBITS = list(range(17, 25))    # Ancilla qubits: 17-24 (8 stabilizers)
D5_FLAG_QUBITS = list(range(25, 35))       # Flag qubits: 25-34 (10 flags total)

# Standard stabilizer groups
D5_STABILIZERS = [
    [0, 1, 2, 3],           # Stabilizer 1 (weight 4)
    [0, 2, 4, 5],           # Stabilizer 2 (weight 4) 
    [4, 5, 8, 9],           # Stabilizer 3 (weight 4)
    [8, 9, 12, 13],         # Stabilizer 4 (weight 4)
    [7, 11, 15, 16],        # Stabilizer 5 (weight 4)
    [6, 7, 10, 11],         # Stabilizer 6 (weight 4)
    [10, 11, 14, 15],       # Stabilizer 7 (weight 4)
    [2, 3, 5, 6, 9, 10, 13, 14],  # Stabilizer 8 (weight 8) - Ken's target
]

D5_X_STABILIZERS = D5_STABILIZERS
D5_Z_STABILIZERS = D5_STABILIZERS
D5_LOGICAL_X_QUBITS = [0, 1, 4, 8, 12]
D5_LOGICAL_Z_QUBITS = [0, 1, 4, 8, 12]


def measure_weight4_stabilizer_single_flag(
    circuit: stim.Circuit, 
    data_qubits: List[int], 
    ancilla: int, 
    flag: int,
    gate_error_rate: float, 
    measurement_error_rate: float,
    stabilizer_type: str = 'X'
) -> None:
    """Standard weight-4 stabilizer measurement with single flag."""
    assert len(data_qubits) == 4, f"Expected 4 data qubits, got {len(data_qubits)}"
    
    reset_with_noise(circuit, ancilla, gate_error_rate)
    reset_with_noise(circuit, flag, gate_error_rate)
    
    if stabilizer_type == 'X':
        hadamard_with_noise(circuit, ancilla, gate_error_rate)
        
        cnot_with_noise(circuit, ancilla, data_qubits[0], gate_error_rate)
        cnot_with_noise(circuit, ancilla, flag, gate_error_rate)
        cnot_with_noise(circuit, ancilla, data_qubits[1], gate_error_rate)
        cnot_with_noise(circuit, ancilla, data_qubits[2], gate_error_rate)
        cnot_with_noise(circuit, ancilla, flag, gate_error_rate)
        cnot_with_noise(circuit, ancilla, data_qubits[3], gate_error_rate)
        
        hadamard_with_noise(circuit, ancilla, gate_error_rate)
    else:  # Z stabilizer
        hadamard_with_noise(circuit, flag, gate_error_rate)
        
        cnot_with_noise(circuit, data_qubits[0], ancilla, gate_error_rate)
        cnot_with_noise(circuit, flag, ancilla, gate_error_rate)
        cnot_with_noise(circuit, data_qubits[1], ancilla, gate_error_rate)
        cnot_with_noise(circuit, data_qubits[2], ancilla, gate_error_rate)
        cnot_with_noise(circuit, flag, ancilla, gate_error_rate)
        cnot_with_noise(circuit, data_qubits[3], ancilla, gate_error_rate)
        
        hadamard_with_noise(circuit, flag, gate_error_rate)
    
    measure_with_noise(circuit, ancilla, measurement_error_rate)
    measure_with_noise(circuit, flag, measurement_error_rate)


def measure_weight8_ken_exact_ordering(
    circuit: stim.Circuit, 
    ancilla: int, 
    flag1: int, 
    flag2: int,
    gate_error_rate: float, 
    measurement_error_rate: float,
    stabilizer_type: str = 'X'
) -> None:
    """
    Measure weight-8 stabilizer with Ken's EXACT ordering and flag placement.
    
    Ken's requirements:
    1. Ordering where last 4 qubits are 3, 6, 10, 14
    2. Flags around data qubit 2 and around qubit 5
    3. Leave 3, 6, 10, 14 unflagged
    
    This gives us the ordering: [2, 5, 9, 13, 3, 6, 10, 14]
    - Position 0: qubit 2 (flag around this)
    - Position 1: qubit 5 (flag around this)
    - Position 2: qubit 9 (no flag)
    - Position 3: qubit 13 (no flag)
    - Position 4: qubit 3 (no flag - last 4 start here)
    - Position 5: qubit 6 (no flag)
    - Position 6: qubit 10 (no flag)
    - Position 7: qubit 14 (no flag)
    """
    
    # Ken's exact ordering
    ken_ordering = [2, 5, 9, 13, 3, 6, 10, 14]
    
    print(f"    Ken's exact ordering: {ken_ordering}")
    print(f"    Last 4 qubits: {ken_ordering[4:]} (should be [3, 6, 10, 14])")
    
    reset_with_noise(circuit, ancilla, gate_error_rate)
    reset_with_noise(circuit, flag1, gate_error_rate)
    reset_with_noise(circuit, flag2, gate_error_rate)
    
    if stabilizer_type == 'X':
        hadamard_with_noise(circuit, ancilla, gate_error_rate)
        
        # Ken's sequence with flags "around" positions 0 and 1
        # Position 0: qubit 2 with flags around it
        cnot_with_noise(circuit, ancilla, flag1, gate_error_rate)      # flag1 before qubit 2
        cnot_with_noise(circuit, ancilla, ken_ordering[0], gate_error_rate)  # qubit 2
        cnot_with_noise(circuit, ancilla, flag1, gate_error_rate)      # flag1 after qubit 2
        
        # Position 1: qubit 5 with flags around it  
        cnot_with_noise(circuit, ancilla, flag2, gate_error_rate)      # flag2 before qubit 5
        cnot_with_noise(circuit, ancilla, ken_ordering[1], gate_error_rate)  # qubit 5
        cnot_with_noise(circuit, ancilla, flag2, gate_error_rate)      # flag2 after qubit 5
        
        # Positions 2-7: no flags (Ken's requirement)
        for i in range(2, 8):
            cnot_with_noise(circuit, ancilla, ken_ordering[i], gate_error_rate)
            
        hadamard_with_noise(circuit, ancilla, gate_error_rate)
        
    else:  # Z stabilizer
        hadamard_with_noise(circuit, flag1, gate_error_rate)
        hadamard_with_noise(circuit, flag2, gate_error_rate)
        
        # Ken's sequence with flags "around" positions 0 and 1
        # Position 0: qubit 2 with flags around it
        cnot_with_noise(circuit, flag1, ancilla, gate_error_rate)      # flag1 before qubit 2
        cnot_with_noise(circuit, ken_ordering[0], ancilla, gate_error_rate)  # qubit 2
        cnot_with_noise(circuit, flag1, ancilla, gate_error_rate)      # flag1 after qubit 2
        
        # Position 1: qubit 5 with flags around it
        cnot_with_noise(circuit, flag2, ancilla, gate_error_rate)      # flag2 before qubit 5
        cnot_with_noise(circuit, ken_ordering[1], ancilla, gate_error_rate)  # qubit 5
        cnot_with_noise(circuit, flag2, ancilla, gate_error_rate)      # flag2 after qubit 5
        
        # Positions 2-7: no flags (Ken's requirement)
        for i in range(2, 8):
            cnot_with_noise(circuit, ken_ordering[i], ancilla, gate_error_rate)
            
        hadamard_with_noise(circuit, flag1, gate_error_rate)
        hadamard_with_noise(circuit, flag2, gate_error_rate)
    
    # Measurements: always ancilla first, then flags
    measure_with_noise(circuit, ancilla, measurement_error_rate)
    measure_with_noise(circuit, flag1, measurement_error_rate)
    measure_with_noise(circuit, flag2, measurement_error_rate)


def create_ken_exact_circuit(
    error_rate: float = 0.001, 
    measurement_error: bool = True, 
    initial_observable: bool = False
) -> stim.Circuit:
    """Create Ken's exact counterexample circuit."""
    
    circuit = stim.Circuit()
    measurement_error_rate = error_rate if measurement_error else 0.0
    
    print(f"Creating Ken's exact counterexample circuit:")
    print(f"Weight-8 ordering: [2, 5, 9, 13, 3, 6, 10, 14]")
    print(f"Last 4 qubits: [3, 6, 10, 14]")
    print(f"Flags around qubits 2 and 5")
    print(f"NO flags around qubits 3, 6, 10, 14")
    
    # Initialize data qubits
    for qubit in D5_DATA_QUBITS:
        reset_with_noise(circuit, qubit, 0.0)
    circuit.append("TICK")
    
    # First round (no noise)
    for i in range(7):
        ancilla = D5_ANCILLA_QUBITS[i]
        flag = D5_FLAG_QUBITS[i]
        x_qubits = D5_X_STABILIZERS[i]
        measure_weight4_stabilizer_single_flag(circuit, x_qubits, ancilla, flag, 0.0, 0.0, 'X')
    
    # Ken's special weight-8 stabilizer
    weight8_ancilla = D5_ANCILLA_QUBITS[7]
    weight8_flags = D5_FLAG_QUBITS[7:9]  # 2 flags
    measure_weight8_ken_exact_ordering(circuit, weight8_ancilla, 
                                     weight8_flags[0], weight8_flags[1], 
                                     0.0, 0.0, 'X')
    
    for i in range(7):
        ancilla = D5_ANCILLA_QUBITS[i]
        flag = D5_FLAG_QUBITS[i]
        z_qubits = D5_Z_STABILIZERS[i]
        measure_weight4_stabilizer_single_flag(circuit, z_qubits, ancilla, flag, 0.0, 0.0, 'Z')
    
    measure_weight8_ken_exact_ordering(circuit, weight8_ancilla,
                                     weight8_flags[0], weight8_flags[1], 
                                     0.0, 0.0, 'Z')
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
        measure_weight4_stabilizer_single_flag(circuit, x_qubits, ancilla, flag, 
                                             error_rate, measurement_error_rate, 'X')
    
    measure_weight8_ken_exact_ordering(circuit, weight8_ancilla,
                                     weight8_flags[0], weight8_flags[1], 
                                     error_rate, measurement_error_rate, 'X')
    
    for i in range(7):
        ancilla = D5_ANCILLA_QUBITS[i]
        flag = D5_FLAG_QUBITS[i]
        z_qubits = D5_Z_STABILIZERS[i]
        measure_weight4_stabilizer_single_flag(circuit, z_qubits, ancilla, flag, 
                                             error_rate, measurement_error_rate, 'Z')
    
    measure_weight8_ken_exact_ordering(circuit, weight8_ancilla,
                                     weight8_flags[0], weight8_flags[1], 
                                     error_rate, measurement_error_rate, 'Z')
    
    # Add detectors
    # Total: 7×2 + 1×3 = 17 for X, 17 for Z = 34 total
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
        measure_weight4_stabilizer_single_flag(circuit, x_qubits, ancilla, flag, 0.0, 0.0, 'X')
    
    measure_weight8_ken_exact_ordering(circuit, weight8_ancilla,
                                     weight8_flags[0], weight8_flags[1], 
                                     0.0, 0.0, 'X')
    
    for i in range(7):
        ancilla = D5_ANCILLA_QUBITS[i]
        flag = D5_FLAG_QUBITS[i]
        z_qubits = D5_Z_STABILIZERS[i]
        measure_weight4_stabilizer_single_flag(circuit, z_qubits, ancilla, flag, 0.0, 0.0, 'Z')
    
    measure_weight8_ken_exact_ordering(circuit, weight8_ancilla,
                                     weight8_flags[0], weight8_flags[1], 
                                     0.0, 0.0, 'Z')
    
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


def test_ken_exact_implementation():
    """Test Ken's exact implementation."""
    
    print("KEN'S EXACT COUNTEREXAMPLE IMPLEMENTATION")
    print("=" * 50)
    
    try:
        # Create Ken's exact circuit
        print(f"\n1. Creating Ken's exact circuit...")
        ken_circuit = create_ken_exact_circuit(error_rate=0.001)
        
        print(f"Circuit created")
        print(f"Total qubits: {ken_circuit.num_qubits}")
        print(f"Detectors: {ken_circuit.num_detectors}")
        print(f"Observables: {ken_circuit.num_observables}")
        
        # Compute distance
        print(f"\n2. Computing distance...")
        distance = compute_distance(ken_circuit)
        print(f"Distance: {distance}")
        
        if distance <= 2:
            print(f"Distance ≤ 2 detected")
        elif distance == 5:
            print(f"Distance = 5")
        elif distance == -1:
            print(f"Distance calculation failed")
        else:
            print(f"Distance: {distance}")
        
        # Print circuit operations
        print(f"\n3. Weight-8 Stabilizer Operations:")
        print("-" * 40)
        
        operations = list(ken_circuit.flattened())
        for i, op in enumerate(operations):
            if hasattr(op, 'targets_copy'):
                targets = [t.qubit_value for t in op.targets_copy() if hasattr(t, 'qubit_value')]
                if len(targets) == 2:  # CNOT
                    control, target = targets
                    # Look for weight-8 operations (ancilla 24 is weight-8)
                    if control == 24 or target == 24:
                        print(f"{i:3d}: {op}")
        
        # Error analysis
        print(f"\n4. Error analysis...")
        circuits = {"Ken's Exact Implementation": ken_circuit}
        print_trivial_syndrome_logical_faults(circuits)
        
        # Generate diagram
        print(f"\n5. Generating circuit diagram...")
        try:
            import os
            output_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "circuit_diagrams", "ken_exact_implementation")
            os.makedirs(output_dir, exist_ok=True)
            diagram = ken_circuit.diagram("timeline-svg")
            filepath = os.path.join(output_dir, "ken_exact_implementation.svg")
            with open(filepath, "w") as f:
                f.write(str(diagram))
            print(f"Saved to: {filepath}")
        except Exception as e:
            print(f"Failed to generate diagram: {e}")
            
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
    
    print(f"\n" + "=" * 50)


if __name__ == "__main__":
    test_ken_exact_implementation()