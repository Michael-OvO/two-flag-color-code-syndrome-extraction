"""
Unified Configuration Search & Analysis Package

This package provides tools for:
- Managing code distance configurations (D5, D7, D9)
- Reading/writing/merging CSV result files
- Analyzing configuration patterns and statistics
- Verifying configurations against Stim-based distance calculation

Usage:
    from stim_analysis.config_search import (
        get_config, D5_CONFIG, D7_CONFIG,
        read_config_csv, merge_job_csvs,
        analyze_flag_patterns, full_analysis_report
    )

CLI:
    python -m stim_analysis.config_search merge --distance 7 --input-dir ./results --output merged.csv
    python -m stim_analysis.config_search analyze --input merged.csv --report report.txt
    python -m stim_analysis.config_search verify --input configs.csv --distance 7 --workers 16
"""

from .code_config import (
    CodeConfig,
    D5_CONFIG,
    D7_CONFIG,
    D9_CONFIG,
    get_config,
    NUM_GAPS,
    NUM_FLAG_PLACEMENTS,
    NUM_FLAG_PAIRS,
    NUM_CNOT_PERMS,
    TOTAL_CONFIGS,
)

__all__ = [
    # Code configurations
    "CodeConfig",
    "D5_CONFIG",
    "D7_CONFIG",
    "D9_CONFIG",
    "get_config",
    "NUM_GAPS",
    "NUM_FLAG_PLACEMENTS",
    "NUM_FLAG_PAIRS",
    "NUM_CNOT_PERMS",
    "TOTAL_CONFIGS",
]

try:
    from .csv_handler import (
        COLUMNS,
        read_config_csv,
        write_config_csv,
        merge_job_csvs,
        parse_array_column,
    )

    __all__ += [
        "COLUMNS",
        "read_config_csv",
        "write_config_csv",
        "merge_job_csvs",
        "parse_array_column",
    ]
except ModuleNotFoundError:
    pass

try:
    from .analyzer import (
        analyze_flag_patterns,
        analyze_cnot_patterns,
        analyze_twist_distribution,
        analyze_distance_distribution,
        find_duplicates,
        full_analysis_report,
    )

    __all__ += [
        "analyze_flag_patterns",
        "analyze_cnot_patterns",
        "analyze_twist_distribution",
        "analyze_distance_distribution",
        "find_duplicates",
        "full_analysis_report",
    ]
except ModuleNotFoundError:
    pass
