#!/usr/bin/env python3
"""
Verify all 29,048 C++-only configs using Python with parallel workers.
Designed to run on DCC cluster.
"""

import csv
import json
import sys
import time
import os
from concurrent.futures import ProcessPoolExecutor, as_completed
from collections import Counter

# Cluster path - adjust if needed
CLUSTER_BASE = '/hpc/group/brownlab/jw927/proj/concatenated_steane-main'
sys.path.insert(0, os.path.join(CLUSTER_BASE, 'stim_analysis/analysis'))

from d5_flag_cnot_search import create_circuit_with_comprehensive_config
from circuits.base import compute_distance

def verify_single_config(args):
    """Verify a single config - worker function."""
    idx, flag1_gaps, flag2_gaps, cnot_order, twist_gap = args
    flag_positions = list(flag1_gaps) + list(flag2_gaps)

    try:
        circuit = create_circuit_with_comprehensive_config(
            flag_positions,
            list(cnot_order),
            error_rate=0.001,
            twist_at_gap=twist_gap
        )
        distance = compute_distance(circuit)
        return idx, distance, None
    except Exception as e:
        return idx, -1, str(e)

def load_cpp_only_configs(base_path):
    """Load configs that are only in C++ results."""
    python_csv = os.path.join(base_path, 'd5_best_configs_twist.csv')
    cpp_csv = os.path.join(base_path, 'd5_distance5_configs.csv')

    # Load Python signatures
    print(f"Loading Python results from {python_csv}...")
    python_sigs = set()
    with open(python_csv, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            flag1 = tuple(json.loads(row['flag1_gaps']))
            flag2 = tuple(json.loads(row['flag2_gaps']))
            cnot = tuple(json.loads(row['cnot_order']))
            twist = int(row['twist_gap']) if row['twist_gap'] else None
            python_sigs.add((flag1, flag2, cnot, twist))
    print(f"Loaded {len(python_sigs):,} Python configs")

    # Load C++ and filter to only-in-C++
    print(f"Loading C++ results from {cpp_csv}...")
    cpp_only = []
    with open(cpp_csv, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            flag1 = tuple(json.loads(row['flag1_gaps']))
            flag2 = tuple(json.loads(row['flag2_gaps']))
            cnot = tuple(json.loads(row['cnot_order']))
            twist = int(row['twist_gap']) if row['twist_gap'] else None

            if (flag1, flag2, cnot, twist) not in python_sigs:
                cpp_only.append((flag1, flag2, cnot, twist))

    return cpp_only

def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--workers', type=int, default=32, help='Number of parallel workers')
    parser.add_argument('--limit', type=int, default=None, help='Limit number of configs to test')
    parser.add_argument('--base-path', type=str, default=CLUSTER_BASE, help='Base path to project')
    parser.add_argument('--output', type=str, default='cpp_only_verification.csv', help='Output CSV')
    args = parser.parse_args()

    print("=" * 60)
    print("VERIFYING C++-ONLY CONFIGS WITH PYTHON")
    print("=" * 60)

    configs = load_cpp_only_configs(args.base_path)
    print(f"Found {len(configs):,} configs only in C++")

    if args.limit:
        configs = configs[:args.limit]
        print(f"Testing first {len(configs):,} configs")

    # Prepare work items
    work_items = []
    for i, (flag1, flag2, cnot, twist) in enumerate(configs):
        work_items.append((i, flag1, flag2, cnot, twist))

    print(f"\nVerifying with {args.workers} workers...")
    print("-" * 60)

    results = {'d5': 0, 'other': Counter(), 'error': 0}
    all_results = []
    start_time = time.time()
    completed = 0

    with ProcessPoolExecutor(max_workers=args.workers) as executor:
        futures = {executor.submit(verify_single_config, item): item for item in work_items}

        for future in as_completed(futures):
            item = futures[future]
            idx, distance, error = future.result()
            completed += 1

            _, flag1, flag2, cnot, twist = item
            all_results.append({
                'flag1_gaps': flag1,
                'flag2_gaps': flag2,
                'cnot_order': cnot,
                'twist_gap': twist,
                'python_distance': distance,
                'error': error
            })

            if error:
                results['error'] += 1
            elif distance == 5:
                results['d5'] += 1
            else:
                results['other'][distance] += 1

            if completed % 100 == 0 or completed == len(work_items):
                elapsed = time.time() - start_time
                rate = completed / elapsed if elapsed > 0 else 0
                eta = (len(work_items) - completed) / rate if rate > 0 else 0
                print(f"Progress: {completed}/{len(work_items)} ({100*completed/len(work_items):.1f}%) | "
                      f"Rate: {rate:.1f}/s | D5: {results['d5']} | Other: {sum(results['other'].values())} | "
                      f"ETA: {eta/60:.1f}m", flush=True)

    # Write output CSV
    output_path = os.path.join(args.base_path, args.output)
    with open(output_path, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['flag1_gaps', 'flag2_gaps', 'cnot_order', 'twist_gap', 'python_distance', 'error'])
        for r in all_results:
            writer.writerow([
                json.dumps(list(r['flag1_gaps'])),
                json.dumps(list(r['flag2_gaps'])),
                json.dumps(list(r['cnot_order'])),
                r['twist_gap'] if r['twist_gap'] is not None else '',
                r['python_distance'],
                r['error'] or ''
            ])

    print("\n" + "=" * 60)
    print("VERIFICATION COMPLETE")
    print("=" * 60)
    print(f"Total tested: {completed:,}")
    print(f"Distance 5 confirmed: {results['d5']:,}")
    print(f"Other distances: {dict(results['other'])}")
    print(f"Errors: {results['error']}")
    print(f"Total time: {(time.time() - start_time)/60:.1f} minutes")
    print(f"Output: {output_path}")

if __name__ == "__main__":
    main()
