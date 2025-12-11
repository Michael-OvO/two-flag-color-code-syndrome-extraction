"""
Data Analysis Script for D5 Circuit Configurations
Analyzes d5_best_configs.csv and d5_validation.csv for duplicates and distributions
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, Tuple
import ast


def load_data(filepath: Path) -> pd.DataFrame:
    """Load CSV data and parse string representations of lists."""
    df = pd.read_csv(filepath)

    # Parse string representations of lists
    for col in ['flag1_gaps', 'flag2_gaps', 'cnot_order']:
        if col in df.columns:
            df[col] = df[col].apply(ast.literal_eval)

    return df


def check_duplicates(df: pd.DataFrame, dataset_name: str) -> Dict:
    """Check for duplicate rows and configurations."""
    print(f"\n{'='*70}")
    print(f"DUPLICATE ANALYSIS - {dataset_name}")
    print(f"{'='*70}\n")

    # Full configuration duplicates (flag1_gaps, flag2_gaps, cnot_order all identical)
    config_cols = ['flag1_gaps', 'flag2_gaps', 'cnot_order']
    n_config_duplicates = None

    if all(col in df.columns for col in config_cols):
        # Convert lists to strings for duplicate detection
        df_config = df.copy()
        for col in config_cols:
            df_config[col] = df_config[col].astype(str)

        duplicate_configs = df_config[config_cols].duplicated()
        n_config_duplicates = duplicate_configs.sum()

        print(f"Identical Configuration Duplicates (same flags AND cnot_order):")
        print(f"  Count: {n_config_duplicates:,} ({100*n_config_duplicates/len(df):.2f}%)")

        if n_config_duplicates > 0:
            print(f"\n  Sample duplicate pairs (showing first 3 duplicate instances):")
            dup_indices = df[duplicate_configs].head(3).index

            for idx in dup_indices:
                row_dup = df.loc[idx]

                # Find the first occurrence
                mask = (df_config['flag1_gaps'] == df_config.loc[idx, 'flag1_gaps']) & \
                       (df_config['flag2_gaps'] == df_config.loc[idx, 'flag2_gaps']) & \
                       (df_config['cnot_order'] == df_config.loc[idx, 'cnot_order'])
                first_idx = df[mask].index[0]

                print(f"    Duplicate found at row {idx}:")
                print(f"      flags1={row_dup['flag1_gaps']}, flags2={row_dup['flag2_gaps']}")
                print(f"      cnot={row_dup['cnot_order']}")
                print(f"      (First occurrence at row {first_idx})")

    # Full row duplicates (all fields identical, convert list columns to strings first)
    df_hashable = df.copy()
    for col in ['flag1_gaps', 'flag2_gaps', 'cnot_order']:
        if col in df_hashable.columns:
            df_hashable[col] = df_hashable[col].astype(str)

    duplicate_rows = df_hashable.duplicated()
    n_duplicates = duplicate_rows.sum()

    print(f"\nFull Row Duplicates (all columns identical):")
    print(f"  Count: {n_duplicates:,} ({100*n_duplicates/len(df):.2f}%)")

    # Config_index duplicates (if present)
    if 'config_index' in df.columns:
        config_index_dups = df['config_index'].duplicated()
        n_index_dups = config_index_dups.sum()
        print(f"\nconfig_index Duplicates:")
        print(f"  Count: {n_index_dups:,} ({100*n_index_dups/len(df):.2f}%)")

    return {
        'n_full_duplicates': n_duplicates,
        'n_config_duplicates': n_config_duplicates
    }


def analyze_distributions(df: pd.DataFrame, dataset_name: str):
    """Analyze basic distributions of key variables."""
    print(f"\n{'='*70}")
    print(f"DISTRIBUTION ANALYSIS - {dataset_name}")
    print(f"{'='*70}\n")

    # Distance distribution
    if 'distance' in df.columns:
        print("Distance Distribution:")
        dist_counts = df['distance'].value_counts().sort_index()
        for dist, count in dist_counts.items():
            print(f"  Distance {dist}: {count:,} ({100*count/len(df):.2f}%)")

    # Execution time statistics
    if 'execution_time_ms' in df.columns:
        exec_time = df['execution_time_ms']
        print(f"\nExecution Time (ms):")
        print(f"  Count:   {exec_time.count():,}")
        print(f"  Mean:    {exec_time.mean():.2f}")
        print(f"  Std:     {exec_time.std():.2f}")
        print(f"  Min:     {exec_time.min():.2f}")
        print(f"  25%:     {exec_time.quantile(0.25):.2f}")
        print(f"  Median:  {exec_time.median():.2f}")
        print(f"  75%:     {exec_time.quantile(0.75):.2f}")
        print(f"  Max:     {exec_time.max():.2f}")

    # Error message analysis
    if 'error_message' in df.columns:
        has_error = df['error_message'].notna() & (df['error_message'] != '')
        n_errors = has_error.sum()
        print(f"\nError Messages:")
        print(f"  Records with errors: {n_errors:,} ({100*n_errors/len(df):.2f}%)")
        print(f"  Records without errors: {(~has_error).sum():,} ({100*(~has_error).sum()/len(df):.2f}%)")

    # Job ID distribution (if present)
    if 'job_id' in df.columns:
        print(f"\nJob ID Distribution:")
        job_counts = df['job_id'].value_counts()
        print(f"  Unique job IDs: {len(job_counts)}")
        print(f"  Configs per job (mean): {job_counts.mean():.2f}")
        print(f"  Configs per job (median): {job_counts.median():.0f}")
        print(f"  Configs per job (min): {job_counts.min()}")
        print(f"  Configs per job (max): {job_counts.max()}")


def analyze_configuration_patterns(df: pd.DataFrame, dataset_name: str):
    """Analyze patterns in flag gaps and CNOT orderings."""
    print(f"\n{'='*70}")
    print(f"CONFIGURATION PATTERN ANALYSIS - {dataset_name}")
    print(f"{'='*70}\n")

    if 'flag1_gaps' in df.columns:
        # Unique flag1_gaps patterns
        flag1_unique = df['flag1_gaps'].apply(str).nunique()
        print(f"Unique flag1_gaps patterns: {flag1_unique:,}")

        # Most common flag1_gaps
        flag1_counts = df['flag1_gaps'].apply(str).value_counts().head(5)
        print(f"\nTop 5 flag1_gaps patterns:")
        for pattern, count in flag1_counts.items():
            print(f"  {pattern}: {count:,} ({100*count/len(df):.2f}%)")

    if 'flag2_gaps' in df.columns:
        # Unique flag2_gaps patterns
        flag2_unique = df['flag2_gaps'].apply(str).nunique()
        print(f"\nUnique flag2_gaps patterns: {flag2_unique:,}")

        # Most common flag2_gaps
        flag2_counts = df['flag2_gaps'].apply(str).value_counts().head(5)
        print(f"\nTop 5 flag2_gaps patterns:")
        for pattern, count in flag2_counts.items():
            print(f"  {pattern}: {count:,} ({100*count/len(df):.2f}%)")

    if 'cnot_order' in df.columns:
        # Unique CNOT orderings
        cnot_unique = df['cnot_order'].apply(str).nunique()
        print(f"\nUnique cnot_order patterns: {cnot_unique:,}")

        # Most common CNOT orderings
        cnot_counts = df['cnot_order'].apply(str).value_counts().head(5)
        print(f"\nTop 5 cnot_order patterns:")
        for pattern, count in cnot_counts.items():
            print(f"  {pattern}: {count:,} ({100*count/len(df):.2f}%)")


def main():
    """Main analysis pipeline."""
    analysis_dir = Path(__file__).parent

    print("\n" + "="*70)
    print("D5 CIRCUIT CONFIGURATION DATA ANALYSIS")
    print("="*70)

    # Analyze best_configs
    best_configs_path = analysis_dir / 'd5_best_configs.csv'
    if best_configs_path.exists():
        print(f"\n\nLoading {best_configs_path.name}...")
        df_best = load_data(best_configs_path)
        print(f"Loaded {len(df_best):,} rows × {len(df_best.columns)} columns")

        check_duplicates(df_best, "d5_best_configs.csv")
        analyze_distributions(df_best, "d5_best_configs.csv")
        analyze_configuration_patterns(df_best, "d5_best_configs.csv")
    else:
        print(f"\nFile not found: {best_configs_path}")

    print("\n" + "="*70)
    print("ANALYSIS COMPLETE")
    print("="*70 + "\n")


if __name__ == "__main__":
    main()
