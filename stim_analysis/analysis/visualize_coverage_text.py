#!/usr/bin/env python3
"""
Text-based visualization tool for D5 flag/CNOT search coverage.

Creates text-based visualizations that don't require matplotlib.
"""

import sys
import os
import json
import itertools
from typing import List, Dict, Tuple, Optional

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from d5_flag_cnot_search_improved import (
    generate_flag_position_combinations,
    generate_cnot_orderings,
    Configuration
)


def print_flag_combinations_matrix():
    """Print a text matrix showing all flag position combinations."""
    combinations = generate_flag_position_combinations()
    
    print("\n" + "=" * 70)
    print("FLAG POSITION COMBINATIONS MATRIX")
    print("=" * 70)
    print(f"Total combinations: {len(combinations)}")
    print("\nLegend: 1 = Flag1 position, 2 = Flag2 position, . = unused")
    print("\nShowing first 20 combinations:")
    print("\n   Positions:  0 1 2 3 4 5 6 7")
    print("   " + "-" * 30)
    
    for i, combo in enumerate(combinations[:20]):
        flag1_positions = set(combo[:2])
        flag2_positions = set(combo[2:])
        
        row = f"{i:3d}: "
        for pos in range(8):
            if pos in flag1_positions:
                row += "1 "
            elif pos in flag2_positions:
                row += "2 "
            else:
                row += ". "
        
        # Add description
        row += f"  F1:{combo[:2]} F2:{combo[2:]}"
        print(row)
    
    if len(combinations) > 20:
        print(f"   ... ({len(combinations) - 20} more combinations)")
    
    # Statistics
    print("\n" + "-" * 70)
    print("STATISTICS:")
    
    # Count positions usage
    position_counts = {i: {'flag1': 0, 'flag2': 0} for i in range(8)}
    for combo in combinations:
        for pos in combo[:2]:
            position_counts[pos]['flag1'] += 1
        for pos in combo[2:]:
            position_counts[pos]['flag2'] += 1
    
    print("\nPosition usage across all combinations:")
    print("Pos:  0    1    2    3    4    5    6    7")
    print("F1: ", end="")
    for i in range(8):
        print(f"{position_counts[i]['flag1']:4d}", end=" ")
    print("\nF2: ", end="")
    for i in range(8):
        print(f"{position_counts[i]['flag2']:4d}", end=" ")
    print()
    
    # Verify combinatorics
    print(f"\nCombinatorics verification:")
    print(f"  C(8,4) = 70 ways to choose 4 positions from 8")
    print(f"  C(4,2) = 6 ways to split 4 positions into 2+2")
    print(f"  Total = 70 × 6 = 420 ✓" if len(combinations) == 420 else f"  Total = {len(combinations)} ✗")


def print_cnot_orderings_sample():
    """Print sample CNOT orderings."""
    print("\n" + "=" * 70)
    print("CNOT ORDERINGS SAMPLE")
    print("=" * 70)
    
    # Full count
    full_count = 40320  # 8!
    print(f"Total possible CNOT orderings: {full_count:,} (8!)")
    
    # Sample
    sample_size = 20
    orderings = generate_cnot_orderings(sample_size=sample_size, seed=42)
    
    print(f"\nShowing {sample_size} random samples:")
    print("\n#    Ordering")
    print("-" * 40)
    
    for i, ordering in enumerate(orderings):
        print(f"{i+1:2d}: {list(ordering)}")
    
    # Verify all are permutations
    print("\nVerification:")
    all_valid = all(set(ord) == set(range(8)) for ord in orderings)
    print(f"  All are valid permutations: {'✓' if all_valid else '✗'}")
    
    all_unique = len(set(orderings)) == len(orderings)
    print(f"  All samples are unique: {'✓' if all_unique else '✗'}")


def print_exhaustive_coverage_summary():
    """Print summary of exhaustive search space."""
    print("\n" + "=" * 70)
    print("EXHAUSTIVE SEARCH SPACE SUMMARY")
    print("=" * 70)
    
    flag_combos = generate_flag_position_combinations()
    full_cnot = 40320  # 8!
    
    total = len(flag_combos) * full_cnot
    
    print(f"\nSearch space dimensions:")
    print(f"  Flag combinations: {len(flag_combos):,}")
    print(f"  CNOT orderings: {full_cnot:,}")
    print(f"  Total configurations: {total:,}")
    
    # Time estimates
    print(f"\nTime estimates (assuming different rates):")
    
    rates = [10, 50, 100, 500, 1000]  # configs per second
    for rate in rates:
        total_seconds = total / rate
        hours = total_seconds / 3600
        days = hours / 24
        
        if days > 1:
            print(f"  At {rate:4d} configs/sec: {days:.1f} days")
        elif hours > 1:
            print(f"  At {rate:4d} configs/sec: {hours:.1f} hours")
        else:
            print(f"  At {rate:4d} configs/sec: {total_seconds/60:.1f} minutes")
    
    # Memory estimates
    print(f"\nMemory estimates:")
    print(f"  Per config result: ~100 bytes")
    print(f"  Total results size: ~{total * 100 / (1024**3):.1f} GB")
    print(f"  Checkpoint with all configs: ~{total * 50 / (1024**3):.1f} GB")


