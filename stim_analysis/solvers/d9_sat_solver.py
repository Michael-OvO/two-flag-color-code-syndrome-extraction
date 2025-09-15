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

# Import SAT solver
from pysat.examples.rc2 import RC2
from pysat.formula import WCNF


class D9SATSolver:
    """Efficient Distance 9 SAT solver for all flag combinations."""
    
    def __init__(self, error_rate: float = 0.001):
        self.error_rate = error_rate
        self.results = {}
        
    def solve_flag_combination(self, flag_positions: List[int]) -> int:
        """Solve SAT problem for a specific flag combination."""
        # Generate circuit with specific flag positions
        circuit = create_circuit_with_flag_positions_d9(flag_positions, self.error_rate)
        
        # Convert to SAT problem
        sat_problem = circuit.shortest_error_sat_problem(format='WDIMACS')
        
        # Solve using RC2
        return self._solve_with_rc2(sat_problem)
    
    def _solve_with_rc2(self, sat_problem_str: str) -> int:
        """Solve using RC2 MaxSAT solver with variable ID remapping to avoid overflow."""
        try:
            print(f"  [DEBUG] Input SAT problem length: {len(sat_problem_str) if sat_problem_str else 'None'}")
            
            # TEMPORARY: Skip remapping to test if original problem works
            print(f"  [DEBUG] TEMPORARILY SKIPPING REMAPPING - using original problem")
            remapped_problem = sat_problem_str
            
            # Parse and remap variable IDs to avoid C long overflow
            # print(f"  [DEBUG] About to call _remap_large_variables...")
            # remapped_problem = self._remap_large_variables(sat_problem_str)
            # print(f"  [DEBUG] _remap_large_variables returned successfully")
            
            print(f"  [DEBUG] Problem type: {type(remapped_problem)}")
            print(f"  [DEBUG] Problem length: {len(remapped_problem) if remapped_problem else 'None'}")
            
            # Safety check
            if remapped_problem is None:
                print(f"  [DEBUG] ERROR: Problem is None!")
                return -1
            
            # Debug: Show first few lines of the problem
            lines = remapped_problem.split('\n')[:3]
            print(f"  [DEBUG] SAT problem header: {lines[0] if lines else 'Empty'}")
            
            print(f"  [DEBUG] Creating WCNF object...")
            wcnf = WCNF(from_string=remapped_problem)
            
            # Debug: Check WCNF statistics
            print(f"  [DEBUG] WCNF: {len(wcnf.hard)} hard clauses, {len(wcnf.soft)} soft clauses")
            
            # Use context manager to avoid oracle/delete issues
            print(f"  [DEBUG] Creating RC2 solver...")
            with RC2(wcnf) as rc2:
                # Compute solution
                print(f"  [DEBUG] Calling RC2.compute()...")
                solution = rc2.compute()
                print(f"  [DEBUG] RC2.compute() returned: {solution is not None}")
                
                if solution:
                    # rc2.cost is the number of UNSATISFIED soft clauses
                    distance = rc2.cost
                    print(f"  [DEBUG] RC2 cost: {distance}")
                    return distance
                else:
                    print(f"  [DEBUG] No solution found by RC2")
                    return float('inf')
        
        except Exception as e:
            print(f"  [DEBUG] Exception in _solve_with_rc2: {e}")
            import traceback
            traceback.print_exc()
            return -1
    
    def _remap_large_variables(self, sat_problem_str: str) -> str:
        """Remap large variable IDs to smaller ones to avoid C long overflow."""
        lines = sat_problem_str.strip().split('\n')
        
        # Extract all variable IDs
        all_vars = set()
        clauses = []
        
        for line in lines:
            if line.strip() and not line.startswith('c'):
                if line.startswith('p wcnf'):
                    header = line
                    continue
                    
                parts = line.strip().split()
                if len(parts) > 1:
                    try:
                        weight = int(parts[0])
                        clause_vars = [int(x) for x in parts[1:] if int(x) != 0]
                        clauses.append((weight, clause_vars))
                        
                        # Collect absolute values of variables
                        for var in clause_vars:
                            all_vars.add(abs(var))
                    except ValueError:
                        continue
        
        # Create mapping from large IDs to small consecutive IDs
        var_mapping = {}
        new_var_id = 1
        
        for old_var in sorted(all_vars):
            # Only remap if variable ID is too large for C long
            if old_var > 2**30:  # Conservative limit
                var_mapping[old_var] = new_var_id
                new_var_id += 1
            else:
                var_mapping[old_var] = old_var
        
        # If no remapping needed, return original
        if not any(old_id != new_id for old_id, new_id in var_mapping.items()):
            return sat_problem_str
        
        # Rebuild the problem with remapped variables
        remapped_lines = []
        
        # Add header with new variable count
        max_new_var = max(var_mapping.values()) if var_mapping else 0
        num_clauses = len(clauses)
        top_weight = max((weight for weight, _ in clauses), default=1000000)
        
        remapped_lines.append(f"p wcnf {max_new_var} {num_clauses} {top_weight}")
        
        # Remap clauses
        for weight, clause_vars in clauses:
            remapped_clause = []
            for var in clause_vars:
                sign = 1 if var > 0 else -1
                abs_var = abs(var)
                new_var = var_mapping.get(abs_var, abs_var)
                remapped_clause.append(sign * new_var)
            
            # Format: weight var1 var2 ... 0
            clause_str = f"{weight} " + " ".join(map(str, remapped_clause)) + " 0"
            remapped_lines.append(clause_str)
        
    def verify_distance_calculation(self, flag_positions: List[int]) -> Dict[str, int]:
        """Verify distance calculation using multiple methods."""
        results = {}
        
        # Method 1: SAT solver approach
        sat_distance = self.solve_flag_combination(flag_positions)
        results['sat_solver'] = sat_distance
        
        # Method 2: Stim's built-in shortest_graphlike_error (for comparison)
        try:
            circuit = create_circuit_with_flag_positions_d9(flag_positions, self.error_rate)
            graphlike_error = circuit.shortest_graphlike_error()
            results['graphlike_error'] = len(graphlike_error)
        except Exception as e:
            results['graphlike_error'] = f"Error: {e}"
        
        # Method 3: Manual analysis of SAT problem structure
        try:
            circuit = create_circuit_with_flag_positions_d9(flag_positions, self.error_rate)
            sat_problem = circuit.shortest_error_sat_problem(format='WDIMACS')
            analysis = self._analyze_sat_problem_structure(sat_problem)
            results['sat_analysis'] = analysis
        except Exception as e:
            results['sat_analysis'] = f"Error: {e}"
        
        return results
    
    def _analyze_sat_problem_structure(self, sat_problem_str: str) -> Dict[str, int]:
        """Analyze the structure of the SAT problem to understand the encoding."""
        lines = sat_problem_str.strip().split('\n')
        
        analysis = {
            'total_clauses': 0,
            'hard_clauses': 0,
            'soft_clauses': 0,
            'max_weight': 0,
            'soft_clause_weights': []
        }
        
        for line in lines:
            if line.strip() and not line.startswith('c'):
                if line.startswith('p wcnf'):
                    # Header: p wcnf <vars> <clauses> <top_weight>
                    parts = line.split()
                    if len(parts) >= 4:
                        analysis['declared_vars'] = int(parts[2])
                        analysis['declared_clauses'] = int(parts[3])
                        if len(parts) >= 5:
                            analysis['top_weight'] = int(parts[4])
                    continue
                    
                parts = line.strip().split()
                if len(parts) > 1:
                    try:
                        weight = int(parts[0])
                        analysis['total_clauses'] += 1
                        
                        if weight >= analysis.get('top_weight', 1000000):
                            analysis['hard_clauses'] += 1
                        else:
                            analysis['soft_clauses'] += 1
                            analysis['soft_clause_weights'].append(weight)
                            analysis['max_weight'] = max(analysis['max_weight'], weight)
                    except ValueError:
                        continue
        
        # In Stim's encoding, each soft clause typically represents one error mechanism
        # The distance should be the minimum number of soft clauses to violate
        analysis['expected_distance_range'] = f"1-{analysis['soft_clauses']}"
        
    def test_distance_verification(self) -> None:
        """Test distance calculation with known examples."""
        print("\n" + "="*60)
        print("DISTANCE CALCULATION VERIFICATION")
        print("="*60)
        
        # Test with a simple flag combination
        test_flag_positions = [0, 1, 2, 3]  # Simple test case
        
        print(f"Testing flag positions: {test_flag_positions}")
        verification = self.verify_distance_calculation(test_flag_positions)
        
        for method, result in verification.items():
            print(f"\n{method.upper()} Result:")
            if isinstance(result, dict):
                for key, value in result.items():
                    print(f"  {key}: {value}")
            else:
                print(f"  Distance: {result}")
        
        # Verify consistency
        sat_distance = verification.get('sat_solver')
        graphlike_distance = verification.get('graphlike_error')
        
        if isinstance(sat_distance, int) and isinstance(graphlike_distance, int):
            if sat_distance == graphlike_distance:
                print(f"\n✓ VERIFICATION PASSED: Both methods agree on distance = {sat_distance}")
            else:
                print(f"\n⚠ VERIFICATION WARNING: SAT distance ({sat_distance}) != Graphlike distance ({graphlike_distance})")
                print("  This could be normal if the circuit has ungraphlike errors")
        else:
            print(f"\n? VERIFICATION INCOMPLETE: Could not compare methods")
            print(f"  SAT: {sat_distance}, Graphlike: {graphlike_distance}")

        return "\n".join(remapped_lines)
    
    def test_all_flag_combinations(self) -> Dict[Tuple[int, ...], int]:
        """Test SAT solver on all flag position combinations."""
        print("Testing SAT solver on all D9 flag combinations...")
        print("SAT Solver: RC2")
        
        start_time = time.time()
        total_combinations = 0
        successful = 0
        best_distance = 0
        best_configs = []
        
        # Generate all ways to choose 4 positions from 8 for weight-8 stabilizers
        for positions in itertools.combinations(range(8), 4):
            for flag1_pair in itertools.combinations(positions, 2):
                flag2_pair = [p for p in positions if p not in flag1_pair]
                flag_positions = list(flag1_pair) + flag2_pair
                
                total_combinations += 1
                distance = self.solve_flag_combination(flag_positions)
                
                if distance > 0:
                    successful += 1
                    self.results[tuple(flag_positions)] = distance
                    
                    if distance > best_distance:
                        best_distance = distance
                        best_configs = [flag_positions]
                    elif distance == best_distance:
                        best_configs.append(flag_positions)
                
                # Progress indicator
                if total_combinations % 100 == 0:
                    elapsed = time.time() - start_time
                    rate = total_combinations / elapsed if elapsed > 0 else 0
                    print(f"  Progress: {total_combinations} tested, {successful} successful, "
                          f"best: {best_distance}, rate: {rate:.1f}/s")
        
        elapsed = time.time() - start_time
        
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
            distance = self._solve_with_rc2(sat_problem)
            
            results[name] = distance
            print(f"  {name}: distance = {distance}")
        
        return results


def main():
    """Main execution for efficient D9 SAT solver analysis."""
    print("=" * 60)
    print("D9 QUANTUM ERROR CORRECTION: SAT SOLVER ANALYSIS")
    print("=" * 60)
    
    # Check pysat version
    try:
        import pysat
        print(f"pysat version: {pysat.__version__}")
    except AttributeError:
        print("pysat version: unknown")
    
    solver = D9SATSolver(error_rate=0.001)
    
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
            with open("d9_sat_best_configs.txt", "w") as f:
                f.write(f"Best D9 Flag Configurations (Distance {max_flag}):\n")
                for config in best_flag_configs:
                    f.write(f"Flag1: [D{config[0]}, D{config[1]}], Flag2: [D{config[2]}, D{config[3]}]\n")
            
            print(f"Best configurations saved to: d9_sat_best_configs.txt")
        else:
            print("No successful flag combinations found")


if __name__ == "__main__":
    main()