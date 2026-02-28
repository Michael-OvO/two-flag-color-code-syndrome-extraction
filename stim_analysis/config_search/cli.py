"""
Unified Command-Line Interface for Configuration Search

Usage:
    python -m stim_analysis.config_search merge --distance 7 --input-dir ./results --output merged.csv
    python -m stim_analysis.config_search analyze --input merged.csv --report report.txt
    python -m stim_analysis.config_search verify --input configs.csv --distance 7 --workers 16
    python -m stim_analysis.config_search compare --cpp results_cpp.csv --python results_py.csv
"""

import argparse
import json
import sys
from pathlib import Path

from .analyzer import compare_configs, full_analysis_report
from .code_config import get_config, list_supported_distances
from .csv_handler import merge_job_csvs, read_config_csv
from .verifier import (
    compare_results,
    supported_verification_distances,
    verify_configs_parallel,
    verify_cpp_only_configs,
)


def cmd_merge(args):
    """Merge job CSV files."""
    print(f"Merging {args.distance} job files from {args.input_dir}")

    df, stats = merge_job_csvs(
        input_dir=args.input_dir,
        output_path=args.output,
        distance=args.distance,
        total_jobs=args.total_jobs,
        validate=not args.no_validate,
    )

    if args.stats:
        stats_path = Path(args.output).with_suffix(".stats.json")
        with open(stats_path, "w") as f:
            json.dump(stats, f, indent=2)
        print(f"Stats saved to {stats_path}")

    return 0


def cmd_analyze(args):
    """Analyze configuration CSV."""
    print(f"Analyzing {args.input}")

    df = read_config_csv(args.input)
    report = full_analysis_report(df)

    if args.report:
        with open(args.report, "w") as f:
            f.write(report)
        print(f"Report saved to {args.report}")
    else:
        print(report)

    return 0


def cmd_verify(args):
    """Verify configurations using Stim."""
    print(f"Verifying configurations from {args.input}")

    df = read_config_csv(args.input)
    configs = df.to_dict("records")

    if args.limit:
        configs = configs[:args.limit]

    results = verify_configs_parallel(
        configs=configs,
        distance=args.distance,
        workers=args.workers,
    )

    results.to_csv(args.output, index=False)
    print(f"Results saved to {args.output}")

    return 0


def cmd_compare(args):
    """Compare C++ and Python results."""
    print(f"Comparing {args.cpp} vs {args.python}")

    result = compare_results(args.cpp, args.python)

    if args.output:
        with open(args.output, "w") as f:
            json.dump(result, f, indent=2, default=str)
        print(f"Comparison saved to {args.output}")

    if args.verify_cpp_only and result["cpp_only"] > 0:
        print(f"\nVerifying {result['cpp_only']} C++-only configurations...")
        verify_cpp_only_configs(
            cpp_csv=args.cpp,
            python_csv=args.python,
            distance=args.distance,
            output_csv=args.verify_output or "cpp_only_verified.csv",
            workers=args.workers,
            limit=args.limit,
        )

    return 0


