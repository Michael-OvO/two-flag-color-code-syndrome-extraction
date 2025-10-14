#!/usr/bin/env python3
"""
D5 Results Collection Script

Merges individual CSV files from 400 SLURM jobs into a single consolidated
results file and generates summary statistics.

Usage:
    python collect_d5_results.py --results-dir /path/to/results
"""

import argparse
import csv
import glob
import json
import os
import sys
from collections import defaultdict
from typing import Dict, List, Tuple


def validate_job_files(results_dir: str, expected_jobs: int = 400) -> Tuple[List[str], List[int]]:
    """
    Validate that all expected job output files exist.

    Args:
        results_dir: Directory containing job CSV files
        expected_jobs: Expected number of job files

    Returns:
        Tuple of (found_files, missing_job_ids)
    """
    pattern = os.path.join(results_dir, "d5_job_*.csv")
    found_files = sorted(glob.glob(pattern))

    # Extract job IDs from filenames
    found_job_ids = set()
    for filepath in found_files:
        basename = os.path.basename(filepath)
        # Extract job ID from d5_job_XXX.csv
        if basename.startswith("d5_job_") and basename.endswith(".csv"):
            job_id_str = basename[7:10]  # Extract XXX
            try:
                job_id = int(job_id_str)
                found_job_ids.add(job_id)
            except ValueError:
                print(f"Warning: Could not parse job ID from {basename}")

    expected_job_ids = set(range(expected_jobs))
    missing_job_ids = sorted(expected_job_ids - found_job_ids)

    return found_files, missing_job_ids


def merge_csv_files(input_files: List[str], output_file: str) -> Dict:
    """
    Merge multiple CSV files into a single file and collect statistics.

    Args:
        input_files: List of input CSV file paths
        output_file: Output merged CSV file path

    Returns:
        Dictionary with merge statistics
    """
    print(f"\nMerging {len(input_files)} files into {output_file}...")

    stats = {
        'total_configs': 0,
        'successful_configs': 0,
        'failed_configs': 0,
        'distance_distribution': defaultdict(int),
        'best_distance': 0,
        'best_configs': [],
        'total_time_ms': 0.0,
        'files_processed': 0
    }

    # Open output file
    with open(output_file, 'w', newline='') as outfile:
        writer = csv.writer(outfile)

        # Write header
        writer.writerow([
            'job_id',
            'config_index',
            'flag1_gaps',
            'flag2_gaps',
            'cnot_order',
            'distance',
            'execution_time_ms',
            'error_message'
        ])

        # Process each input file
        for i, input_file in enumerate(input_files):
            print(f"  Processing {os.path.basename(input_file)} ({i+1}/{len(input_files)})...", end='\r')

            try:
                with open(input_file, 'r') as infile:
                    reader = csv.reader(infile)
                    header = next(reader)  # Skip header

                    for row in reader:
                        if len(row) < 8:
                            continue

                        # Write to output
                        writer.writerow(row)

                        # Collect statistics
                        stats['total_configs'] += 1

                        try:
                            distance = int(row[5])
                            exec_time = float(row[6])
                            error_msg = row[7]

                            if error_msg or distance < 0:
                                stats['failed_configs'] += 1
                            else:
                                stats['successful_configs'] += 1
                                stats['distance_distribution'][distance] += 1
                                stats['total_time_ms'] += exec_time

                                # Track best configurations
                                if distance > stats['best_distance']:
                                    stats['best_distance'] = distance
                                    stats['best_configs'] = [(row[0], row[1], row[2], row[3], row[4])]
                                elif distance == stats['best_distance'] and stats['best_distance'] > 0:
                                    stats['best_configs'].append((row[0], row[1], row[2], row[3], row[4]))

                        except (ValueError, IndexError) as e:
                            print(f"\nWarning: Could not parse row in {input_file}: {e}")
                            continue

                stats['files_processed'] += 1

            except Exception as e:
                print(f"\nError processing {input_file}: {e}")
                continue

    print(f"\n  Merge complete: {stats['total_configs']:,} configurations written")

    return stats


