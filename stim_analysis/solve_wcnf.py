#!/usr/bin/env python3
"""
Solve WCNF files using available Python SAT solvers.
"""

import sys
import time
import argparse
from pathlib import Path

# Try to import available solvers
solvers_available = []

try:
    from pysat.examples.rc2 import RC2
    from pysat.formula import WCNF
    solvers_available.append("pysat")
    print("✓ pysat available")
except ImportError:
    print("✗ pysat not available")

try:
    import z3
    solvers_available.append("z3")
    print("✓ z3 available")
except ImportError:
    print("✗ z3 not available")


def solve_with_pysat(wcnf_file):
    """Solve WCNF using pysat's RC2 MaxSAT solver."""
    print(f"\nSolving with pysat RC2...")
    
    try:
        # Load WCNF file
        wcnf = WCNF(from_file=wcnf_file)
        print(f"Loaded WCNF: {wcnf.nv} variables, {len(wcnf.hard)} hard clauses, {len(wcnf.soft)} soft clauses")
        
        # Create solver and solve
        start_time = time.time()
        with RC2(wcnf) as rc2:
            solution = rc2.compute()
            solve_time = time.time() - start_time
            
            if solution:
                # rc2.cost is the sum of weights of unsatisfied soft clauses
                cost = rc2.cost
                print(f"Solution found!")
                print(f"  Optimal cost (sum of unsatisfied soft clause weights): {cost}")
                print(f"  Solve time: {solve_time:.2f} seconds")
                
                # For quantum error correction, this typically represents the distance
                print(f"  Quantum code distance: {cost}")
                
                return cost, solution
            else:
                print("No solution found (UNSAT)")
                return None, None
                
    except Exception as e:
        print(f"Error solving with pysat: {e}")
        import traceback
        traceback.print_exc()
        return None, None


def solve_with_z3(wcnf_file):
    """Solve WCNF using Z3 optimizer."""
    print(f"\nSolving with Z3...")
    
    try:
        # Parse WCNF file
        with open(wcnf_file, 'r') as f:
            lines = f.readlines()
        
        # Find header
        num_vars = 0
        num_clauses = 0
        top_weight = 0
        clauses = []
        
        for line in lines:
            line = line.strip()
            if not line or line.startswith('c'):
                continue
                
            if line.startswith('p wcnf'):
                parts = line.split()
                num_vars = int(parts[2])
                num_clauses = int(parts[3])
                if len(parts) > 4:
                    top_weight = int(parts[4])
                else:
                    top_weight = 1000000  # Default large value
                print(f"WCNF header: {num_vars} vars, {num_clauses} clauses, top weight: {top_weight}")
                continue
            
            # Parse clause
            parts = line.split()
            if len(parts) >= 2:
                try:
                    weight = int(parts[0])
                    literals = []
                    for x in parts[1:]:
                        # Remove any trailing 'c' from numbers like '0c'
                        x = x.rstrip('c')
                        if x and x != '0':
                            try:
                                literals.append(int(x))
                            except ValueError:
                                continue
                    clauses.append((weight, literals))
                except ValueError:
                    continue
        
        print(f"Parsed {len(clauses)} clauses")
        
        # Create Z3 optimizer
        optimizer = z3.Optimize()
        
        # Create variables
        z3_vars = {}
        for i in range(1, num_vars + 1):
            z3_vars[i] = z3.Bool(f'v{i}')
        
        # Add clauses
        hard_clauses = 0
        soft_clauses = 0
        
        start_time = time.time()
        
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
            
            # Add as hard or soft constraint
            if weight >= top_weight:
                optimizer.add(clause)
                hard_clauses += 1
            else:
                optimizer.add_soft(clause, weight)
                soft_clauses += 1
        
        print(f"Added {hard_clauses} hard clauses and {soft_clauses} soft clauses to Z3")
        
        # Solve
        print("Starting Z3 optimization...")
        result = optimizer.check()
        solve_time = time.time() - start_time
        
        if result == z3.sat:
            model = optimizer.model()
            
            # Get objective value
            cost = 0
            # Get the actual objective value from Z3
            objectives = optimizer.objectives()
            if objectives:
                # The objective value is the optimal cost found
                # For MaxSAT, this is the sum of weights of unsatisfied soft clauses
                obj = objectives[0]
                # Get the value from the model
                obj_val = model.eval(obj)
                if z3.is_int_value(obj_val):
                    cost = obj_val.as_long()
                elif hasattr(obj_val, 'as_long'):
                    cost = obj_val.as_long()
                else:
                    # Try to extract the value as string and convert
                    cost = int(str(obj_val))
            
            print(f"Solution found!")
            print(f"  Optimal cost (sum of unsatisfied soft clause weights): {cost}")
            print(f"  Solve time: {solve_time:.2f} seconds")
            print(f"  Quantum code distance: {cost}")
            
            # Extract solution
            solution = []
            for i in range(1, num_vars + 1):
                if i in z3_vars:
                    val = model.eval(z3_vars[i])
                    if z3.is_true(val):
                        solution.append(i)
                    else:
                        solution.append(-i)
            
            return cost, solution
        else:
            print(f"No solution found (result: {result})")
            return None, None
            
    except Exception as e:
        print(f"Error solving with Z3: {e}")
        import traceback
        traceback.print_exc()
        return None, None


