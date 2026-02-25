"""
CLI for D5 Monte Carlo Simulation Pipeline

Subcommands:
    generate   - Generate multi-config batch JSON from a config CSV
    simulate   - Run a single simulation (wraps C++ d5_simulate)
    batch      - Generate batch JSONs + SLURM manifest for all (config, p) pairs
    collect    - Aggregate result CSVs into a summary with ranking
    plot       - Generate P_L vs p log-log plots from result CSVs

Usage:
    python -m stim_analysis.monte_carlo generate -i configs.csv -o batch.json --error-rates 0.001,0.005
    python -m stim_analysis.monte_carlo simulate -i batch.json --config-idx 0 -p 0.001 ...
    python -m stim_analysis.monte_carlo batch -i configs.csv --error-rates 0.001,0.005 --output-dir run1/
    python -m stim_analysis.monte_carlo collect --results-dir run1/results/ -o summary.csv
    python -m stim_analysis.monte_carlo plot --results-dir run1/results/ -o d5_results.png
"""

import argparse
import csv
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

from ..config_search.csv_handler import read_config_csv
from .schema_generator import (
    generate_batch_schema,
    generate_d5_schema,
    write_batch_schema,
    write_schema,
)


def _safe_twist_gap(val):
    """Convert pandas NaN/None twist_gap to Python None."""
    if val is None:
        return None
    try:
        if math.isnan(val):
            return None
    except (TypeError, ValueError):
        pass
    try:
        return int(val)
    except (TypeError, ValueError):
        return val


def _safe_config_index(val, fallback):
    """Convert CSV config_index to int, falling back to DataFrame row index."""
    if val is None:
        return fallback
    try:
        if math.isnan(val):
            return fallback
    except (TypeError, ValueError):
        pass
    try:
        return int(val)
    except (TypeError, ValueError):
        return fallback


def _configs_from_df(df):
    """Build a list of config dicts from a DataFrame."""
    configs = []
    for idx, row in df.iterrows():
        configs.append({
            "config_index": _safe_config_index(row.get("config_index", None), idx),
            "cnot_order": row["cnot_order"],
            "flag1_gaps": row["flag1_gaps"],
            "flag2_gaps": row["flag2_gaps"],
            "twist_gap": _safe_twist_gap(row.get("twist_gap", None)),
        })
    return configs


def _strip_thread_suffix(stem: str, p_val) -> str:
    """Remove trailing thread id from result stem without corrupting the p suffix.

    d5_simulate writes files as: <result_path><thread_id>.csv
    Example: d5_cfg123_p0.0010.csv -> base key d5_cfg123_p0.001
    """
    if "_p" in stem:
        prefix, post = stem.rsplit("_p", 1)
        matches = []
        for split_idx in range(1, len(post)):
            p_part = post[:split_idx]
            t_part = post[split_idx:]
            if not t_part.isdigit():
                continue
            try:
                if math.isclose(
                    float(p_part),
                    float(p_val),
                    rel_tol=1e-12,
                    abs_tol=1e-15,
                ):
                    matches.append((len(p_part), p_part))
            except (TypeError, ValueError):
                continue
        if matches:
            _, p_part = max(matches, key=lambda x: x[0])
            return f"{prefix}_p{p_part}"

    # Fallback for names using an explicit _t<thread> suffix.
    m = re.match(r"^(.*?)(?:_t)?\d+$", stem)
    return m.group(1) if m else stem


# ============================================================================
# generate: Config CSV → multi-config batch JSON
# ============================================================================

def cmd_generate(args):
    """Generate a multi-config batch JSON from a configuration CSV file."""
    df = read_config_csv(args.input)
    error_rates = [float(x) for x in args.error_rates.split(",")]

    start_index = args.start_index
    count = args.count

    configs = _configs_from_df(df)

    batch = generate_batch_schema(
        configs,
        error_rates=error_rates,
        start_index=start_index,
        count=count,
        source_csv=os.path.basename(args.input),
    )

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    write_batch_schema(batch, str(output_path))

    n_configs = len(batch["configs"])
    n_rates = len(error_rates)
    print(f"Batch JSON written: {output_path}")
    print(f"  {n_configs} configs x {n_rates} error rates = {n_configs * n_rates} simulation tasks")
    print(f"  Error rates: {error_rates}")
    print(f"  Source CSV: {args.input} (start={start_index}, count={count})")
    return 0