def cmd_diff(args):
    """Compare two configuration CSV files."""
    print(f"Comparing {args.file1} vs {args.file2}")

    df1 = read_config_csv(args.file1)
    df2 = read_config_csv(args.file2)

    label1 = args.label1 or Path(args.file1).stem
    label2 = args.label2 or Path(args.file2).stem

    report = compare_configs(df1, df2, label1, label2)

    if args.output:
        with open(args.output, "w") as f:
            f.write(report)
        print(f"Report saved to {args.output}")
    else:
        print(report)

    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Unified Configuration Search & Analysis Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    # Merge job outputs
    python -m stim_analysis.config_search merge -d 7 -i ./results -o merged.csv

    # Analyze results
    python -m stim_analysis.config_search analyze -i merged.csv -r report.txt

    # Verify configs
    python -m stim_analysis.config_search verify -i configs.csv -d 7 -w 16 -o verified.csv

    # Compare C++ vs Python
    python -m stim_analysis.config_search compare --cpp cpp.csv --python py.csv
        """,
    )

    subparsers = parser.add_subparsers(dest="command", help="Command to run")

    # Merge command
    merge_parser = subparsers.add_parser("merge", help="Merge job CSV files")
    merge_parser.add_argument("-d", "--distance", type=int, required=True,
                              choices=list_supported_distances(),
                              help="Code distance (5, 7, or 9)")
    merge_parser.add_argument("-i", "--input-dir", required=True,
                              help="Directory containing job CSV files")
    merge_parser.add_argument("-o", "--output", required=True,
                              help="Output merged CSV path")
    merge_parser.add_argument("-t", "--total-jobs", type=int, default=400,
                              help="Expected number of jobs (default: 400)")
    merge_parser.add_argument("--no-validate", action="store_true",
                              help="Skip validation of job completeness")
    merge_parser.add_argument("--stats", action="store_true",
                              help="Save statistics to JSON file")
    merge_parser.set_defaults(func=cmd_merge)

    # Analyze command
    analyze_parser = subparsers.add_parser("analyze", help="Analyze configuration CSV")
    analyze_parser.add_argument("-i", "--input", required=True,
                                help="Input CSV file")
    analyze_parser.add_argument("-r", "--report",
                                help="Output report file (default: print to stdout)")
    analyze_parser.set_defaults(func=cmd_analyze)

    # Verify command
    verify_parser = subparsers.add_parser("verify", help="Verify configurations using Stim")
    verify_parser.add_argument("-i", "--input", required=True,
                               help="Input CSV file with configurations")
    verify_parser.add_argument("-d", "--distance", type=int, required=True,
                               choices=supported_verification_distances(),
                               help=f"Code distance for Python verification "
                                    f"(supported: {supported_verification_distances()})")
    verify_parser.add_argument("-o", "--output", default="verified.csv",
                               help="Output CSV path (default: verified.csv)")
    verify_parser.add_argument("-w", "--workers", type=int, default=16,
                               help="Number of parallel workers (default: 16)")
    verify_parser.add_argument("-l", "--limit", type=int,
                               help="Limit number of configs to verify")
    verify_parser.set_defaults(func=cmd_verify)

    # Compare command
    compare_parser = subparsers.add_parser("compare", help="Compare C++ and Python results")
    compare_parser.add_argument("--cpp", required=True,
                                help="C++ results CSV")
    compare_parser.add_argument("--python", required=True,
                                help="Python results CSV")
    compare_parser.add_argument("-o", "--output",
                                help="Output comparison JSON")
    compare_parser.add_argument("-d", "--distance", type=int, default=5,
                                choices=supported_verification_distances(),
                                help=f"Code distance for Python verification "
                                     f"(default: 5, supported: {supported_verification_distances()})")
    compare_parser.add_argument("--verify-cpp-only", action="store_true",
                                help="Verify C++-only configs with Stim")
    compare_parser.add_argument("--verify-output", default="cpp_only_verified.csv",
                                help="Output for verified C++-only configs")
    compare_parser.add_argument("-w", "--workers", type=int, default=16,
                                help="Workers for verification (default: 16)")
    compare_parser.add_argument("-l", "--limit", type=int,
                                help="Limit verification count")
    compare_parser.set_defaults(func=cmd_compare)

    # Diff command
    diff_parser = subparsers.add_parser("diff", help="Compare two configuration CSV files")
    diff_parser.add_argument("file1", help="First CSV file")
    diff_parser.add_argument("file2", help="Second CSV file")
    diff_parser.add_argument("--label1", help="Label for first file (default: filename)")
    diff_parser.add_argument("--label2", help="Label for second file (default: filename)")
    diff_parser.add_argument("-o", "--output", help="Output report file (default: print to stdout)")
    diff_parser.set_defaults(func=cmd_diff)

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 1

    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
