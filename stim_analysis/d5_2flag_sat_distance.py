#!/usr/bin/env python3
"""
Calculate the distance of a distance-5 2-flag circuit using SAT problem solving.

This script:
1. Creates a distance-5 [[488]] quantum error correction circuit with 2-flag protocol
2. Generates a maxSAT problem representing the circuit's distance
3. Solves the SAT problem to find the minimum number of errors (distance)
"""

import stim
from pysat.examples.rc2 import RC2
from pysat.formula import WCNF
import sys
import os

# Add parent directory to path to import the circuit generation module
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from stim_analysis.d5_2_flag_3_flag_exp import create_d5_circuit_level_2flag


def calculate_distance_via_sat(circuit: stim.Circuit) -> int:
    """
    Calculate the fault distance of a circuit using SAT solving.
    
    Args:
        circuit: A stim.Circuit object
        
    Returns:
        int: The fault distance of the circuit
    """
    # Generate the maxSAT problem in WDIMACS format
    sat_problem = circuit.shortest_error_sat_problem(format='WDIMACS')
    
    # Parse the SAT problem into a WCNF object
    wcnf = WCNF(from_string=sat_problem)
    
    # Solve the maxSAT problem using RC2 solver
    with RC2(wcnf) as rc2:
        solution = rc2.compute()
        if solution:
            distance = rc2.cost
            print(f"SAT solver found solution: {solution}")
            print(f"Number of active error mechanisms: {len([v for v in solution if v > 0])}")
            return distance
        else:
            print("No solution found (circuit has infinite distance)")
            return float('inf')


def main():
    """Main function to demonstrate distance calculation for different circuit configurations."""
    
    print("Distance-5 2-Flag Circuit Distance Calculation via SAT Solving")
    print("=" * 60)
    
    # Test different circuit configurations
    configurations = [
        ("No measurement error, no initial observable", False, False),
        ("No measurement error, with initial observable", False, True),
        ("With measurement error, no initial observable", True, False),
        ("With measurement error, with initial observable", True, True),
    ]
    
    for desc, meas_err, init_obs in configurations:
        print(f"\nConfiguration: {desc}")
        print("-" * 40)
        
        # Create the circuit
        circuit = create_d5_circuit_level_2flag(
            error_rate=0.001,
            measurement_error=meas_err,
            initial_observable=init_obs
        )
        
        # Print circuit statistics
        num_qubits = circuit.num_qubits
        num_measurements = circuit.num_measurements
        num_detectors = circuit.num_detectors
        num_observables = circuit.num_observables
        
        print(f"Circuit statistics:")
        print(f"  - Qubits: {num_qubits}")
        print(f"  - Measurements: {num_measurements}")
        print(f"  - Detectors: {num_detectors}")
        print(f"  - Observables: {num_observables}")
        
        # Calculate distance
        print(f"\nCalculating distance using SAT solver...")
        distance = calculate_distance_via_sat(circuit)
        print(f"Circuit distance: {distance}")
        
        # Save the SAT problem for analysis
        filename = f"d5_2flag_{desc.lower().replace(' ', '_').replace(',', '')}.wcnf"
        with open(filename, 'w') as f:
            f.write(circuit.shortest_error_sat_problem())
        print(f"SAT problem saved to: {filename}")
    
    # Also demonstrate with a single detailed example
    print("\n" + "=" * 60)
    print("Detailed analysis for standard configuration:")
    print("=" * 60)
    
    # Standard configuration: no measurement error, no initial observable
    circuit = create_d5_circuit_level_2flag(
        error_rate=0.001,
        measurement_error=False,
        initial_observable=False
    )
    
    # Get the SAT problem
    sat_problem = circuit.shortest_error_sat_problem()
    
    # Print first few lines of the SAT problem
    lines = sat_problem.strip().split('\n')
    print("\nFirst 10 lines of WDIMACS format:")
    for i, line in enumerate(lines[:10]):
        print(f"  {line}")
    if len(lines) > 10:
        print(f"  ... ({len(lines) - 10} more lines)")
    
    # Parse problem header
    header = lines[0].split()
    if header[0] == 'p' and header[1] == 'wcnf':
        num_vars = int(header[2])
        num_clauses = int(header[3])
        top_weight = int(header[4])
        print(f"\nSAT problem structure:")
        print(f"  - Variables: {num_vars}")
        print(f"  - Clauses: {num_clauses}")
        print(f"  - Top weight: {top_weight}")
    
    # Calculate and report distance
    distance = calculate_distance_via_sat(circuit)
    print(f"\nFinal distance: {distance}")


if __name__ == "__main__":
    main() 