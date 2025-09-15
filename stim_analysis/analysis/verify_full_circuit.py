#!/usr/bin/env python3

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from d5_flag_cnot_search_improved import create_circuit_with_comprehensive_config
from circuits.base import D5_STABILIZERS


def analyze_weight8_measurements(circuit):
    """Extract and analyze weight-8 stabilizer measurements from circuit."""
    
    weight8_data = D5_STABILIZERS[7]  # [2, 3, 5, 6, 9, 10, 13, 14]
    print(f"Weight-8 data qubits: {weight8_data}")
    print()
    
    # Track measurements
    measurement_count = 0
    in_weight8 = False
    current_cnots = []
    
    for instruction in circuit:
        if instruction.name == "CX":
            targets = instruction.targets_copy()
            for j in range(0, len(targets), 2):
                if j+1 < len(targets):
                    control = targets[j].value
                    target = targets[j+1].value
                    
                    # Check if this is the weight-8 stabilizer (ancilla 24)
                    if target == 24 and control in weight8_data:
                        if not in_weight8:
                            measurement_count += 1
                            print(f"Weight-8 measurement #{measurement_count} (ancilla 24):")
                            in_weight8 = True
                        print(f"  CNOT({control}, {target})")
                    elif in_weight8 and control in [25, 26, 27, 28, 29, 30, 31, 32, 33, 34]:
                        # Flag qubit
                        print(f"  FLAG CNOT({control}, {target})")
                    elif in_weight8 and control not in weight8_data:
                        in_weight8 = False
        elif instruction.name == "M" and in_weight8:
            in_weight8 = False
            print()


def main():
    # Test configuration
    flag_positions = [0, 1, 2, 3]
    cnot_ordering = [0, 2, 4, 6, 1, 3, 5, 7]
    
    print("ANALYZING FULL CIRCUIT")
    print("="*60)
    print(f"Configuration: flags={flag_positions}, cnot={cnot_ordering}")
    print()
    
    # Create full circuit
    circuit = create_circuit_with_comprehensive_config(flag_positions, cnot_ordering, 0.001)
    
    # Analyze weight-8 measurements
    analyze_weight8_measurements(circuit)
    
    # Count total CNOTs involving weight-8 qubits
    weight8_cnots = 0
    for instruction in circuit:
        if instruction.name == "CX":
            targets = instruction.targets_copy()
            for j in range(0, len(targets), 2):
                if j+1 < len(targets):
                    control = targets[j].value
                    if control in D5_STABILIZERS[7]:
                        weight8_cnots += 1
    
    print(f"Total CNOTs involving weight-8 data qubits: {weight8_cnots}")
    print(f"Expected: 48 (8 data × 6 measurements)")


if __name__ == "__main__":
    main()