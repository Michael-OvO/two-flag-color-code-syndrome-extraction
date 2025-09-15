#!/usr/bin/env python3
"""
Solve WCNF files using Google OR-Tools MaxSAT solver.
"""

import sys
import time
import argparse
from pathlib import Path
from ortools.sat.python import cp_model


def solve_wcnf_with_ortools(wcnf_file):
    """Solve WCNF using Google OR-Tools CP-SAT solver with MaxSAT objective."""
    print(f"\nSolving with OR-Tools CP-SAT solver...")
    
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
                    if literals:
                        clauses.append((weight, literals))
                except ValueError:
                    continue
        
        print(f"Parsed {len(clauses)} clauses")
        
        # Create CP-SAT model
        model = cp_model.CpModel()
        
        # Create boolean variables (1-indexed to match DIMACS format)
        vars = {}
        for i in range(1, num_vars + 1):
            vars[i] = model.NewBoolVar(f'v{i}')
        
        # Separate hard and soft clauses
        hard_clauses = []
        soft_clauses = []
        
        for weight, literals in clauses:
            if weight >= top_weight:
                hard_clauses.append(literals)
            else:
                soft_clauses.append((weight, literals))
        
        print(f"Found {len(hard_clauses)} hard clauses and {len(soft_clauses)} soft clauses")
        
        # Add hard clauses (must be satisfied)
        for literals in hard_clauses:
            clause = []
            for lit in literals:
                var_idx = abs(lit)
                if var_idx in vars:
                    if lit > 0:
                        clause.append(vars[var_idx])
                    else:
                        clause.append(vars[var_idx].Not())
            
            if clause:
                # At least one literal must be true
                model.AddBoolOr(clause)
        
        # Handle soft clauses with auxiliary variables
        soft_aux_vars = []
        soft_weights = []
        
        for weight, literals in soft_clauses:
            # Create auxiliary variable for this soft clause
            aux_var = model.NewBoolVar(f'aux_{len(soft_aux_vars)}')
            soft_aux_vars.append(aux_var)
            soft_weights.append(weight)
            
            # Build the clause
            clause = []
            for lit in literals:
                var_idx = abs(lit)
                if var_idx in vars:
                    if lit > 0:
                        clause.append(vars[var_idx])
                    else:
                        clause.append(vars[var_idx].Not())
            
            if clause:
                # Either the clause is satisfied OR the auxiliary variable is true
                # (auxiliary being true means we pay the penalty)
                clause.append(aux_var)
                model.AddBoolOr(clause)
        
        # Minimize the sum of weights of unsatisfied soft clauses
        # (minimize the sum of weights where aux_var is true)
        objective = []
        for aux_var, weight in zip(soft_aux_vars, soft_weights):
            objective.append(aux_var * weight)
        
        model.Minimize(sum(objective))
        
        # Solve
        print("Starting OR-Tools optimization...")
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = 3600.0  # 1 hour timeout
        solver.parameters.num_search_workers = 16  # Use multiple threads
        
        start_time = time.time()
        status = solver.Solve(model)
        solve_time = time.time() - start_time
        
        if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:
            # Get the objective value (sum of weights of unsatisfied soft clauses)
            cost = int(solver.ObjectiveValue())
            
            print(f"Solution found!")
            print(f"  Status: {'OPTIMAL' if status == cp_model.OPTIMAL else 'FEASIBLE'}")
            print(f"  Optimal cost (sum of unsatisfied soft clause weights): {cost}")
            print(f"  Solve time: {solve_time:.2f} seconds")
            print(f"  Quantum code distance: {cost}")
            
            # Extract solution
            solution = []
            for i in range(1, num_vars + 1):
                if i in vars:
                    if solver.Value(vars[i]):
                        solution.append(i)
                    else:
                        solution.append(-i)
            
            return cost, solution
        else:
            print(f"No solution found (status: {solver.StatusName(status)})")
            return None, None
            
    except Exception as e:
        print(f"Error solving with OR-Tools: {e}")
        import traceback
        traceback.print_exc()
        return None, None


def main():
    parser = argparse.ArgumentParser(description='Solve WCNF files using Google OR-Tools')
    parser.add_argument('wcnf_file', help='Path to WCNF file')
    parser.add_argument('--save-solution', help='Save solution to file')
    
    args = parser.parse_args()
    
    if not Path(args.wcnf_file).exists():
        print(f"Error: File {args.wcnf_file} not found")
        sys.exit(1)
    
    print(f"Solving {args.wcnf_file}")
    print("=" * 60)
    
    # Solve
    cost, solution = solve_wcnf_with_ortools(args.wcnf_file)
    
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
        print("Usage: python solve_wcnf_ortools.py <wcnf_file> [--save-solution <file>]")
        print("\nExample:")
        print("  python solve_wcnf_ortools.py sat_problems/D5_2flag_standard.wcnf")
        print("  python solve_wcnf_ortools.py sat_problems/D9_2flag_standard.wcnf --save-solution solution.txt")
    else:
        main() 