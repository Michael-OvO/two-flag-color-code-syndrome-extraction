#!/usr/bin/env python3
"""Build a reproducible D5 shortlist from a prior Monte Carlo summary."""

from __future__ import annotations

import argparse
import math
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_SAMPLES = 100000
DEFAULT_SUMMARY = ROOT / "tmp" / "d5_all_rows_p0003" / "summary_raw_fast.csv"
DEFAULT_CONFIG = ROOT / "d5_distance5_configs.csv"
DEFAULT_OUT_CONFIG = ROOT / "tmp" / "d5_shortlist_7600_configs.csv"
DEFAULT_OUT_REPORT = ROOT / "tmp" / "d5_shortlist_7600_report.csv"
REPORT_COLUMNS = [
    "config_index",
    "errors",
    "p_logical",
    "samples",
    "class_population",
    "class_target",
    "selection_mode",
    "seed",
    "twist_gap",
    "flag1_gaps",
    "flag2_gaps",
    "cnot_order",
]

DEFAULT_TARGETS = {
    0: 221,
    1: 424,
    2: 638,
    3: 807,
    4: 894,
    5: 888,
    6: 811,
    7: 688,
    8: 553,
    9: 424,
    10: 313,
    11: 226,
    12: 161,
    13: 117,
    14: 307,
    15: 97,
    16: 26,
    17: 4,
    18: 1,
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create a balanced shortlist of D5 configs by old-run error class."
    )
    parser.add_argument(
        "--summary-csv",
        default=str(DEFAULT_SUMMARY),
        help="Old summary CSV used to define error-rate classes.",
    )
    parser.add_argument(
        "--config-csv",
        default=str(DEFAULT_CONFIG),
        help="Full D5 config CSV to filter down for SLURM input.",
    )
    parser.add_argument(
        "--output-config-csv",
        default=str(DEFAULT_OUT_CONFIG),
        help="Output shortlist config CSV for the existing SLURM pipeline.",
    )
    parser.add_argument(
        "--output-report-csv",
        default=str(DEFAULT_OUT_REPORT),
        help="Output metadata-rich shortlist report CSV.",
    )
    parser.add_argument(
        "--target-count",
        type=int,
        default=7600,
        help="Total number of configs to include in the shortlist.",
    )
    parser.add_argument(
        "--full-keep-threshold",
        type=int,
        default=500,
        help="Fully keep classes with population at or below this threshold.",
    )
    parser.add_argument(
        "--base-min-per-class",
        type=int,
        default=50,
        help="Minimum per class before adaptive allocation for larger classes.",
    )
    parser.add_argument(
        "--weighting",
        choices=["sqrt"],
        default="sqrt",
        help="Adaptive weighting mode for the remaining budget.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=20260305,
        help="Fixed seed for within-class random sampling.",
    )
    parser.add_argument(
        "--strict-default-targets",
        action="store_true",
        help="Fail unless computed targets exactly match the current default target table.",
    )
    return parser.parse_args()


def extract_config_index(config_key: str) -> int:
    match = re.search(r"d5_cfg(\d+)_p", str(config_key))
    if not match:
        raise ValueError(f"Could not parse config index from key: {config_key}")
    return int(match.group(1))


def load_summary(summary_csv: Path) -> pd.DataFrame:
    summary = pd.read_csv(summary_csv)
    required = {"errors", "samples", "p_logical"}
    missing = required.difference(summary.columns)
    if missing:
        raise ValueError(
            f"Summary CSV missing required columns: {sorted(missing)}"
        )
    if "config_index" not in summary.columns:
        if "config" not in summary.columns:
            raise ValueError("Summary CSV must contain either config_index or config")
        summary["config_index"] = summary["config"].map(extract_config_index)
    summary["config_index"] = pd.to_numeric(summary["config_index"], errors="raise").astype(int)
    summary["errors"] = pd.to_numeric(summary["errors"], errors="raise").astype(int)
    summary["samples"] = pd.to_numeric(summary["samples"], errors="raise").astype(int)
    unique_samples = sorted(summary["samples"].dropna().unique())
    if unique_samples != [EXPECTED_SAMPLES]:
        raise ValueError(
            f"Expected all rows in the summary to have samples={EXPECTED_SAMPLES}; "
            f"got {unique_samples!r}"
        )
    return summary


def load_configs(config_csv: Path) -> pd.DataFrame:
    configs = pd.read_csv(config_csv)
    if "config_index" not in configs.columns:
        raise ValueError("Config CSV must contain config_index")
    configs["config_index"] = pd.to_numeric(configs["config_index"], errors="raise").astype(int)
    return configs