def analyze_results_file(results_file: str):
    """Analyze results file and print coverage statistics."""
    if not os.path.exists(results_file):
        print(f"Error: Results file '{results_file}' not found")
        return
    
    print("\n" + "=" * 70)
    print("RESULTS FILE ANALYSIS")
    print("=" * 70)
    print(f"File: {results_file}")
    
    with open(results_file, 'r') as f:
        data = json.load(f)
    
    info = data.get('analysis_info', {})
    results = data.get('results', {})
    
    print(f"\nFile statistics:")
    print(f"  Total target: {info.get('total_configurations', 'N/A'):,}")
    print(f"  Completed: {info.get('completed_configurations', len(results)):,}")
    
    if info.get('total_configurations'):
        pct = 100 * len(results) / info['total_configurations']
        print(f"  Progress: {pct:.2f}%")
    
    # Distance analysis
    distances = {}
    for config_str, result in results.items():
        d = result.get('distance', -1)
        distances[d] = distances.get(d, 0) + 1
    
    print(f"\nDistance distribution:")
    for dist in sorted(distances.keys()):
        count = distances[dist]
        pct = 100 * count / len(results)
        bar = '█' * int(pct / 2)
        print(f"  Distance {dist:2d}: {count:6d} ({pct:5.1f}%) {bar}")
    
    # Best configurations
    if results:
        sorted_results = sorted(results.items(), 
                              key=lambda x: x[1].get('distance', -1), 
                              reverse=True)
        
        print(f"\nTop 5 configurations by distance:")
        for i, (config_str, result) in enumerate(sorted_results[:5]):
            print(f"  {i+1}. Distance {result['distance']}: {config_str}")
    
    # Timing statistics
    times = [r.get('execution_time', 0) for r in results.values()]
    if times:
        avg_time = sum(times) / len(times)
        print(f"\nTiming statistics:")
        print(f"  Average time per config: {avg_time:.3f} seconds")
        print(f"  Total computation time: {sum(times)/3600:.1f} hours")


def create_coverage_ascii_art(results_file: Optional[str] = None):
    """Create ASCII art representation of coverage matrix."""
    print("\n" + "=" * 70)
    print("COVERAGE MATRIX (ASCII)")
    print("=" * 70)
    
    # Generate small subset for display
    flag_combos = generate_flag_position_combinations()[:20]  # First 20
    cnot_orderings = generate_cnot_orderings(sample_size=30, seed=42)  # 30 samples
    
    # Create coverage matrix
    coverage = {}
    
    if results_file and os.path.exists(results_file):
        with open(results_file, 'r') as f:
            data = json.load(f)
        results = data.get('results', {})
        
        for config_str in results.keys():
            try:
                config = Configuration.from_string(config_str)
                key = (config.flag_positions, config.cnot_ordering)
                coverage[key] = True
            except:
                pass
    
    # Print matrix
    print(f"\nShowing {len(flag_combos)} flag combos × {len(cnot_orderings)} CNOT orderings")
    print("Legend: ■ = tested, · = not tested\n")
    
    # Header
    print("     ", end="")
    for j in range(len(cnot_orderings)):
        print(f"{j%10}", end="")
    print("  <- CNOT ordering index")
    
    print("     " + "-" * len(cnot_orderings))
    
    # Matrix rows
    for i, flag_combo in enumerate(flag_combos):
        print(f"{i:3d} |", end="")
        for cnot_ord in cnot_orderings:
            key = (flag_combo, cnot_ord)
            if key in coverage:
                print("■", end="")
            else:
                print("·", end="")
        print(f"| F1:{flag_combo[:2]} F2:{flag_combo[2:]}")
    
    print("     " + "-" * len(cnot_orderings))
    print("  ↑")
    print("Flag combo index")
    
    # Coverage statistics
    total_cells = len(flag_combos) * len(cnot_orderings)
    covered_cells = sum(1 for fc in flag_combos for co in cnot_orderings 
                       if (fc, co) in coverage)
    
    print(f"\nCoverage in displayed region: {covered_cells}/{total_cells} "
          f"({100*covered_cells/total_cells:.1f}%)")


def main():
    """Main function to run all text visualizations."""
    print("=" * 70)
    print("D5 FLAG/CNOT SEARCH - COVERAGE VERIFICATION")
    print("=" * 70)
    
    # Run all visualizations
    print_flag_combinations_matrix()
    print_cnot_orderings_sample()
    print_exhaustive_coverage_summary()
    
    # Check for validation results
    validation_file = "d5_validation_results.json"
    if os.path.exists(validation_file):
        analyze_results_file(validation_file)
        create_coverage_ascii_art(validation_file)
    else:
        create_coverage_ascii_art()
    
    print("\n" + "=" * 70)
    print("✅ Coverage verification complete")
    print("=" * 70)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Text-based visualization of D5 search coverage")
    parser.add_argument('--analyze', type=str, help='Analyze a specific results file')
    
    args = parser.parse_args()
    
    if args.analyze:
        analyze_results_file(args.analyze)
    else:
        main()