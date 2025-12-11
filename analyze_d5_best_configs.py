#!/usr/bin/env python3
"""
Analysis of D5 Distance-5 Configurations

Usage: python analyze_d5_best_configs.py d5_best_configs_twist.csv
"""

import csv
import sys
from collections import Counter, defaultdict
import json

def load_configs(filename):
    configs = []
    with open(filename, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            row['flag1_gaps'] = json.loads(row['flag1_gaps'])
            row['flag2_gaps'] = json.loads(row['flag2_gaps'])
            row['cnot_order'] = json.loads(row['cnot_order'])
            row['distance'] = int(row['distance'])
            row['twist_gap'] = int(row['twist_gap']) if row['twist_gap'] else None
            configs.append(row)
    return configs

def analyze_flag_patterns(configs):
    print("=" * 80)
    print("FLAG PLACEMENTS")
    print("=" * 80)

    flag1_positions = Counter(tuple(c['flag1_gaps']) for c in configs)
    flag2_positions = Counter(tuple(c['flag2_gaps']) for c in configs)

    print(f"\nTotal: {len(configs):,}")
    print(f"Unique flag1: {len(flag1_positions)}")
    print(f"Unique flag2: {len(flag2_positions)}")

    print("\nTop 20 flag1:")
    for flags, count in flag1_positions.most_common(20):
        print(f"  {list(flags)}: {count:,}")

    print("\nTop 20 flag2:")
    for flags, count in flag2_positions.most_common(20):
        print(f"  {list(flags)}: {count:,}")

    return flag1_positions, flag2_positions

def analyze_flag_gaps(configs):
    print("\n" + "=" * 80)
    print("GAP SIZES (end - start)")
    print("=" * 80)

    flag1_gaps = [c['flag1_gaps'][1] - c['flag1_gaps'][0] for c in configs]
    flag2_gaps = [c['flag2_gaps'][1] - c['flag2_gaps'][0] for c in configs]

    print("\nFlag1 gaps:")
    for gap, count in sorted(Counter(flag1_gaps).items()):
        print(f"  {gap}: {count:,}")

    print("\nFlag2 gaps:")
    for gap, count in sorted(Counter(flag2_gaps).items()):
        print(f"  {gap}: {count:,}")

def analyze_twist(configs):
    print("\n" + "=" * 80)
    print("TWIST STATUS")
    print("=" * 80)

    standard = [c for c in configs if c['twist_gap'] is None]
    twisted = [c for c in configs if c['twist_gap'] is not None]

    print(f"\nStandard: {len(standard):,}")
    print(f"Twisted: {len(twisted):,}")

    if twisted:
        print("\nTwist gaps:")
        for gap, count in sorted(Counter(c['twist_gap'] for c in twisted).items()):
            print(f"  Gap {gap}: {count:,}")

        # Check if twisted introduces new flag patterns
        print("\nFlag pattern comparison:")
        standard_patterns = set((tuple(c['flag1_gaps']), tuple(c['flag2_gaps'])) for c in standard)
        twisted_patterns = set((tuple(c['flag1_gaps']), tuple(c['flag2_gaps'])) for c in twisted)

        overlap = standard_patterns & twisted_patterns
        unique_twisted = twisted_patterns - standard_patterns
        unique_standard = standard_patterns - twisted_patterns

        print(f"  Standard patterns: {len(standard_patterns)}")
        print(f"  Twisted patterns: {len(twisted_patterns)}")
        print(f"  Overlap: {len(overlap)}")
        print(f"  Unique to twisted: {len(unique_twisted)}")
        print(f"  Unique to standard: {len(unique_standard)}")

        if unique_twisted:
            print(f"\n  Twisted flag patterns not in standard:")
            for i, pattern in enumerate(sorted(unique_twisted), 1):
                f1, f2 = pattern
                print(f"    {i}. flag1={list(f1)}, flag2={list(f2)}")

        # Check if twisted introduces new CNOT orderings
        print("\nCNOT ordering comparison:")
        standard_cnots = set(tuple(c['cnot_order']) for c in standard)
        twisted_cnots = set(tuple(c['cnot_order']) for c in twisted)

        cnot_overlap = standard_cnots & twisted_cnots
        unique_twisted_cnots = twisted_cnots - standard_cnots
        unique_standard_cnots = standard_cnots - twisted_cnots

        print(f"  Standard CNOT orderings: {len(standard_cnots)}")
        print(f"  Twisted CNOT orderings: {len(twisted_cnots)}")
        print(f"  Overlap: {len(cnot_overlap)}")
        print(f"  Unique to twisted: {len(unique_twisted_cnots)}")
        print(f"  Unique to standard: {len(unique_standard_cnots)}")

        # Check complete configurations (flag + CNOT + twist)
        print("\nComplete configuration comparison:")
        standard_complete = set((tuple(c['flag1_gaps']), tuple(c['flag2_gaps']), tuple(c['cnot_order']))
                                for c in standard)
        twisted_complete = set((tuple(c['flag1_gaps']), tuple(c['flag2_gaps']), tuple(c['cnot_order']))
                               for c in twisted)

        complete_overlap = standard_complete & twisted_complete

        print(f"  Standard complete configs: {len(standard_complete)}")
        print(f"  Twisted complete configs: {len(twisted_complete)}")
        print(f"  Overlap: {len(complete_overlap)}")
        print(f"  (Note: Overlap means same flags+CNOT, but applied with twist vs without)")

def analyze_cnot_patterns(configs):
    print("\n" + "=" * 80)
    print("CNOT ORDERINGS")
    print("=" * 80)

    cnot_orders = Counter(tuple(c['cnot_order']) for c in configs)

    print(f"\nUnique orderings: {len(cnot_orders):,}")

    print("\nTop 20:")
    for cnot, count in cnot_orders.most_common(20):
        print(f"  {list(cnot)}: {count:,}")

    print("\nFirst position distribution:")
    for pos, count in sorted(Counter(c['cnot_order'][0] for c in configs).items()):
        print(f"  {pos}: {count:,}")

    print("\nLast position distribution:")
    for pos, count in sorted(Counter(c['cnot_order'][-1] for c in configs).items()):
        print(f"  {pos}: {count:,}")

def analyze_flag_cnot_correlation(configs):
    print("\n" + "=" * 80)
    print("FLAG-CNOT COMBINATIONS")
    print("=" * 80)

    flag_cnot_map = defaultdict(list)

    for c in configs:
        pattern = (tuple(c['flag1_gaps']), tuple(c['flag2_gaps']))
        flag_cnot_map[pattern].append(tuple(c['cnot_order']))

    cnot_counts = [(pattern, len(set(cnots))) for pattern, cnots in flag_cnot_map.items()]
    cnot_counts.sort(key=lambda x: x[1], reverse=True)

    print(f"\nTop 10 flag patterns by CNOT versatility:")
    for i, (pattern, count) in enumerate(cnot_counts[:10], 1):
        f1, f2 = pattern
        print(f"  {i}. flag1={list(f1)}, flag2={list(f2)}: {count:,} CNOT orderings")

def find_top_patterns(configs):
    print("\n" + "=" * 80)
    print("TOP FLAG PATTERN COUNTS")
    print("=" * 80)

    flag_pattern_counts = defaultdict(int)
    for c in configs:
        pattern = (tuple(c['flag1_gaps']), tuple(c['flag2_gaps']))
        flag_pattern_counts[pattern] += 1

    print(f"\nTop 30 by total count:")
    for i, (pattern, count) in enumerate(sorted(flag_pattern_counts.items(),
                                                  key=lambda x: x[1], reverse=True)[:30], 1):
        f1, f2 = pattern
        print(f"  {i}. flag1={list(f1)}, flag2={list(f2)}: {count:,}")

def main():
    if len(sys.argv) != 2:
        print("Usage: python analyze_d5_best_configs.py d5_best_configs_twist.csv")
        sys.exit(1)

    filename = sys.argv[1]
    print(f"Loading: {filename}\n")

    configs = load_configs(filename)

    analyze_flag_patterns(configs)
    analyze_flag_gaps(configs)
    analyze_twist(configs)
    analyze_cnot_patterns(configs)
    analyze_flag_cnot_correlation(configs)
    find_top_patterns(configs)

    print("\n" + "=" * 80)

if __name__ == "__main__":
    main()