# ============================================================================
# simulate: Run single C++ simulation
# ============================================================================

def cmd_simulate(args):
    """Run a single d5_simulate instance (wraps the C++ executable)."""
    exe = args.executable
    if not os.path.isfile(exe):
        print(f"Error: executable not found at {exe}")
        return 1

    cmd = [
        exe,
        "-i", args.input,
        "-o", args.output,
        "-p", str(args.p),
        "-n", str(args.nshots),
        "-s", str(args.max_errors),
        "-a", args.time_decoder,
        "-j", str(args.threads),
        "-y", str(args.seed),
    ]

    if args.config_idx is not None:
        cmd.extend(["--config-idx", str(args.config_idx)])
    else:
        # Legacy mode: config params required on CLI
        if not args.cnot_order:
            print("Error: --cnot-order required in legacy mode (no --config-idx)")
            return 1
        cmd.extend([
            "--cnot-order", args.cnot_order,
            "--flag1-gaps", args.flag1_gaps,
            "--flag2-gaps", args.flag2_gaps,
            "--twist-gap", str(args.twist_gap),
        ])

    if args.mim:
        cmd.append("-m")

    print(f"Running: {' '.join(cmd)}")
    result = subprocess.run(cmd)
    return result.returncode


# ============================================================================
# batch: Generate batch JSONs + SLURM manifest
# ============================================================================

