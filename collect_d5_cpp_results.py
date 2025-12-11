#!/usr/bin/env python3
"""
Collect and aggregate results from D5 C++ exhaustive search SLURM jobs.

This script merges all CSV output files from the 800 SLURM jobs into a single
aggregated file containing all distance-5 configurations.

Usage:
    python collect_d5_cpp_results.py --input-dir /path/to/results_cpp --output d5_distance5_configs.csv
    python collect_d5_cpp_results.py --input-dir /hpc/group/brownlab/jw927/results_cpp -v
"""

import argparse
import csv
import glob
import os
import sys
from collections import defaultdict
from typing import Dict, List, Set


def collect_results(
    input_dir: str,
    output_file: str,
    total_jobs: int = 800,
    verbose: bool = False
) -> None:
    """
    Collect all CSV results from SLURM jobs and merge into single file.

    Args:
        input_dir: Directory containing d5_job_XXX.csv files
        output_file: Output CSV file path
        total_jobs: Expected total number of jobs
        verbose: Enable verbose output
    """
    # Find all job output files
    pattern = os.path.join(input_dir, "d5_job_*.csv")
    job_files = sorted(glob.glob(pattern))

    if not job_files:
        print(f"Error: No job files found matching {pattern}")
        sys.exit(1)

    print(f"Found {len(job_files)} job files")

    # Track found jobs
    expected_jobs: Set[int] = set(range(total_jobs))
    found_jobs: Set[int] = set()

    # Statistics
    total_d5_configs = 0
    all_results: List[Dict] = []

    for job_file in job_files:
        # Extract job ID from filename (d5_job_XXX.csv)
        basename = os.path.basename(job_file)
        try:
            # Handle both d5_job_000.csv and d5_job_0.csv formats
            job_id_str = basename.replace("d5_job_", "").replace(".csv", "")
            job_id = int(job_id_str)
            found_jobs.add(job_id)
        except (IndexError, ValueError) as e:
            print(f"Warning: Could not parse job ID from {basename}: {e}")
            continue

        # Read job results
        try:
            with open(job_file, "r") as f:
                reader = csv.DictReader(f)
                job_count = 0
                for row in reader:
                    all_results.append(row)
                    job_count += 1

                total_d5_configs += job_count

                if verbose:
                    print(f"  Job {job_id:3d}: {job_count} distance-5 configs")

        except Exception as e:
            print(f"Error reading {job_file}: {e}")
            continue

    # Check for missing jobs
    missing_jobs = sorted(expected_jobs - found_jobs)
    extra_jobs = sorted(found_jobs - expected_jobs)

    if missing_jobs:
        print(f"\nWarning: Missing {len(missing_jobs)} job files:")
        if len(missing_jobs) <= 20:
            print(f"  Jobs: {missing_jobs}")
        else:
            print(f"  Jobs: {missing_jobs[:20]}... (and {len(missing_jobs) - 20} more)")

    if extra_jobs:
        print(f"\nNote: Found {len(extra_jobs)} unexpected job files: {extra_jobs[:10]}...")

    # Write combined output
    print(f"\nWriting {len(all_results)} distance-5 configurations to {output_file}")

    with open(output_file, "w", newline="") as f:
        if all_results:
            fieldnames = all_results[0].keys()
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(all_results)
        else:
            # Write header even if no results
            f.write("job_id,config_index,flag1_gaps,flag2_gaps,cnot_order,twist_gap,distance\n")

    # Summary statistics
    print("\n" + "=" * 60)
    print("COLLECTION SUMMARY")
    print("=" * 60)
    print(f"Job files processed: {len(found_jobs)}/{total_jobs}")
    print(f"Distance-5 configurations: {total_d5_configs:,}")
    print(f"Output file: {output_file}")

    if missing_jobs:
        print(f"\nMissing jobs that need resubmission: {len(missing_jobs)}")
        # Save missing job list for easy resubmission
        missing_file = output_file.replace(".csv", "_missing_jobs.txt")
        with open(missing_file, "w") as f:
            for job_id in missing_jobs:
                f.write(f"{job_id}\n")
        print(f"Missing job list saved to: {missing_file}")
        print(f"\nTo resubmit missing jobs, run:")
        print(f"  sbatch --array={','.join(map(str, missing_jobs[:50]))} d5_cpp_slurm_submit.sh")
        if len(missing_jobs) > 50:
            print(f"  (Note: Only first 50 shown, see {missing_file} for full list)")

    # Analyze results if we have any
    if all_results:
        print("\n" + "=" * 60)
        print("CONFIGURATION ANALYSIS")
        print("=" * 60)

        # Count by twist status
        standard_count = sum(1 for r in all_results if not r.get("twist_gap") or r["twist_gap"] == "")
        twisted_count = total_d5_configs - standard_count
        print(f"Standard (non-twisted): {standard_count:,}")
        print(f"Twisted: {twisted_count:,}")

        # Count unique flag patterns
        flag_patterns: Dict[str, int] = defaultdict(int)
        for r in all_results:
            pattern = f"{r['flag1_gaps']},{r['flag2_gaps']}"
            flag_patterns[pattern] += 1

        print(f"\nUnique flag patterns: {len(flag_patterns)}")
        print("\nTop 10 flag patterns:")
        sorted_patterns = sorted(flag_patterns.items(), key=lambda x: x[1], reverse=True)
        for i, (pattern, count) in enumerate(sorted_patterns[:10], 1):
            print(f"  {i}. {pattern}: {count:,}")


def main():
    parser = argparse.ArgumentParser(
        description="Collect D5 C++ exhaustive search results",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Collect results from cluster
  python collect_d5_cpp_results.py --input-dir /hpc/group/brownlab/jw927/results_cpp

  # Verbose output showing per-job counts
  python collect_d5_cpp_results.py --input-dir results_cpp -v

  # Custom output file
  python collect_d5_cpp_results.py --input-dir results_cpp --output my_results.csv
        """
    )
    parser.add_argument(
        "--input-dir",
        type=str,
        required=True,
        help="Directory containing job CSV files (d5_job_XXX.csv)"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="d5_distance5_configs.csv",
        help="Output CSV file (default: d5_distance5_configs.csv)"
    )
    parser.add_argument(
        "--total-jobs",
        type=int,
        default=800,
        help="Expected total number of jobs (default: 800)"
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Verbose output showing per-job counts"
    )

    args = parser.parse_args()

    collect_results(
        args.input_dir,
        args.output,
        args.total_jobs,
        args.verbose
    )


if __name__ == "__main__":
    main()
