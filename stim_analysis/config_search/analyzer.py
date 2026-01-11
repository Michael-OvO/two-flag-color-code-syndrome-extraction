"""
Configuration Analysis Functions

Provides statistical analysis of configuration search results including:
- Flag pattern analysis
- CNOT ordering analysis
- Twist distribution
- Distance distribution
- Duplicate detection
"""

from collections import Counter
from typing import Dict, List, Optional, Tuple

import pandas as pd

from .csv_handler import parse_array_column


def _ensure_parsed(df: pd.DataFrame, col: str) -> pd.Series:
    """Ensure a column contains parsed lists, not strings."""
    sample = df[col].iloc[0] if len(df) > 0 else None
    if isinstance(sample, str):
        return df[col].apply(parse_array_column)
    return df[col]


def analyze_flag_patterns(df: pd.DataFrame) -> Dict:
    """Analyze flag placement patterns.

    Args:
        df: DataFrame with flag1_gaps, flag2_gaps columns

    Returns:
        Dict with pattern analysis results
    """
    flag1 = _ensure_parsed(df, "flag1_gaps").apply(tuple)
    flag2 = _ensure_parsed(df, "flag2_gaps").apply(tuple)

    flag1_counts = Counter(flag1)
    flag2_counts = Counter(flag2)

    # Combined flag pair patterns
    combined = list(zip(flag1, flag2))
    combined_counts = Counter(combined)

    return {
        "flag1_unique": len(flag1_counts),
        "flag2_unique": len(flag2_counts),
        "combined_unique": len(combined_counts),
        "flag1_top10": flag1_counts.most_common(10),
        "flag2_top10": flag2_counts.most_common(10),
        "combined_top10": combined_counts.most_common(10),
    }


def analyze_cnot_patterns(df: pd.DataFrame) -> Dict:
    """Analyze CNOT ordering patterns.

    Args:
        df: DataFrame with cnot_order column

    Returns:
        Dict with CNOT pattern analysis
    """
    cnot = _ensure_parsed(df, "cnot_order").apply(tuple)
    cnot_counts = Counter(cnot)

    # Analyze position distributions
    position_counts = {i: Counter() for i in range(8)}
    for order in cnot:
        for pos, val in enumerate(order):
            position_counts[pos][val] += 1

    return {
        "unique_orderings": len(cnot_counts),
        "top10": cnot_counts.most_common(10),
        "position_distributions": {
            pos: dict(counts.most_common())
            for pos, counts in position_counts.items()
        },
    }


def analyze_twist_distribution(df: pd.DataFrame) -> Dict:
    """Analyze twist gap distribution.

    Args:
        df: DataFrame with twist_gap column

    Returns:
        Dict with twist analysis
    """
    if "twist_gap" not in df.columns:
        return {"error": "twist_gap column not found"}

    twist = df["twist_gap"]

    # Count standard (None/-1/empty) vs twisted
    standard_mask = twist.isna() | (twist == "") | (twist == -1)
    n_standard = standard_mask.sum()
    n_twisted = len(df) - n_standard

    # Distribution of twist gaps
    twisted_values = twist[~standard_mask]
    twist_counts = Counter(twisted_values)

    return {
        "total": len(df),
        "standard_count": int(n_standard),
        "twisted_count": int(n_twisted),
        "standard_pct": 100.0 * n_standard / len(df) if len(df) > 0 else 0,
        "twisted_pct": 100.0 * n_twisted / len(df) if len(df) > 0 else 0,
        "twist_gap_distribution": dict(twist_counts.most_common()),
    }


def analyze_distance_distribution(df: pd.DataFrame) -> Dict:
    """Analyze distance distribution.

    Args:
        df: DataFrame with distance column

    Returns:
        Dict with distance statistics
    """
    if "distance" not in df.columns:
        return {"error": "distance column not found"}

    dist_counts = df["distance"].value_counts().sort_index()

    return {
        "total": len(df),
        "distribution": {int(k): int(v) for k, v in dist_counts.items()},
        "percentages": {
            int(k): round(100.0 * v / len(df), 2)
            for k, v in dist_counts.items()
        },
        "min": int(df["distance"].min()),
        "max": int(df["distance"].max()),
        "mean": round(df["distance"].mean(), 2),
    }


def find_duplicates(df: pd.DataFrame) -> Dict:
    """Find duplicate configurations.

    Args:
        df: DataFrame with configuration columns

    Returns:
        Dict with duplicate analysis
    """
    # Convert all columns to strings for duplicate checking (handles list columns)
    df_str = df.copy()
    for col in df_str.columns:
        if df_str[col].dtype == object:
            df_str[col] = df_str[col].astype(str)

    # Check for exact row duplicates
    n_exact_dups = df_str.duplicated().sum()

    # Check for config duplicates (same flags+cnot, different job_id)
    config_cols = ["flag1_gaps", "flag2_gaps", "cnot_order", "twist_gap"]
    available_cols = [c for c in config_cols if c in df.columns]

    if available_cols:
        n_config_dups = df_str.duplicated(subset=available_cols).sum()
    else:
        n_config_dups = 0

    # Check for config_index duplicates
    n_index_dups = 0
    if "config_index" in df.columns:
        n_index_dups = df_str.duplicated(subset=["config_index"]).sum()

    return {
        "exact_row_duplicates": int(n_exact_dups),
        "config_duplicates": int(n_config_dups),
        "config_index_duplicates": int(n_index_dups),
        "unique_configs": len(df) - n_config_dups,
    }