def generate_summary_report(stats: Dict, output_file: str) -> None:
    """
    Generate a human-readable summary report.

    Args:
        stats: Statistics dictionary from merge operation
        output_file: Path to write summary report
    """
    with open(output_file, 'w') as f:
        f.write("=" * 80 + "\n")
        f.write("D5 WEIGHT-8 EXHAUSTIVE SEARCH - SUMMARY REPORT\n")
        f.write("=" * 80 + "\n\n")

        # Overview
        f.write("OVERVIEW\n")
        f.write("-" * 40 + "\n")
        f.write(f"Total configurations: {stats['total_configs']:,}\n")
        f.write(f"Successful evaluations: {stats['successful_configs']:,}\n")
        f.write(f"Failed evaluations: {stats['failed_configs']:,}\n")
        f.write(f"Success rate: {100 * stats['successful_configs'] / stats['total_configs']:.2f}%\n")
        f.write(f"Files processed: {stats['files_processed']}\n\n")

        # Performance
        f.write("PERFORMANCE\n")
        f.write("-" * 40 + "\n")
        avg_time = stats['total_time_ms'] / stats['successful_configs'] if stats['successful_configs'] > 0 else 0
        f.write(f"Total execution time: {stats['total_time_ms'] / 3600000:.2f} hours\n")
        f.write(f"Average time per config: {avg_time:.2f} ms\n\n")

        # Distance distribution
        f.write("DISTANCE DISTRIBUTION\n")
        f.write("-" * 40 + "\n")
        if stats['distance_distribution']:
            for dist in sorted(stats['distance_distribution'].keys()):
                count = stats['distance_distribution'][dist]
                percentage = 100 * count / stats['successful_configs']
                f.write(f"  Distance {dist}: {count:,} ({percentage:.2f}%)\n")
        else:
            f.write("  No successful distance calculations\n")
        f.write("\n")

        # Best configurations
        f.write("BEST CONFIGURATIONS\n")
        f.write("-" * 40 + "\n")
        f.write(f"Best distance achieved: {stats['best_distance']}\n")
        f.write(f"Number of configs achieving best: {len(stats['best_configs']):,}\n")

        if stats['best_configs'] and len(stats['best_configs']) <= 20:
            f.write("\nBest configurations (showing all):\n")
            for job_id, config_idx, flag1, flag2, cnot in stats['best_configs']:
                f.write(f"  Job {job_id}, Index {config_idx}: "
                       f"flags=({flag1}, {flag2}), cnot={cnot}\n")
        elif len(stats['best_configs']) > 20:
            f.write(f"\nBest configurations (showing first 20 of {len(stats['best_configs']):,}):\n")
            for job_id, config_idx, flag1, flag2, cnot in stats['best_configs'][:20]:
                f.write(f"  Job {job_id}, Index {config_idx}: "
                       f"flags=({flag1}, {flag2}), cnot={cnot}\n")

        f.write("\n" + "=" * 80 + "\n")

    print(f"Summary report written to: {output_file}")


def save_json_statistics(stats: Dict, output_file: str) -> None:
    """
    Save statistics as JSON for programmatic access.

    Args:
        stats: Statistics dictionary
        output_file: Path to JSON output file
    """
    # Convert defaultdict to regular dict and handle non-serializable types
    json_stats = {
        'total_configs': stats['total_configs'],
        'successful_configs': stats['successful_configs'],
        'failed_configs': stats['failed_configs'],
        'distance_distribution': dict(stats['distance_distribution']),
        'best_distance': stats['best_distance'],
        'num_best_configs': len(stats['best_configs']),
        'best_configs': stats['best_configs'][:100],  # Limit to first 100
        'avg_execution_time_ms': stats['total_time_ms'] / stats['successful_configs'] if stats['successful_configs'] > 0 else 0,
        'files_processed': stats['files_processed']
    }

    with open(output_file, 'w') as f:
        json.dump(json_stats, f, indent=2)

    print(f"JSON statistics written to: {output_file}")


def main():
    parser = argparse.ArgumentParser(
        description="Collect and merge D5 exhaustive search results",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument('--results-dir', type=str,
                       default='/hpc/group/brownlab/jw927/results',
                       help='Directory containing job CSV files')
    parser.add_argument('--output', type=str,
                       default='d5_exhaustive_results.csv',
                       help='Output merged CSV file')
    parser.add_argument('--summary', type=str,
                       default='d5_summary_report.txt',
                       help='Output summary report file')
    parser.add_argument('--json', type=str,
                       default='d5_statistics.json',
                       help='Output JSON statistics file')
    parser.add_argument('--expected-jobs', type=int, default=400,
                       help='Expected number of jobs')

    args = parser.parse_args()

    print("=" * 80)
    print("D5 EXHAUSTIVE SEARCH - RESULTS COLLECTION")
    print("=" * 80)

    # Validate job files
    print(f"\nValidating job files in: {args.results_dir}")
    found_files, missing_job_ids = validate_job_files(args.results_dir, args.expected_jobs)

    print(f"Found {len(found_files)}/{args.expected_jobs} job files")

    if missing_job_ids:
        print(f"\nWARNING: Missing {len(missing_job_ids)} job files:")
        if len(missing_job_ids) <= 20:
            print(f"  Missing job IDs: {missing_job_ids}")
        else:
            print(f"  Missing job IDs (first 20): {missing_job_ids[:20]}")
            print(f"  ... and {len(missing_job_ids) - 20} more")

        response = input("\nContinue with available files? [y/N]: ")
        if response.lower() != 'y':
            print("Aborted.")
            sys.exit(1)

    if not found_files:
        print("\nERROR: No job files found!")
        sys.exit(1)

    # Merge files
    stats = merge_csv_files(found_files, args.output)

    print(f"\nMerged CSV written to: {args.output}")

    # Generate reports
    generate_summary_report(stats, args.summary)
    save_json_statistics(stats, args.json)

    # Final summary
    print("\n" + "=" * 80)
    print("COLLECTION COMPLETE")
    print("=" * 80)
    print(f"Total configurations: {stats['total_configs']:,}")
    print(f"Best distance: {stats['best_distance']}")
    print(f"Configurations achieving best: {len(stats['best_configs']):,}")
    print("=" * 80)


if __name__ == "__main__":
    main()