def main():
    parser = argparse.ArgumentParser(description='Solve WCNF files using Python SAT solvers')
    parser.add_argument('wcnf_file', help='Path to WCNF file')
    parser.add_argument('--solver', choices=['pysat', 'z3', 'auto'], default='auto',
                        help='Which solver to use (default: auto)')
    parser.add_argument('--save-solution', help='Save solution to file')
    
    args = parser.parse_args()
    
    if not Path(args.wcnf_file).exists():
        print(f"Error: File {args.wcnf_file} not found")
        sys.exit(1)
    
    print(f"Solving {args.wcnf_file}")
    print("=" * 60)
    
    # Determine which solver to use
    if args.solver == 'auto':
        if 'z3' in solvers_available:
            solver = 'z3'
        elif 'pysat' in solvers_available:
            solver = 'pysat'
        else:
            print("Error: No SAT solvers available")
            sys.exit(1)
    else:
        solver = args.solver
        if solver not in solvers_available:
            print(f"Error: Solver {solver} is not available")
            sys.exit(1)
    
    # Solve
    if solver == 'pysat':
        cost, solution = solve_with_pysat(args.wcnf_file)
    elif solver == 'z3':
        cost, solution = solve_with_z3(args.wcnf_file)
    
    # Save solution if requested
    if args.save_solution and solution:
        with open(args.save_solution, 'w') as f:
            f.write(f"c Optimal cost: {cost}\n")
            f.write(f"s OPTIMUM FOUND\n")
            f.write(f"o {cost}\n")
            f.write(f"v {' '.join(str(x) for x in solution)}\n")
        print(f"\nSolution saved to {args.save_solution}")
    
    print("\n" + "=" * 60)
    print(f"Summary for {Path(args.wcnf_file).name}:")
    if cost is not None:
        print(f"  Status: SOLVED")
        print(f"  Optimal cost: {cost}")
        print(f"  Quantum code distance: {cost}")
    else:
        print(f"  Status: FAILED")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        # If no arguments, show example usage
        print("Usage: python solve_wcnf.py <wcnf_file> [--solver {pysat,z3,auto}] [--save-solution <file>]")
        print("\nExample:")
        print("  python solve_wcnf.py sat_problems/D5_2flag_standard.wcnf")
        print("  python solve_wcnf.py sat_problems/D5_2flag_standard.wcnf --solver z3")
        print("  python solve_wcnf.py sat_problems/D5_2flag_standard.wcnf --save-solution solution.txt")
    else:
        main() 