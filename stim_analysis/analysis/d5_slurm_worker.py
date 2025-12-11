#!/usr/bin/env python3
"""
D5 Weight-8 SLURM Worker Script

This script is executed by each SLURM array job to process a specific range
of configurations from the exhaustive search space.

Usage:
    python d5_slurm_worker.py --job-id <0-399> [options]
"""

import argparse
import csv
import os
import sys
import time
from typing import Dict, List

# Add current directory to path for imports (where d5_weight8_exhaustive_search.py is)
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from d5_weight8_exhaustive_search import (
    create_search_config,
    evaluate_configuration,
)

# Configuration
TOTAL_CONFIGS = 28_788_480  # 714 flag pairs × 40,320 CNOT orderings
TOTAL_JOBS = 400
CONFIGS_PER_JOB = 71_971  # ceil(28,788,480 / 400)
CHECKPOINT_INTERVAL = 1000  # Save progress every N configs
PROGRESS_INTERVAL = 100  # Print progress every N configs


def get_config_range(job_id: int) -> tuple[int, int]:
    """
    Calculate the start and end configuration indices for a given job.

    Args:
        job_id: Job ID (0-399)

    Returns:
        Tuple of (start_index, end_index) where end_index is exclusive
    """
    if job_id < 0 or job_id >= TOTAL_JOBS:
        raise ValueError(f"job_id must be between 0 and {TOTAL_JOBS-1}")

    start_index = job_id * CONFIGS_PER_JOB
    end_index = min((job_id + 1) * CONFIGS_PER_JOB, TOTAL_CONFIGS)

    return start_index, end_index


