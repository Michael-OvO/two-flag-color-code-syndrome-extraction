#!/usr/bin/env python3
"""
Generate SAT problems for distance-5 2-flag circuits.

This script:
1. Creates a distance-5 [[488]] quantum error correction circuit with 2-flag protocol
2. Generates a maxSAT problem representing the circuit's distance
3. Saves the SAT problem in WDIMACS format for external solvers
"""

import stim
import sys
import os

# Add parent directory to path to import the circuit generation module
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from stim_analysis.d5_2_flag_3_flag_exp import create_d5_circuit_level_2flag


def main():
    """Generate and save SAT problem for distance-5 2-flag circuit."""
    
    print("Distance-5 2-Flag Circuit SAT Problem Generation")
    print("=" * 60)
    
    # Create the standard configuration: no measurement error, no initial observable
    print("\nGenerating circuit with standard configuration...")
    print("Configuration: No measurement error, no initial observable")
    
    circuit = create_d5_circuit_level_2flag(
        error_rate=0.001,
        measurement_error=False,
        initial_observable=False
    )
    
    # Print circuit statistics
    print(f"\nCircuit statistics:")
    print(f"  - Qubits: {circuit.num_qubits}")
    print(f"  - Measurements: {circuit.num_measurements}")
    print(f"  - Detectors: {circuit.num_detectors}")
    print(f"  - Observables: {circuit.num_observables}")
    
    # Generate the SAT problem
    print(f"\nGenerating SAT problem...")
    sat_problem = circuit.shortest_error_sat_problem(format='WDIMACS')
    
    # Parse and display SAT problem information
    lines = sat_problem.strip().split('\n')
    header = lines[0].split()
    if header[0] == 'p' and header[1] == 'wcnf':
        num_vars = int(header[2])
        num_clauses = int(header[3])
        top_weight = int(header[4])
        print(f"\nSAT problem structure:")
        print(f"  - Variables: {num_vars}")
        print(f"  - Clauses: {num_clauses}")
        print(f"  - Top weight: {top_weight}")
    
    # Create sat_problems directory if it doesn't exist
    sat_dir = os.path.join(os.path.dirname(__file__), "sat_problems")
    os.makedirs(sat_dir, exist_ok=True)
    
    # Save the SAT problem
    filename = os.path.join(sat_dir, "D5_2flag_standard.wcnf")
    with open(filename, 'w') as f:
        f.write(sat_problem)
    print(f"\nSAT problem saved to: {filename}")
    
    # Show first few lines of the file
    print("\nFirst 10 lines of WDIMACS format:")
    for i, line in enumerate(lines[:10]):
        print(f"  {line}")
    if len(lines) > 10:
        print(f"  ... ({len(lines) - 10} more lines)")
    
    print("\nTo solve this problem, you can use external SAT solvers like:")
    print("  - CASHWMaxSAT-CorePlus")
    print("  - Open-WBO")
    print("  - MaxHS")
    print("\nExample command:")
    print(f"  ./solver -bm -m {filename}")


if __name__ == "__main__":
    main() 