def analyze_flag_cnot_correlation(df: pd.DataFrame) -> Dict:
    """Analyze correlation between flag patterns and CNOT orderings.

    Args:
        df: DataFrame with flag and cnot columns

    Returns:
        Dict with correlation analysis
    """
    flag1 = _ensure_parsed(df, "flag1_gaps").apply(tuple)
    flag2 = _ensure_parsed(df, "flag2_gaps").apply(tuple)
    cnot = _ensure_parsed(df, "cnot_order").apply(tuple)

    # Group by flag pattern, count unique CNOT orderings
    df_temp = pd.DataFrame({
        "flag_pattern": list(zip(flag1, flag2)),
        "cnot_order": cnot,
    })

    grouped = df_temp.groupby("flag_pattern")["cnot_order"].nunique()
    most_versatile = grouped.sort_values(ascending=False).head(10)

    return {
        "unique_flag_patterns": len(grouped),
        "most_versatile_patterns": [
            {"pattern": k, "unique_cnots": int(v)}
            for k, v in most_versatile.items()
        ],
        "avg_cnots_per_flag_pattern": round(grouped.mean(), 2),
    }


def full_analysis_report(df: pd.DataFrame) -> str:
    """Generate a comprehensive analysis report.

    Args:
        df: DataFrame with configuration data

    Returns:
        Formatted report string
    """
    lines = []
    lines.append("=" * 70)
    lines.append("CONFIGURATION ANALYSIS REPORT")
    lines.append("=" * 70)
    lines.append(f"\nTotal configurations: {len(df)}")

    # Distance distribution
    lines.append("\n" + "-" * 40)
    lines.append("DISTANCE DISTRIBUTION")
    lines.append("-" * 40)
    dist = analyze_distance_distribution(df)
    if "error" not in dist:
        for d, count in sorted(dist["distribution"].items()):
            pct = dist["percentages"][d]
            lines.append(f"  Distance {d}: {count:,} ({pct:.2f}%)")

    # Duplicates
    lines.append("\n" + "-" * 40)
    lines.append("DUPLICATE ANALYSIS")
    lines.append("-" * 40)
    dups = find_duplicates(df)
    lines.append(f"  Exact row duplicates: {dups['exact_row_duplicates']}")
    lines.append(f"  Config duplicates: {dups['config_duplicates']}")
    lines.append(f"  Index duplicates: {dups['config_index_duplicates']}")

    # Twist distribution
    lines.append("\n" + "-" * 40)
    lines.append("TWIST DISTRIBUTION")
    lines.append("-" * 40)
    twist = analyze_twist_distribution(df)
    if "error" not in twist:
        lines.append(f"  Standard (no twist): {twist['standard_count']:,} ({twist['standard_pct']:.2f}%)")
        lines.append(f"  Twisted: {twist['twisted_count']:,} ({twist['twisted_pct']:.2f}%)")
        if twist["twist_gap_distribution"]:
            lines.append("  Twist gap values:")
            for gap, count in sorted(twist["twist_gap_distribution"].items()):
                lines.append(f"    Gap {gap}: {count:,}")

    # Flag patterns
    lines.append("\n" + "-" * 40)
    lines.append("FLAG PATTERN ANALYSIS")
    lines.append("-" * 40)
    flags = analyze_flag_patterns(df)
    lines.append(f"  Unique flag1 patterns: {flags['flag1_unique']}")
    lines.append(f"  Unique flag2 patterns: {flags['flag2_unique']}")
    lines.append(f"  Unique combined patterns: {flags['combined_unique']}")
    lines.append("\n  Top 5 flag1 patterns:")
    for pattern, count in flags["flag1_top10"][:5]:
        lines.append(f"    {list(pattern)}: {count:,}")
    lines.append("\n  Top 5 flag2 patterns:")
    for pattern, count in flags["flag2_top10"][:5]:
        lines.append(f"    {list(pattern)}: {count:,}")

    # CNOT patterns
    lines.append("\n" + "-" * 40)
    lines.append("CNOT ORDERING ANALYSIS")
    lines.append("-" * 40)
    cnot = analyze_cnot_patterns(df)
    lines.append(f"  Unique orderings: {cnot['unique_orderings']}")
    lines.append("\n  Top 5 orderings:")
    for order, count in cnot["top10"][:5]:
        lines.append(f"    {list(order)}: {count:,}")

    lines.append("\n" + "=" * 70)

    return "\n".join(lines)