def write_csv_header(output_file: str) -> None:
    """Write CSV header to output file."""
    with open(output_file, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([
            'job_id',
            'config_index',
            'flag1_gaps',
            'flag2_gaps',
            'cnot_order',
            'twist_gap',
            'distance',
            'execution_time_ms',
            'error_message'
        ])


def append_result_to_csv(output_file: str, job_id: int, config_index: int, result: Dict) -> None:
    """Append a single result to the CSV file."""
    with open(output_file, 'a', newline='') as f:
        writer = csv.writer(f)

        # Convert lists to string representation
        flag1_str = str(result['flag1_gaps'])
        flag2_str = str(result['flag2_gaps'])
        cnot_str = str(result['cnot_order'])
        twist_gap = result.get('twist_gap', None)

        writer.writerow([
            job_id,
            config_index,
            flag1_str,
            flag2_str,
            cnot_str,
            twist_gap if twist_gap is not None else '',
            result['distance'],
            f"{result['execution_time_ms']:.2f}",
            result['error_message'] or ''
        ])


def process_job(
    job_id: int,
    output_dir: str,
    error_rate: float = 0.001,
    resume: bool = False
) -> None:
    """
    Process all configurations assigned to this job.

    Args:
        job_id: SLURM array job ID (0-399)
        output_dir: Directory to write output CSV
        error_rate: Physical error rate for circuits
        resume: Whether to resume from checkpoint
    """
    # Calculate configuration range
    start_index, end_index = get_config_range(job_id)
    total_configs = end_index - start_index

    # Output file
    output_file = os.path.join(output_dir, f"d5_job_{job_id:03d}.csv")

    print("=" * 80)
    print(f"D5 WEIGHT-8 EXHAUSTIVE SEARCH WITH TWIST - JOB {job_id}")
    print("=" * 80)
    print(f"Configuration range: {start_index:,} to {end_index:,} (exclusive)")
    print(f"Total configurations: {total_configs:,}")
    print(f"Output file: {output_file}")
    print(f"Error rate: {error_rate}")
    print("=" * 80)

    # Create search configuration
    print("\nInitializing search configuration...")
    config = create_search_config(
        num_cnot_perms=None,
        include_intersecting=True,
        random_seed=None
    )

    print(f"Total search space: {config.total_configs:,} configurations")
    print(f"This job processes: {100 * total_configs / config.total_configs:.2f}% of total")

    # Handle resume
    start_idx_offset = start_index
    if resume and os.path.exists(output_file):
        # Count existing lines to determine where to resume
        with open(output_file, 'r') as f:
            existing_lines = sum(1 for _ in f) - 1  # Subtract header

        if existing_lines > 0:
            start_idx_offset = start_index + existing_lines
            print(f"\nResuming from configuration {start_idx_offset:,}")
            print(f"Already completed: {existing_lines:,} configurations")
    else:
        # Create new output file with header
        write_csv_header(output_file)

    # Process configurations
    print("\nProcessing configurations...")
    print("-" * 80)

    start_time = time.time()
    completed = 0
    distance_counts = {}

    checkpoint_buffer = []

    for idx in range(start_idx_offset, end_index):
        # Get configuration
        flag_positions, cnot_ordering, twist_gap = config.get_config(idx)

        # Evaluate configuration
        result = evaluate_configuration((flag_positions, cnot_ordering, error_rate, twist_gap))

        # Track statistics
        dist = result['distance']
        if dist > 0:
            distance_counts[dist] = distance_counts.get(dist, 0) + 1

        # Buffer for batch writing
        checkpoint_buffer.append((idx, result))
        completed += 1

        # Periodic checkpoint
        if len(checkpoint_buffer) >= CHECKPOINT_INTERVAL:
            for buffered_idx, buffered_result in checkpoint_buffer:
                append_result_to_csv(output_file, job_id, buffered_idx, buffered_result)
            checkpoint_buffer.clear()

        # Progress update
        if completed % PROGRESS_INTERVAL == 0:
            elapsed = time.time() - start_time
            rate = completed / elapsed if elapsed > 0 else 0
            remaining = total_configs - completed
            eta = remaining / rate if rate > 0 else 0

            best_dist = max(distance_counts.keys()) if distance_counts else 0

            print(f"Progress: {completed:,}/{total_configs:,} ({100*completed/total_configs:.1f}%) | "
                  f"Rate: {rate:.1f}/s | ETA: {eta/3600:.1f}h | Best dist: {best_dist}")

    # Write remaining buffered results
    if checkpoint_buffer:
        for buffered_idx, buffered_result in checkpoint_buffer:
            append_result_to_csv(output_file, job_id, buffered_idx, buffered_result)
        checkpoint_buffer.clear()

    # Final summary
    elapsed = time.time() - start_time

    print("\n" + "=" * 80)
    print(f"JOB {job_id} COMPLETE")
    print("=" * 80)
    print(f"Configurations processed: {completed:,}")
    print(f"Total time: {elapsed/3600:.2f} hours")
    print(f"Average rate: {completed/elapsed:.1f} configs/second")
    print(f"Output: {output_file}")

    if distance_counts:
        print("\nDistance distribution:")
        for dist in sorted(distance_counts.keys()):
            count = distance_counts[dist]
            percentage = 100 * count / completed
            print(f"  Distance {dist}: {count:,} ({percentage:.2f}%)")

        best_dist = max(distance_counts.keys())
        print(f"\nBest distance found: {best_dist}")
        print(f"Configurations achieving best: {distance_counts[best_dist]:,}")


def main():
    parser = argparse.ArgumentParser(
        description="D5 Weight-8 SLURM Worker",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Process job 0 (configs 0-71,970)
  python %(prog)s --job-id 0 --output-dir /path/to/results

  # Process job 399 (configs 28,716,829-28,788,479)
  python %(prog)s --job-id 399 --output-dir /path/to/results

  # Resume interrupted job
  python %(prog)s --job-id 42 --output-dir /path/to/results --resume
        """
    )

    parser.add_argument('--job-id', type=int, required=True,
                       help='SLURM array job ID (0-399)')
    parser.add_argument('--output-dir', type=str,
                       default='/hpc/group/brownlab/jw927/results',
                       help='Output directory for CSV files')
    parser.add_argument('--error-rate', type=float, default=0.001,
                       help='Physical error rate (default: 0.001)')
    parser.add_argument('--resume', action='store_true',
                       help='Resume from existing CSV file')

    args = parser.parse_args()

    # Validate job ID
    if args.job_id < 0 or args.job_id >= TOTAL_JOBS:
        print(f"Error: job-id must be between 0 and {TOTAL_JOBS-1}")
        sys.exit(1)

    # Ensure output directory exists
    os.makedirs(args.output_dir, exist_ok=True)

    # Process job
    try:
        process_job(
            job_id=args.job_id,
            output_dir=args.output_dir,
            error_rate=args.error_rate,
            resume=args.resume
        )
    except Exception as e:
        print(f"\nERROR in job {args.job_id}: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
