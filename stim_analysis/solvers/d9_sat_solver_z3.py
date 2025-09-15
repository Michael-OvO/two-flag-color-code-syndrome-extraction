import stim
import time
import itertools
from typing import List, Dict, Tuple
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from circuits.d9_circuits import (
    create_d9_circuit_level_2flag,
    create_circuit_with_flag_positions_d9,
    D9_DATA_QUBITS, D9_ANCILLA_QUBITS, D9_FLAG_QUBITS, D9_STABILIZERS
)

# Import Z3 solver
import z3


class D9SATSolverZ3:
    """Efficient Distance 9 SAT solver using Z3 for all flag combinations."""
    
    def __init__(self, error_rate: float = 0.001):
        self.error_rate = error_rate
        self.results = {}
        
    def solve_flag_combination(self, flag_positions: List[int]) -> int:
        """Solve SAT problem for a specific flag combination."""
        # Generate circuit with specific flag positions
        circuit = create_circuit_with_flag_positions_d9(flag_positions, self.error_rate)
        
        # Convert to SAT problem
        sat_problem = circuit.shortest_error_sat_problem(format='WDIMACS')
        
        # Solve using Z3
        return self._solve_with_z3(sat_problem)
    
    def _solve_with_z3(self, sat_problem_str: str) -> int:
        """Solve using Z3 optimizer for MaxSAT problems."""
        try:
            print(f"  [DEBUG] Input SAT problem length: {len(sat_problem_str) if sat_problem_str else 'None'}")
            
            # Parse WCNF format
            lines = sat_problem_str.strip().split('\n')
            
            # Find header line
            header_line = None
            clauses = []
            
            for line in lines:
                line = line.strip()
                if not line or line.startswith('c'):
                    continue
                    
                if line.startswith('p wcnf'):
                    header_line = line
                    parts = line.split()
                    num_vars = int(parts[2])
                    num_clauses = int(parts[3])
                    if len(parts) > 4:
                        top_weight = int(parts[4])
                    else:
                        # If top weight not specified, use a large value
                        top_weight = 1000000
                    print(f"  [DEBUG] WCNF header: {num_vars} vars, {num_clauses} clauses, top weight: {top_weight}")
                    continue
                
                # Parse clauses
                parts = line.split()
                if len(parts) >= 2:
                    weight = int(parts[0])
                    literals = [int(x) for x in parts[1:] if x != '0']
                    clauses.append((weight, literals))
            
            print(f"  [DEBUG] Parsed {len(clauses)} clauses")
            
            # Create Z3 optimizer
            optimizer = z3.Optimize()
            
            # Create Z3 variables (1-indexed to match DIMACS format)
            z3_vars = {}
            for i in range(1, num_vars + 1):
                z3_vars[i] = z3.Bool(f'v{i}')
            
            # Add clauses to optimizer
            hard_clauses = 0
            soft_clauses = 0
            
            for weight, literals in clauses:
                # Create clause
                clause_terms = []
                for lit in literals:
                    var_idx = abs(lit)
                    if var_idx in z3_vars:
                        if lit > 0:
                            clause_terms.append(z3_vars[var_idx])
                        else:
                            clause_terms.append(z3.Not(z3_vars[var_idx]))
                
                if not clause_terms:
                    continue
                
                clause = z3.Or(*clause_terms) if len(clause_terms) > 1 else clause_terms[0]
                
                # Check if it's a hard or soft clause
                if weight >= top_weight:
                    # Hard clause - must be satisfied
                    optimizer.add(clause)
                    hard_clauses += 1
                else:
                    # Soft clause - try to satisfy, minimize violations
                    optimizer.add_soft(clause, weight)
                    soft_clauses += 1
            
            print(f"  [DEBUG] Added {hard_clauses} hard clauses and {soft_clauses} soft clauses to Z3")
            
            # Solve
            print(f"  [DEBUG] Starting Z3 optimization...")
            result = optimizer.check()
            print(f"  [DEBUG] Z3 result: {result}")
            
            if result == z3.sat:
                # Get the model
                model = optimizer.model()
                
                # Count unsatisfied soft clauses
                unsatisfied_weight = 0
                for obj in optimizer.objectives():
                    # Z3's objective value represents the sum of weights of unsatisfied soft clauses
                    obj_value = obj.value()
                    if obj_value.is_int():
                        unsatisfied_weight = obj_value.as_long()
                        break
                
                # In Stim's encoding, the distance is typically the minimum number of errors
                # This corresponds to the minimum weight of unsatisfied soft clauses
                # Each soft clause typically has weight 1
                distance = unsatisfied_weight
                
                print(f"  [DEBUG] Z3 found solution with unsatisfied weight: {unsatisfied_weight}")
                print(f"  [DEBUG] Computed distance: {distance}")
                
                return distance
            else:
                print(f"  [DEBUG] Z3 found no solution (UNSAT)")
                return float('inf')
        
        except Exception as e:
            print(f"  [DEBUG] Exception in _solve_with_z3: {e}")
            import traceback
            traceback.print_exc()
            return -1
    
    def test_all_flag_combinations(self) -> Dict[Tuple[int, int, int, int], int]:
        """Test all possible flag combinations efficiently."""
        print("\nTesting all flag combinations with SAT solver...")
        
        # Generate all combinations of 2 flags from 8 data qubits
        all_combinations = list(itertools.combinations(range(8), 4))
        total_combinations = len(all_combinations)
        
        print(f"Total combinations to test: {total_combinations}")
        
        # Track progress
        start_time = time.time()
        successful = 0
        best_distance = 0
        best_configs = []
        
        # Test each combination
        for i, (d1, d2, d3, d4) in enumerate(all_combinations):
            flag_positions = [d1, d2, d3, d4]
            
            # Progress update every 10 combinations
            if i % 10 == 0:
                elapsed = time.time() - start_time
                rate = (i + 1) / elapsed if elapsed > 0 else 0
                print(f"  Progress: {i+1}/{total_combinations} tested, "
                      f"{successful} successful, best: {best_distance}, "
                      f"rate: {rate:.1f}/s", end='\r')
            
            # Solve
            distance = self.solve_flag_combination(flag_positions)
            
            if distance > 0 and distance != float('inf'):
                successful += 1
                self.results[tuple(flag_positions)] = distance
                
                if distance > best_distance:
                    best_distance = distance
                    best_configs = [tuple(flag_positions)]
                elif distance == best_distance:
                    best_configs.append(tuple(flag_positions))
        
        # Final results
        elapsed = time.time() - start_time
        print()  # New line after progress
        
        # Results summary
        print(f"\nResults Summary:")
        print(f"  Total combinations: {total_combinations}")
        print(f"  Successful: {successful}")
        print(f"  Best distance: {best_distance}")
        print(f"  Best configs: {len(best_configs)}")
        print(f"  Time: {elapsed:.1f}s")
        print(f"  Rate: {total_combinations/elapsed:.1f} combinations/second" if elapsed > 0 else "Rate: N/A")
        
        # Show top configurations
        if best_configs:
            print(f"\nTop {min(5, len(best_configs))} configurations (distance {best_distance}):")
            for i, config in enumerate(best_configs[:5]):
                print(f"  {i+1}. Flag1: [D{config[0]}, D{config[1]}], Flag2: [D{config[2]}, D{config[3]}]")
        
        return self.results
    
    def test_standard_configs(self) -> Dict[str, int]:
        """Test standard circuit configurations."""
        print("\nTesting standard D9 configurations...")
        
        configs = {
            "standard": (False, False),
            "with_init_obs": (True, False),
            "with_meas_err": (False, True), 
            "full_noise": (True, True)
        }
        
        results = {}
        for name, (init_obs, meas_err) in configs.items():
            circuit = create_d9_circuit_level_2flag(
                error_rate=self.error_rate,
                measurement_error=meas_err,
                initial_observable=init_obs
            )
            sat_problem = circuit.shortest_error_sat_problem(format='WDIMACS')
            distance = self._solve_with_z3(sat_problem)
            
            results[name] = distance
            print(f"  {name}: distance = {distance}")
        
        return results


