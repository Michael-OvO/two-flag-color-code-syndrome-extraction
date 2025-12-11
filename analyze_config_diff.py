#!/usr/bin/env python3
"""
Analyze the difference between Python and C++ exhaustive search results.
"""

import csv
import json
from collections import Counter

def load_config_signatures(csv_path, max_rows=None):
    """Load config signatures as tuples for comparison."""
    signatures = set()
    with open(csv_path, 'r') as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader):
            if max_rows and i >= max_rows:
                break
            # Create normalized signature: (flag1_tuple, flag2_tuple, cnot_tuple, twist_gap)
            flag1 = tuple(json.loads(row['flag1_gaps']))
            flag2 = tuple(json.loads(row['flag2_gaps']))
            cnot = tuple(json.loads(row['cnot_order']))
            twist = int(row['twist_gap']) if row['twist_gap'] else None
            signatures.add((flag1, flag2, cnot, twist))
    return signatures

def analyze_differences():
    print("Loading Python results (d5_best_configs_twist.csv)...")
    python_sigs = load_config_signatures('d5_best_configs_twist.csv')
    print(f"Python configs: {len(python_sigs):,}")

    print("\nLoading C++ results (d5_distance5_configs.csv)...")
    cpp_sigs = load_config_signatures('d5_distance5_configs.csv')
    print(f"C++ configs: {len(cpp_sigs):,}")

    # Find differences
    only_in_cpp = cpp_sigs - python_sigs
    only_in_python = python_sigs - cpp_sigs
    in_both = python_sigs & cpp_sigs

    print(f"\n{'='*60}")
    print("COMPARISON RESULTS")
    print(f"{'='*60}")
    print(f"In both:        {len(in_both):,}")
    print(f"Only in C++:    {len(only_in_cpp):,}")
    print(f"Only in Python: {len(only_in_python):,}")

    if only_in_cpp:
        print(f"\n{'='*60}")
        print("ANALYZING CONFIGS ONLY IN C++")
        print(f"{'='*60}")

        # Analyze by flag pattern
        flag_patterns = Counter()
        twist_counts = Counter()

        for sig in only_in_cpp:
            flag1, flag2, cnot, twist = sig
            flag_patterns[(flag1, flag2)] += 1
            twist_counts[twist] += 1

        print(f"\nTwist distribution in C++-only configs:")
        for twist, count in sorted(twist_counts.items(), key=lambda x: (x[0] is None, x[0])):
            twist_str = str(twist) if twist is not None else "None (standard)"
            print(f"  {twist_str}: {count:,}")

        print(f"\nUnique flag patterns in C++-only: {len(flag_patterns)}")
        print("\nTop 20 flag patterns:")
        for (flag1, flag2), count in flag_patterns.most_common(20):
            print(f"  {flag1}, {flag2}: {count:,}")

        # Show sample configs
        print(f"\n{'='*60}")
        print("SAMPLE C++-ONLY CONFIGS (first 10)")
        print(f"{'='*60}")
        for i, sig in enumerate(sorted(only_in_cpp)[:10]):
            flag1, flag2, cnot, twist = sig
            twist_str = str(twist) if twist is not None else "None"
            print(f"{i+1}. flags=({flag1}, {flag2}), twist={twist_str}")
            print(f"   cnot={cnot}")

    if only_in_python:
        print(f"\n{'='*60}")
        print("CONFIGS ONLY IN PYTHON (shouldn't happen!)")
        print(f"{'='*60}")
        for i, sig in enumerate(sorted(only_in_python)[:5]):
            print(f"{i+1}. {sig}")

if __name__ == "__main__":
    analyze_differences()