def compute_class_targets(
    class_sizes: dict[int, int],
    *,
    target_count: int,
    full_keep_threshold: int,
    base_min_per_class: int,
    weighting: str,
) -> dict[int, int]:
    if weighting != "sqrt":
        raise ValueError(f"Unsupported weighting mode: {weighting}")

    classes = sorted(class_sizes)
    if not classes:
        return {}

    base_targets: dict[int, int] = {}
    for err_class in classes:
        population = class_sizes[err_class]
        if population <= full_keep_threshold:
            base_targets[err_class] = population
        else:
            base_targets[err_class] = min(population, base_min_per_class)

    base_total = sum(base_targets.values())
    if base_total > target_count:
        raise ValueError(
            f"Base class allocation {base_total} exceeds target_count={target_count}"
        )

    remaining = target_count - base_total
    if remaining == 0:
        return base_targets

    weights: dict[int, float] = {}
    for err_class in classes:
        extra_pool = class_sizes[err_class] - base_targets[err_class]
        weights[err_class] = math.sqrt(extra_pool) if extra_pool > 0 else 0.0

    weight_sum = sum(weights.values())
    if weight_sum == 0:
        return base_targets

    targets = dict(base_targets)
    remainders: list[tuple[float, int]] = []
    extra_total = 0
    for err_class in classes:
        exact_extra = remaining * weights[err_class] / weight_sum
        whole_extra = int(exact_extra)
        extra_total += whole_extra
        targets[err_class] += whole_extra
        remainders.append((exact_extra - whole_extra, err_class))

    leftover = remaining - extra_total
    remainders.sort(reverse=True)
    for _, err_class in remainders[:leftover]:
        targets[err_class] += 1

    return targets


def build_class_table(summary: pd.DataFrame) -> pd.DataFrame:
    class_counts = (
        summary.groupby("errors", sort=True)["config_index"]
        .count()
        .astype(int)
        .rename("class_population")
        .reset_index()
    )
    class_counts["p_logical"] = class_counts["errors"] / EXPECTED_SAMPLES
    class_counts["cumulative_population"] = class_counts["class_population"].cumsum()
    total = int(class_counts["class_population"].sum())
    class_counts["class_fraction"] = class_counts["class_population"] / total
    return class_counts


def class_sizes_from_table(class_table: pd.DataFrame) -> dict[int, int]:
    return dict(
        zip(
            class_table["errors"].astype(int),
            class_table["class_population"].astype(int),
            strict=True,
        )
    )


def sample_shortlist(
    merged: pd.DataFrame,
    *,
    targets: dict[int, int],
    seed: int,
) -> pd.DataFrame:
    picked_groups: list[pd.DataFrame] = []

    for err_class in sorted(targets):
        group = merged.loc[merged["errors"] == err_class].copy()
        target = targets[err_class]
        if len(group) < target:
            raise ValueError(
                f"Class {err_class} has only {len(group)} rows, cannot sample {target}"
            )
        if len(group) == target:
            chosen = group
            selection_mode = "full_keep"
        else:
            chosen = group.sample(n=target, random_state=seed + err_class).copy()
            selection_mode = "random_uniform"
        chosen["class_population"] = len(group)
        chosen["class_target"] = target
        chosen["selection_mode"] = selection_mode
        chosen["seed"] = seed
        picked_groups.append(chosen)

    shortlist = pd.concat(picked_groups, ignore_index=True)
    shortlist = shortlist.sort_values(
        by=["errors", "config_index"],
        kind="stable",
    ).reset_index(drop=True)
    return shortlist


def validate_default_targets(targets: dict[int, int]) -> None:
    if targets != DEFAULT_TARGETS:
        raise ValueError(
            "Computed targets do not match the locked defaults.\n"
            f"computed={targets}\nexpected={DEFAULT_TARGETS}"
        )


def write_shortlist_outputs(
    shortlist: pd.DataFrame,
    configs: pd.DataFrame,
    *,
    output_config_csv: Path,
    output_report_csv: Path,
) -> None:
    shortlist_config_indices = set(shortlist["config_index"])
    shortlist_configs = configs.loc[
        configs["config_index"].isin(shortlist_config_indices)
    ].copy()

    output_config_csv.parent.mkdir(parents=True, exist_ok=True)
    output_report_csv.parent.mkdir(parents=True, exist_ok=True)

    shortlist_configs.to_csv(output_config_csv, index=False)
    shortlist[[col for col in REPORT_COLUMNS if col in shortlist.columns]].to_csv(
        output_report_csv,
        index=False,
    )


def main() -> int:
    args = parse_args()
    summary_csv = Path(args.summary_csv)
    config_csv = Path(args.config_csv)
    output_config_csv = Path(args.output_config_csv)
    output_report_csv = Path(args.output_report_csv)

    summary = load_summary(summary_csv)
    configs = load_configs(config_csv)
    class_table = build_class_table(summary)
    class_sizes = class_sizes_from_table(class_table)
    targets = compute_class_targets(
        class_sizes,
        target_count=args.target_count,
        full_keep_threshold=args.full_keep_threshold,
        base_min_per_class=args.base_min_per_class,
        weighting=args.weighting,
    )

    if args.strict_default_targets:
        validate_default_targets(targets)

    merged = summary.merge(
        configs,
        how="inner",
        on="config_index",
        validate="one_to_one",
    )

    shortlist = sample_shortlist(
        merged,
        targets=targets,
        seed=args.seed,
    )
    write_shortlist_outputs(
        shortlist,
        configs,
        output_config_csv=output_config_csv,
        output_report_csv=output_report_csv,
    )

    print(f"Summary rows read: {len(summary)}")
    print(f"Config rows read: {len(configs)}")
    print(f"Shortlist rows written: {len(shortlist)}")
    print(f"Shortlist config CSV: {output_config_csv}")
    print(f"Shortlist report CSV: {output_report_csv}")
    print("Class targets:")
    for err_class in sorted(targets):
        print(
            f"  errors={err_class:2d} population={class_sizes[err_class]:6d} "
            f"target={targets[err_class]:4d}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
