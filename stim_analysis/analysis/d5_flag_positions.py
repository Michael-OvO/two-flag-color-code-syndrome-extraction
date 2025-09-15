import stim
from typing import List, Dict, Tuple
import itertools
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from circuits.d5_circuits import *


def measure_weight8_stabilizer_flexible(
    circuit: stim.Circuit, 
    data_qubits: List[int], 
    ancilla: int, 
    flag1: int, 
    flag2: int,
    gate_error_rate: float, 
    measurement_error_rate: float,
    stabilizer_type: str = 'X',
    flag_positions: List[int] = [1, 5, 3, 7]  # [flag1_after_D1, flag1_after_D5, flag2_after_D3, flag2_after_D7]
) -> None:
    """
    Measure weight-8 stabilizer with flexible flag placement.
    flag_positions: [pos1, pos2, pos3, pos4] where flag1 appears after pos1,pos2 and flag2 after pos3,pos4
    """
    # Reset qubits
    reset_with_noise(circuit, ancilla, gate_error_rate)
    reset_with_noise(circuit, flag1, gate_error_rate)
    reset_with_noise(circuit, flag2, gate_error_rate)
    
    # Setup for X or Z stabilizer
    if stabilizer_type == 'X':
        hadamard_with_noise(circuit, ancilla, gate_error_rate)
    else:  # Z stabilizer
        hadamard_with_noise(circuit, flag1, gate_error_rate)
        hadamard_with_noise(circuit, flag2, gate_error_rate)
    
    # Apply CNOTs with flags at specified positions
    flag1_positions = set(flag_positions[:2])
    flag2_positions = set(flag_positions[2:])
    
    for i in range(8):
        # Data qubit CNOT
        cnot_with_noise(circuit, data_qubits[i], ancilla, gate_error_rate)
        
        # Check if we need to insert flags after this data qubit
        if i in flag1_positions:
            cnot_with_noise(circuit, flag1, ancilla, gate_error_rate)
        if i in flag2_positions:
            cnot_with_noise(circuit, flag2, ancilla, gate_error_rate)
    
    # Finish X or Z stabilizer
    if stabilizer_type == 'X':
        hadamard_with_noise(circuit, ancilla, gate_error_rate)
    else:  # Z stabilizer
        hadamard_with_noise(circuit, flag1, gate_error_rate)
        hadamard_with_noise(circuit, flag2, gate_error_rate)
    
    # Measure all qubits
    measure_with_noise(circuit, ancilla, measurement_error_rate)
    measure_with_noise(circuit, flag1, measurement_error_rate)
    measure_with_noise(circuit, flag2, measurement_error_rate)


def create_circuit_with_flag_positions(flag_positions: List[int], 
                                      error_rate: float = 0.001) -> stim.Circuit:
    """Create a D5 circuit with custom flag positions."""
    import circuits.d5_circuits as d5_circuits
    
    # Patch the function in the SOURCE module where it's actually used
    original_func = d5_circuits.measure_weight8_stabilizer_2flag
    
    def custom_measure(circuit, data_qubits, ancilla, flag1, flag2, 
                      gate_error_rate, measurement_error_rate, stabilizer_type):
        return measure_weight8_stabilizer_flexible(
            circuit, data_qubits, ancilla, flag1, flag2,
            gate_error_rate, measurement_error_rate, stabilizer_type,
            flag_positions=flag_positions
        )
    
    d5_circuits.measure_weight8_stabilizer_2flag = custom_measure
    
    try:
        circuit = create_d5_circuit_level_2flag(error_rate, measurement_error=True, initial_observable=False)
    finally:
        d5_circuits.measure_weight8_stabilizer_2flag = original_func
    
    return circuit

def test_all_flag_positions() -> Dict[Tuple[int, ...], int]:
    """Test all possible flag position combinations and find the best ones."""
    results = {}
    
    # Generate all ways to choose 4 positions from 8
    for positions in itertools.combinations(range(8), 4):
        # Try all ways to split these 4 positions between flag1 (2) and flag2 (2)
        for flag1_pair in itertools.combinations(positions, 2):
            flag2_pair = [p for p in positions if p not in flag1_pair]
            flag_positions = list(flag1_pair) + flag2_pair
            
            try:
                # Create and test circuit
                circuit = create_circuit_with_flag_positions(flag_positions)
                distance = compute_distance(circuit)
                results[tuple(flag_positions)] = distance
                # check for [6,7,3,4] and generate the circuit svg
                if flag_positions == [6,7,3,4]:
                    import os
                    os.makedirs("circuit_diagrams", exist_ok=True)
                    diagram = circuit.diagram("timeline-svg")
                    with open(f"circuit_diagrams/d5_2flag_permutation_{flag_positions}.svg", "w") as f:
                        f.write(str(diagram))
                print(f"Positions {flag_positions}: distance = {distance}")
                
            except Exception as e:
                print(f"Failed for positions {flag_positions}: {e}")
    
    # Find best results
    best_distance = max(results.values())
    best_configs = [pos for pos, dist in results.items() if dist == best_distance]
    
    print(f"\n=== RESULTS ===")
    print(f"Best distance: {best_distance}")
    print(f"Best configurations ({len(best_configs)} found):")
    for config in best_configs:
        print(f"  Flag1 after D{config[0]},D{config[1]} | Flag2 after D{config[2]},D{config[3]}")
    
    return results


if __name__ == "__main__":
    print("Testing all flag position combinations...\n")
    results = test_all_flag_positions()