def cmd_batch(args):
    """Generate batch JSON files and a SLURM manifest for batch simulation."""
    df = read_config_csv(args.input)
    error_rates = [float(x) for x in args.error_rates.split(",")]

    output_dir = Path(args.output_dir)
    batches_dir = output_dir / "batches"
    results_dir = output_dir / "results"
    batches_dir.mkdir(parents=True, exist_ok=True)
    results_dir.mkdir(parents=True, exist_ok=True)

    # Build config list from CSV
    configs = _configs_from_df(df)

    start_index = args.start_index
    total_configs = len(configs) - start_index
    if args.count is not None:
        total_configs = min(args.count, total_configs)
    batch_size = args.batch_size

    manifest_rows = []
    batch_file_idx = 0

    for offset in range(0, total_configs, batch_size):
        chunk_start = start_index + offset
        chunk_count = min(batch_size, total_configs - offset)

        batch = generate_batch_schema(
            configs,
            error_rates=error_rates,
            start_index=chunk_start,
            count=chunk_count,
            source_csv=os.path.basename(args.input),
        )

        batch_filename = f"batch_{batch_file_idx:04d}.json"
        batch_path = batches_dir / batch_filename
        write_batch_schema(batch, str(batch_path))

        # Create manifest entries: one per (config_within_batch, error_rate)
        for cfg_idx in range(len(batch["configs"])):
            config_index = batch["configs"][cfg_idx].get("config_index", chunk_start + cfg_idx)
            for p in error_rates:
                result_name = f"d5_cfg{config_index}_p{p}"
                manifest_rows.append({
                    "task_id": len(manifest_rows),
                    "batch_file": str(batch_path),
                    "config_idx": cfg_idx,
                    "p": p,
                    "nshots": args.nshots,
                    "max_errors": args.max_errors,
                    "result_path": str(results_dir / result_name),
                })

        batch_file_idx += 1

    # Write manifest CSV
    manifest_path = output_dir / "manifest.csv"
    fieldnames = [
        "task_id",
        "batch_file",
        "config_idx",
        "p",
        "nshots",
        "max_errors",
        "result_path",
    ]
    with open(manifest_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        if manifest_rows:
            writer.writerows(manifest_rows)

    print(f"Batch generation complete:")
    print(f"  {batch_file_idx} batch files in {batches_dir}/")
    print(f"  {len(manifest_rows)} tasks in manifest: {manifest_path}")
    print(f"  Results will go to: {results_dir}/")
    if manifest_rows:
        print(f"\nTo submit to SLURM:")
        print(f"  sbatch --export=MANIFEST={manifest_path},PROJECT_DIR=$(pwd) "
              f"--array=0-{len(manifest_rows)-1} scripts/slurm_d5_simulate.sh")
    else:
        print("\nNo tasks were generated (empty manifest).")

    return 0


# ============================================================================
# collect: Aggregate results into summary
# ============================================================================

def cmd_collect(args):
    """Aggregate result CSVs into a ranked summary."""
    results_dir = Path(args.results_dir)

    # Find all result CSV files (d5_simulate outputs: <name><thread_id>.csv)
    csv_files = sorted(results_dir.glob("*.csv"))
    if not csv_files:
        print(f"No CSV files found in {results_dir}")
        return 1

    print(f"Found {len(csv_files)} result files")

    import pandas as pd
    records = []
    for f in csv_files:
        try:
            df = pd.read_csv(f, sep=";", on_bad_lines="warn", engine="c")
            df = df.apply(pd.to_numeric, errors="coerce")
            # Drop trailing empty column from semicolon-terminated lines
            if df.columns[-1].startswith("Unnamed"):
                df = df.drop(columns=[df.columns[-1]])
            required_cols = {"num_logical_error", "num_samples", "p"}
            if not required_cols.issubset(set(df.columns)):
                print(f"Warning: skipping non-result CSV {f.name}")
                continue
            for _, row in df.iterrows():
                p_val = row.get("p", 0)
                records.append({
                    "key": _strip_thread_suffix(f.stem, p_val),
                    "errors": row.get("num_logical_error", 0),
                    "samples": row.get("num_samples", 0),
                    "p": p_val,
                    "total_rounds": row.get("total_rounds", 0),
                })
        except Exception as e:
            print(f"Warning: could not parse {f}: {e}")

    if not records:
        print("No valid records found")
        return 1

    # Group by (config, p) while merging thread outputs
    from collections import defaultdict
    grouped = defaultdict(lambda: {"errors": 0, "samples": 0})
    for r in records:
        group_key = (r["key"], r["p"])
        g = grouped[group_key]
        g["errors"] += r["errors"]
        g["samples"] += r["samples"]

    # Compute logical error rates and rank
    summary = []
    for (key, p_val), g in grouped.items():
        p_l = g["errors"] / g["samples"] if g["samples"] > 0 else float("nan")
        summary.append({
            "config": key,
            "p": p_val,
            "errors": int(g["errors"]),
            "samples": int(g["samples"]),
            "p_logical": p_l,
        })

    summary.sort(key=lambda x: x["p_logical"])

    # Write output
    output_path = Path(args.output)
    with open(output_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["config", "p", "errors", "samples", "p_logical"])
        writer.writeheader()
        writer.writerows(summary)

    print(f"\nSummary written to {output_path}")
    print(f"Total configs: {len(summary)}")
    print(f"\nTop 10 by logical error rate:")
    for i, s in enumerate(summary[:10]):
        print(f"  {i+1}. {s['config']}: P_L = {s['p_logical']:.2e} "
              f"({s['errors']}/{s['samples']})")

    return 0


# ============================================================================
# plot: Generate P_L vs p plots
# ============================================================================

def cmd_plot(args):
    """Generate a log-log plot of P_L vs physical error rate p."""
    import numpy as np
    import pandas as pd

    # Collect CSV files
    csv_files = []
    if args.results_dir:
        results_dir = Path(args.results_dir)
        csv_files = sorted(results_dir.glob("*.csv"))
    if args.files:
        csv_files.extend([Path(f) for f in args.files])

    if not csv_files:
        print("Error: no CSV files found. Use --results-dir or --files.")
        return 1

    # Read and aggregate all data
    records = []
    for f in csv_files:
        try:
            df = pd.read_csv(f, sep=";", on_bad_lines="warn", engine="c")
            df = df.apply(pd.to_numeric, errors="coerce")
            if df.columns[-1].startswith("Unnamed"):
                df = df.drop(columns=[df.columns[-1]])
            for _, row in df.iterrows():
                records.append({
                    "p": row.get("p", 0),
                    "errors": row.get("num_logical_error", 0),
                    "samples": row.get("num_samples", 0),
                })
        except Exception as e:
            print(f"Warning: could not parse {f}: {e}")

    if not records:
        print("No valid data found")
        return 1

    df_all = pd.DataFrame(records)
    grouped = df_all.groupby("p").agg({"errors": "sum", "samples": "sum"}).reset_index()
    grouped["p_l"] = grouped["errors"] / grouped["samples"]
    grouped = grouped[grouped["samples"] > 0].sort_values("p")

    print(f"Data points ({len(grouped)} error rates):")
    for _, row in grouped.iterrows():
        print(f"  p={row['p']:.2e}: P_L={row['p_l']:.4e} "
              f"({int(row['errors'])}/{int(row['samples'])})")

    # Confidence intervals
    lows, highs = [], []
    try:
        import sinter
        for _, row in grouped.iterrows():
            low, high = sinter.fit_binomial(
                num_shots=int(row["samples"]),
                num_hits=int(row["errors"]),
                max_likelihood_factor=1e3,
            )
            lows.append(low)
            highs.append(high)
    except ImportError:
        print("Note: sinter not available, skipping confidence intervals")
        for _, row in grouped.iterrows():
            lows.append(row["p_l"])
            highs.append(row["p_l"])

    # Plot
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(8, 6))

    ps = grouped["p"].values
    p_ls = grouped["p_l"].values

    ax.errorbar(
        ps, p_ls,
        yerr=[p_ls - np.array(lows), np.array(highs) - p_ls],
        fmt="o-", capsize=3, markersize=5, label="D5 (4.8.8)",
    )

    # Reference line P_L = 2p/3
    p_ref = np.logspace(np.log10(ps.min() * 0.5), np.log10(ps.max() * 2), 100)
    ax.plot(p_ref, 2.0 / 3.0 * p_ref, "k--", alpha=0.5, label=r"$P_L = 2p/3$")

    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Physical error rate (p)")
    ax.set_ylabel("Logical error rate ($P_L$)")
    ax.set_title(args.title or "D5 Monte Carlo: $P_L$ vs $p$")
    ax.legend()
    ax.grid(True, which="both", alpha=0.3)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(str(output_path), dpi=150, bbox_inches="tight")
    plt.close(fig)

    abs_path = output_path.resolve()
    print(f"\nPlot saved: {abs_path}")
    return 0


