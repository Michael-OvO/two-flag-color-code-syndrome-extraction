"""
CSV Handler for Configuration Search Results

Provides standardized I/O for reading, writing, and merging CSV result files
from exhaustive search jobs.
"""

import ast
import glob
import os
import re
from pathlib import Path
from typing import List, Optional, Tuple, Union

import pandas as pd

from .code_config import get_config

# Standardized CSV columns for all distances
COLUMNS = [
    "job_id",
    "config_index",
    "flag1_gaps",
    "flag2_gaps",
    "cnot_order",
    "twist_gap",
    "distance",
]


def parse_array_column(s: str) -> List[int]:
    """Parse a string representation of an array like '[0, 2]' to list.

    Args:
        s: String representation of array

    Returns:
        List of integers
    """
    if pd.isna(s) or s == "":
        return []
    try:
        return ast.literal_eval(s)
    except (ValueError, SyntaxError):
        # Handle format "[0, 2]" without proper Python list syntax
        s = s.strip()
        if s.startswith("[") and s.endswith("]"):
            s = s[1:-1]
        return [int(x.strip()) for x in s.split(",") if x.strip()]


def parse_twist_gap(val) -> Optional[int]:
    """Parse twist_gap value which may be empty or integer.

    Args:
        val: Value from CSV (may be empty string, NaN, or integer)

    Returns:
        Integer twist_gap or None if not set (standard config)
    """
    if pd.isna(val) or val == "" or val == -1:
        return None
    return int(val)


def read_config_csv(
    path: Union[str, Path],
    parse_arrays: bool = True,
) -> pd.DataFrame:
    """Read a configuration CSV file.

    Args:
        path: Path to CSV file
        parse_arrays: If True, parse array columns to lists

    Returns:
        DataFrame with configuration data
    """
    df = pd.read_csv(path)

    if parse_arrays:
        for col in ["flag1_gaps", "flag2_gaps", "cnot_order"]:
            if col in df.columns:
                df[col] = df[col].apply(parse_array_column)

    if "twist_gap" in df.columns:
        df["twist_gap"] = df["twist_gap"].apply(parse_twist_gap)

    return df


def write_config_csv(
    df: pd.DataFrame,
    path: Union[str, Path],
    format_arrays: bool = True,
) -> None:
    """Write a configuration DataFrame to CSV.

    Args:
        df: DataFrame with configuration data
        path: Output path
        format_arrays: If True, format list columns as strings
    """
    df_out = df.copy()

    if format_arrays:
        for col in ["flag1_gaps", "flag2_gaps", "cnot_order"]:
            if col in df_out.columns:
                df_out[col] = df_out[col].apply(
                    lambda x: str(list(x)) if isinstance(x, (list, tuple)) else x
                )

    # Handle twist_gap: write as empty string if None
    if "twist_gap" in df_out.columns:
        df_out["twist_gap"] = df_out["twist_gap"].apply(
            lambda x: "" if x is None else x
        )

    df_out.to_csv(path, index=False)


def merge_job_csvs(
    input_dir: Union[str, Path],
    output_path: Union[str, Path],
    distance: int,
    total_jobs: int = 800,
    validate: bool = True,
) -> Tuple[pd.DataFrame, dict]:
    """Merge multiple job CSV files into a single output file.

    Args:
        input_dir: Directory containing job CSV files
        output_path: Path for merged output file
        distance: Code distance (5, 7, or 9) for file pattern
        total_jobs: Expected number of jobs
        validate: If True, check for missing jobs

    Returns:
        Tuple of (merged DataFrame, statistics dict)
    """
    config = get_config(distance)
    pattern = f"{config.output_prefix}_job_*.csv"
    job_files = sorted(glob.glob(os.path.join(input_dir, pattern)))

    stats = {
        "total_jobs_expected": total_jobs,
        "total_jobs_found": len(job_files),
        "missing_jobs": [],
        "total_configs": 0,
        "distance_distribution": {},
    }

    if validate:
        # Extract job IDs from filenames
        found_jobs = set()
        job_pattern = re.compile(rf"{config.output_prefix}_job_(\d+)\.csv")
        for f in job_files:
            match = job_pattern.search(os.path.basename(f))
            if match:
                found_jobs.add(int(match.group(1)))

        expected_jobs = set(range(total_jobs))
        stats["missing_jobs"] = sorted(expected_jobs - found_jobs)

        if stats["missing_jobs"]:
            print(f"Warning: Missing {len(stats['missing_jobs'])} job files")
            if len(stats["missing_jobs"]) <= 10:
                print(f"  Missing: {stats['missing_jobs']}")

    # Merge all files
    dfs = []
    for f in job_files:
        try:
            df = pd.read_csv(f)
            dfs.append(df)
        except Exception as e:
            print(f"Error reading {f}: {e}")

    if not dfs:
        raise ValueError(f"No valid CSV files found in {input_dir}")

    merged = pd.concat(dfs, ignore_index=True)
    stats["total_configs"] = len(merged)

    # Calculate distance distribution
    if "distance" in merged.columns:
        stats["distance_distribution"] = merged["distance"].value_counts().to_dict()

    # Write merged file
    merged.to_csv(output_path, index=False)
    print(f"Merged {len(dfs)} files -> {output_path}")
    print(f"Total configurations: {stats['total_configs']}")

    return merged, stats


def get_config_signature(row: pd.Series) -> Tuple:
    """Create a hashable signature for a configuration row.

    Args:
        row: DataFrame row with flag1_gaps, flag2_gaps, cnot_order, twist_gap

    Returns:
        Tuple signature for comparison/deduplication
    """
    flag1 = tuple(row["flag1_gaps"]) if isinstance(row["flag1_gaps"], list) else row["flag1_gaps"]
    flag2 = tuple(row["flag2_gaps"]) if isinstance(row["flag2_gaps"], list) else row["flag2_gaps"]
    cnot = tuple(row["cnot_order"]) if isinstance(row["cnot_order"], list) else row["cnot_order"]
    twist = row.get("twist_gap", None)

    return (flag1, flag2, cnot, twist)


def configs_to_signatures(df: pd.DataFrame) -> set:
    """Convert DataFrame of configurations to set of signatures.

    Args:
        df: DataFrame with configuration columns

    Returns:
        Set of tuple signatures
    """
    signatures = set()
    for _, row in df.iterrows():
        signatures.add(get_config_signature(row))
    return signatures