def main():
    """Main execution for efficient D9 SAT solver analysis using Z3."""
    print("=" * 60)
    print("D9 QUANTUM ERROR CORRECTION: Z3 SAT SOLVER ANALYSIS")
    print("=" * 60)
    
    # Check Z3 version
    print(f"Z3 version: {z3.get_version_string()}")
    
    solver = D9SATSolverZ3(error_rate=0.001)
    
    # Test standard configurations
    standard_results = solver.test_standard_configs()
    
    # Test all flag combinations
    flag_results = solver.test_all_flag_combinations()
    
    # Final summary
    print(f"\n{'='*60}")
    print("FINAL SUMMARY")
    print(f"{'='*60}")
    
    if standard_results:
        valid_standard = {k: v for k, v in standard_results.items() if v > 0}
        if valid_standard:
            max_standard = max(valid_standard.values())
            print(f"Best standard config distance: {max_standard}")
        else:
            print("No successful standard configurations")
    
    if flag_results:
        successful_flags = {k: v for k, v in flag_results.items() if v > 0}
        if successful_flags:
            max_flag = max(successful_flags.values())
            best_flag_configs = [k for k, v in successful_flags.items() if v == max_flag]
            print(f"Best flag combination distance: {max_flag}")
            print(f"Number of optimal flag configs: {len(best_flag_configs)}")
            
            # Save best configurations to file
            with open("d9_sat_best_configs_z3.txt", "w") as f:
                f.write(f"Best D9 Flag Configurations (Distance {max_flag}) - Z3 Solver:\n")
                for config in best_flag_configs:
                    f.write(f"Flag1: [D{config[0]}, D{config[1]}], Flag2: [D{config[2]}, D{config[3]}]\n")
            
            print(f"Best configurations saved to: d9_sat_best_configs_z3.txt")
        else:
            print("No successful flag combinations found")


if __name__ == "__main__":
    main() 