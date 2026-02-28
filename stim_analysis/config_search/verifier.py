"""
Configuration Verification

Verifies configurations using Stim-based distance calculation.
Supports parallel verification and comparison between C++ and Python results.
"""

import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from typing import Dict, List, Optional, Tuple

import pandas as pd

from .code_config import get_config
from .csv_handler import configs_to_signatures, parse_array_column, read_config_csv


def supported_verification_distances() -> List[int]:
    """Distances supported by Python-side Stim verification."""
    return [5]


def _compute_distance_stim(
    cnot_order: List[int],
    flag1_gaps: List[int],
    flag2_gaps: List[int],
    twist_gap: Optional[int],
    distance: int,
) -> Tuple[int, str]:
    """Compute distance using Stim (internal worker function).

    Args:
        cnot_order: CNOT ordering [0-7]
        flag1_gaps: Flag 1 gap positions [start, end]
        flag2_gaps: Flag 2 gap positions [start, end]
        twist_gap: Twist gap position or None
        distance: Target code distance (currently only 5 is implemented)

    Returns:
        Tuple of (computed_distance, error_message)
    """
    try:
        if distance not in supported_verification_distances():
            raise NotImplementedError(
                f"Verification for distance {distance} is not implemented. "
                f"Supported distances: {supported_verification_distances()}"
            )
        from ..analysis.d5_flag_cnot_search import test_single_configuration
        result = test_single_configuration(
            flag_positions=flag1_gaps + flag2_gaps,
            cnot_order=cnot_order,
            twist_gap=twist_gap if twist_gap is not None else -1,
        )
        return result["distance"], ""
    except Exception as e:
        return -1, str(e)


def verify_single_config(
    config: Dict,
    distance: int,
) -> Dict:
    """Verify a single configuration.

    Args:
        config: Dict with flag1_gaps, flag2_gaps, cnot_order, twist_gap
        distance: Code distance (currently only 5 is implemented)

    Returns:
        Dict with verification results
    """
    flag1 = config.get("flag1_gaps", [])
    flag2 = config.get("flag2_gaps", [])
    cnot = config.get("cnot_order", [])
    twist = config.get("twist_gap")

    if isinstance(flag1, str):
        flag1 = parse_array_column(flag1)
    if isinstance(flag2, str):
        flag2 = parse_array_column(flag2)
    if isinstance(cnot, str):
        cnot = parse_array_column(cnot)

    computed_dist, error = _compute_distance_stim(
        list(cnot), list(flag1), list(flag2), twist, distance
    )

    return {
        "flag1_gaps": flag1,
        "flag2_gaps": flag2,
        "cnot_order": cnot,
        "twist_gap": twist,
        "computed_distance": computed_dist,
        "error": error,
    }


def _verify_worker(args: Tuple) -> Dict:
    """Worker function for parallel verification."""
    idx, config, distance = args
    result = verify_single_config(config, distance)
    result["index"] = idx
    return result


def verify_configs_parallel(
    configs: List[Dict],
    distance: int,
    workers: int = 16,
    progress_interval: int = 100,
) -> pd.DataFrame:
    """Verify multiple configurations in parallel.

    Args:
        configs: List of config dicts
        distance: Code distance (currently only 5 is implemented)
        workers: Number of parallel workers
        progress_interval: Print progress every N configs

    Returns:
        DataFrame with verification results
    """
    total = len(configs)
    print(f"Verifying {total} configurations with {workers} workers...")

    results = []
    start_time = time.time()
    completed = 0

    with ProcessPoolExecutor(max_workers=workers) as executor:
        # Submit all jobs
        futures = {
            executor.submit(_verify_worker, (i, c, distance)): i
            for i, c in enumerate(configs)
        }

        # Collect results
        for future in as_completed(futures):
            result = future.result()
            results.append(result)
            completed += 1

            if completed % progress_interval == 0:
                elapsed = time.time() - start_time
                rate = completed / elapsed
                eta = (total - completed) / rate if rate > 0 else 0
                print(f"Progress: {completed}/{total} ({100*completed/total:.1f}%) "
                      f"| Rate: {rate:.1f}/s | ETA: {eta:.0f}s")

    # Sort by original index
    results.sort(key=lambda x: x["index"])

    elapsed = time.time() - start_time
    print(f"Completed {total} verifications in {elapsed:.1f}s ({total/elapsed:.1f}/s)")

    return pd.DataFrame(results)