# ============================================================================
# Main Entry Point
# ============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="D5 Monte Carlo Simulation Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    # Generate batch JSON for first 100 configs at multiple error rates
    python -m stim_analysis.monte_carlo generate -i d5_distance5_configs.csv \\
        -o batch.json --error-rates 0.001,0.005,0.01 --count 100

    # Run single simulation from batch JSON
    python -m stim_analysis.monte_carlo simulate -i batch.json --config-idx 0 \\
        -p 0.001 -o results/test -n 100000

    # Generate batch files + SLURM manifest
    python -m stim_analysis.monte_carlo batch -i d5_distance5_configs.csv \\
        --error-rates 0.001,0.005 --output-dir run1/ --batch-size 100

    # Collect and rank results
    python -m stim_analysis.monte_carlo collect --results-dir run1/results/ -o summary.csv

    # Plot P_L vs p
    python -m stim_analysis.monte_carlo plot --results-dir run1/results/ -o d5_results.png
        """,
    )

    subparsers = parser.add_subparsers(dest="command", help="Command to run")

    # --- generate ---
    gen_parser = subparsers.add_parser("generate",
                                        help="Generate multi-config batch JSON from config CSV")
    gen_parser.add_argument("-i", "--input", required=True,
                            help="Input CSV file with D5 configurations")
    gen_parser.add_argument("-o", "--output", required=True,
                            help="Output batch JSON file path")
    gen_parser.add_argument("--error-rates", required=True,
                            help="Comma-separated physical error rates (e.g., 0.001,0.005)")
    gen_parser.add_argument("--start-index", type=int, default=0,
                            help="Starting index in CSV (default: 0)")
    gen_parser.add_argument("--count", type=int, default=None,
                            help="Number of configs to process (default: all)")
    gen_parser.set_defaults(func=cmd_generate)

    # --- simulate ---
    sim_parser = subparsers.add_parser("simulate", help="Run a single C++ simulation")
    sim_parser.add_argument("-i", "--input", required=True,
                            help="JSON schema file (batch or single-config)")
    sim_parser.add_argument("-o", "--output", required=True,
                            help="Output file prefix")
    sim_parser.add_argument("--config-idx", type=int, default=None,
                            help="Config index in batch JSON (omit for legacy single-config)")
    sim_parser.add_argument("--cnot-order",
                            help="CNOT ordering (legacy mode, comma-separated)")
    sim_parser.add_argument("--flag1-gaps",
                            help="Flag 1 gaps (legacy mode, comma-separated)")
    sim_parser.add_argument("--flag2-gaps",
                            help="Flag 2 gaps (legacy mode, comma-separated)")
    sim_parser.add_argument("--twist-gap", type=int, default=-1,
                            help="Twist gap (-1 for standard)")
    sim_parser.add_argument("-p", type=float, required=True,
                            help="Physical error rate")
    sim_parser.add_argument("-n", "--nshots", type=int, default=100000,
                            help="Number of shots (default: 100000)")
    sim_parser.add_argument("-s", "--max-errors", type=int, default=1000,
                            help="Max errors for early exit (default: 1000)")
    sim_parser.add_argument("-a", "--time-decoder",
                            default="twotail2.sfa.delta_flags.exit_early",
                            help="Time decoder (default: twotail2.sfa.delta_flags.exit_early)")
    sim_parser.add_argument("-j", "--threads", type=int, default=1,
                            help="Number of threads (default: 1)")
    sim_parser.add_argument("-y", "--seed", type=int, default=-1,
                            help="RNG seed (-1 for random)")
    sim_parser.add_argument("-m", "--mim", action="store_true",
                            help="Enable meet-in-the-middle")
    sim_parser.add_argument("--executable", default="./build/d5_simulate",
                            help="Path to d5_simulate binary")
    sim_parser.set_defaults(func=cmd_simulate)

    # --- batch ---
    batch_parser = subparsers.add_parser("batch",
                                         help="Generate batch JSONs + SLURM manifest")
    batch_parser.add_argument("-i", "--input", required=True,
                              help="Input CSV with D5 configurations")
    batch_parser.add_argument("--error-rates", required=True,
                              help="Comma-separated error rates")
    batch_parser.add_argument("--output-dir", required=True,
                              help="Output directory for batches, manifest, results")
    batch_parser.add_argument("--batch-size", type=int, default=100,
                              help="Configs per batch JSON file (default: 100)")
    batch_parser.add_argument("--start-index", type=int, default=0,
                              help="Starting config index (default: 0)")
    batch_parser.add_argument("--count", type=int, default=None,
                              help="Number of configs (default: all)")
    batch_parser.add_argument("-n", "--nshots", type=int, default=100000,
                              help="Shots per task (default: 100000)")
    batch_parser.add_argument("-s", "--max-errors", type=int, default=100,
                              help="Max errors per task (default: 100)")
    batch_parser.set_defaults(func=cmd_batch)

    # --- collect ---
    collect_parser = subparsers.add_parser("collect",
                                           help="Aggregate results into ranked summary")
    collect_parser.add_argument("--results-dir", required=True,
                                help="Directory with result CSV files")
    collect_parser.add_argument("-o", "--output", required=True,
                                help="Output summary CSV path")
    collect_parser.set_defaults(func=cmd_collect)

    # --- plot ---
    plot_parser = subparsers.add_parser("plot",
                                        help="Generate P_L vs p log-log plot")
    plot_parser.add_argument("--results-dir",
                             help="Directory with result CSV files")
    plot_parser.add_argument("--files", nargs="+",
                             help="Explicit list of result CSV files")
    plot_parser.add_argument("-o", "--output", default="d5_results.png",
                             help="Output image path (default: d5_results.png)")
    plot_parser.add_argument("--title",
                             help="Plot title")
    plot_parser.set_defaults(func=cmd_plot)

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 1

    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
