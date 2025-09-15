#!/usr/bin/env python3

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from d5_flag_cnot_search import create_circuit_with_comprehensive_config
from circuits.base import compute_distance
from circuits.d5_circuits import D5_X_STABILIZERS


def test_configurations():
    # Ken's exact configuration:
    # - CNOT data order: [2, 5, 9, 13, 3, 6, 10, 14]
    #   which corresponds to index permutation [0, 2, 4, 6, 1, 3, 5, 7]
    #   over D5_X_STABILIZERS[7] = [2, 3, 5, 6, 9, 10, 13, 14]
    # - Flags around positions 0 and 1: gaps [0, 1] for flag1 and [1, 2] for flag2
    configurations = [
        ([0, 1, 1, 2], [0, 2, 4, 6, 1, 3, 5, 7])
    ]
    
    # Create output directory for circuits
    output_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "circuit_diagrams", "test_distance")
    os.makedirs(output_dir, exist_ok=True)
    
    for i, (flags, cnot) in enumerate(configurations):
        # Derived data sequence (verification of index permutation):
        derived_sequence = [D5_X_STABILIZERS[7][idx] for idx in cnot]
        print(f"derived_data_order={derived_sequence}")
        circuit = create_circuit_with_comprehensive_config(flags, cnot, 0.001)
        distance = compute_distance(circuit)
        print(f"flags={flags}, cnot={cnot}: distance={distance}")
        
        # Save circuit to file
        filename = f"{output_dir}/circuit_{i+1}_flags{flags}_cnot{cnot}.stim"
        with open(filename, "w") as f:
            f.write(str(circuit))
        print(f"  Saved to: {filename}")
        
        # Save circuit diagram
        diagram_file = f"{output_dir}/circuit_{i+1}_diagram.svg"
        diagram = circuit.diagram("timeline-svg")
        with open(diagram_file, "w") as f:
            f.write(str(diagram))
        print(f"  Diagram: {diagram_file}")
        print()


if __name__ == "__main__":
    test_configurations()