def compare_results(
    cpp_csv: str,
    python_csv: str,
    parse_arrays: bool = True,
) -> Dict:
    """Compare C++ and Python exhaustive search results.

    Args:
        cpp_csv: Path to C++ results CSV
        python_csv: Path to Python results CSV
        parse_arrays: Parse array columns to tuples for comparison

    Returns:
        Dict with comparison results
    """
    print(f"Loading C++ results from {cpp_csv}...")
    cpp_df = read_config_csv(cpp_csv, parse_arrays=parse_arrays)
    print(f"  {len(cpp_df)} configurations")

    print(f"Loading Python results from {python_csv}...")
    py_df = read_config_csv(python_csv, parse_arrays=parse_arrays)
    print(f"  {len(py_df)} configurations")

    # Create signatures
    cpp_sigs = configs_to_signatures(cpp_df)
    py_sigs = configs_to_signatures(py_df)

    # Set operations
    both = cpp_sigs & py_sigs
    cpp_only = cpp_sigs - py_sigs
    py_only = py_sigs - cpp_sigs

    result = {
        "cpp_total": len(cpp_df),
        "python_total": len(py_df),
        "cpp_unique_configs": len(cpp_sigs),
        "python_unique_configs": len(py_sigs),
        "in_both": len(both),
        "cpp_only": len(cpp_only),
        "python_only": len(py_only),
        "cpp_only_pct": 100.0 * len(cpp_only) / len(cpp_sigs) if cpp_sigs else 0,
        "python_only_pct": 100.0 * len(py_only) / len(py_sigs) if py_sigs else 0,
    }

    print("\nComparison Results:")
    print(f"  In both:      {result['in_both']:,}")
    print(f"  C++ only:     {result['cpp_only']:,} ({result['cpp_only_pct']:.2f}%)")
    print(f"  Python only:  {result['python_only']:,} ({result['python_only_pct']:.2f}%)")

    # Sample some C++-only configs for inspection
    if cpp_only:
        result["cpp_only_samples"] = list(cpp_only)[:10]

    if py_only:
        result["python_only_samples"] = list(py_only)[:10]

    return result


def verify_cpp_only_configs(
    cpp_csv: str,
    python_csv: str,
    distance: int,
    output_csv: str,
    workers: int = 16,
    limit: Optional[int] = None,
) -> pd.DataFrame:
    """Verify configurations that appear only in C++ results.

    Args:
        cpp_csv: Path to C++ results CSV
        python_csv: Path to Python results CSV
        distance: Code distance
        output_csv: Path for verification output
        workers: Number of parallel workers
        limit: Maximum configs to verify (None for all)

    Returns:
        DataFrame with verification results
    """
    # Load and compare
    cpp_df = read_config_csv(cpp_csv)
    py_df = read_config_csv(python_csv)

    py_sigs = configs_to_signatures(py_df)

    # Find C++-only configs
    cpp_only = []
    for _, row in cpp_df.iterrows():
        sig = (
            tuple(row["flag1_gaps"]),
            tuple(row["flag2_gaps"]),
            tuple(row["cnot_order"]),
            row.get("twist_gap"),
        )
        if sig not in py_sigs:
            cpp_only.append({
                "flag1_gaps": row["flag1_gaps"],
                "flag2_gaps": row["flag2_gaps"],
                "cnot_order": row["cnot_order"],
                "twist_gap": row.get("twist_gap"),
                "cpp_distance": row.get("distance"),
            })

    print(f"Found {len(cpp_only)} C++-only configurations")

    if limit:
        cpp_only = cpp_only[:limit]
        print(f"Limited to {len(cpp_only)} for verification")

    # Verify
    results_df = verify_configs_parallel(cpp_only, distance, workers)

    # Add C++ distance for comparison
    for i, conf in enumerate(cpp_only):
        results_df.loc[i, "cpp_distance"] = conf.get("cpp_distance")

    # Save results
    results_df.to_csv(output_csv, index=False)
    print(f"Saved verification results to {output_csv}")

    # Summary
    if "computed_distance" in results_df.columns:
        matches = (results_df["computed_distance"] == results_df["cpp_distance"]).sum()
        print(f"\nMatches: {matches}/{len(results_df)} ({100*matches/len(results_df):.1f}%)")

    return results_df
