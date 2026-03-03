#!/usr/bin/env python3
"""Plot sorted D5 schedule logical error rates from Monte Carlo summary data."""

from __future__ import annotations

import argparse
import re
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mplconfig")
os.environ.setdefault("XDG_CACHE_HOME", "/tmp")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Merge D5 Monte Carlo summary with schedule definitions, sort by "
            "logical error rate, write CSV, and plot."
        )
    )
    parser.add_argument(
        "--summary-csv",
        required=True,
        help="CSV produced by `python -m stim_analysis.monte_carlo collect`",
    )
    parser.add_argument(
        "--config-csv",
        required=True,
        help="CSV containing schedule definitions (config_index, cnot_order, etc.)",
    )
    parser.add_argument(
        "--output-csv",
        required=True,
        help="Path for sorted merged CSV output",
    )
    parser.add_argument(
        "--output-png",
        required=True,
        help="Path for output plot image",
    )
    parser.add_argument(
        "--title",
        default="D5 Passing Schedules at p=0.0003 (Sorted by Logical Error Rate)",
        help="Plot title",
    )
    parser.add_argument(
        "--x-axis",
        choices=["auto", "rank", "schedule"],
        default="auto",
        help="X-axis mode. 'auto' uses schedule labels only for small data sets.",
    )
    parser.add_argument(
        "--schedule-label-limit",
        type=int,
        default=200,
        help="Maximum rows allowed before auto-switching to rank x-axis.",
    )
    parser.add_argument(
        "--yscale",
        choices=["linear", "log"],
        default="linear",
        help="Y-axis scaling.",
    )
    return parser.parse_args()


def extract_config_index(config_key: str) -> int:
    match = re.search(r"d5_cfg(\d+)_p", str(config_key))
    if not match:
        raise ValueError(f"Could not parse config index from key: {config_key}")
    return int(match.group(1))


def main() -> int:
    args = parse_args()
    summary_path = Path(args.summary_csv)
    config_path = Path(args.config_csv)
    output_csv = Path(args.output_csv)
    output_png = Path(args.output_png)

    summary_cols = ["config_index", "config", "p", "errors", "samples", "p_logical"]
    summary_df = pd.read_csv(
        summary_path,
        usecols=lambda c: c in summary_cols,
    )
    if "config_index" not in summary_df.columns:
        summary_df["config_index"] = summary_df["config"].map(extract_config_index)
    else:
        summary_df["config_index"] = pd.to_numeric(
            summary_df["config_index"], errors="coerce"
        ).astype("Int64")
        missing_idx = summary_df["config_index"].isna()
        if missing_idx.any():
            summary_df.loc[missing_idx, "config_index"] = summary_df.loc[
                missing_idx, "config"
            ].map(extract_config_index)

    keep_cols = [
        "config_index",
        "flag1_gaps",
        "flag2_gaps",
        "cnot_order",
        "twist_gap",
        "distance",
    ]
    config_header_cols = pd.read_csv(config_path, nrows=0).columns.tolist()
    available_keep_cols = [c for c in keep_cols if c in config_header_cols]
    config_df = pd.read_csv(config_path, usecols=available_keep_cols)

    merged = summary_df.merge(
        config_df,
        how="left",
        on="config_index",
        validate="many_to_one",
    )

    merged = merged.sort_values(
        by=["p_logical", "errors", "samples", "config_index"],
        ascending=[True, True, False, True],
    ).reset_index(drop=True)
    merged["rank"] = merged.index + 1

    output_csv.parent.mkdir(parents=True, exist_ok=True)
    output_png.parent.mkdir(parents=True, exist_ok=True)
    merged.to_csv(output_csv, index=False)

    x_mode = args.x_axis
    if x_mode == "auto":
        x_mode = "schedule" if len(merged) <= args.schedule_label_limit else "rank"

    fig, ax = plt.subplots(figsize=(12, 6))
    if x_mode == "schedule":
        if "cnot_order" in merged.columns:
            cnot_col = merged["cnot_order"].astype(str)
        else:
            cnot_col = pd.Series(["NA"] * len(merged), index=merged.index)
        merged["schedule_label"] = (
            "#" + merged["rank"].astype(str) + " " + cnot_col
        )
        ax.plot(merged["schedule_label"], merged["p_logical"], marker="o", linewidth=1.5)
        ax.tick_params(axis="x", rotation=70, labelsize=8)
        ax.set_xlabel("Schedule (sorted)")
    else:
        ax.plot(
            merged["rank"].to_numpy(),
            merged["p_logical"].to_numpy(),
            linewidth=1.2,
            alpha=0.9,
            rasterized=True,
        )
        ax.set_xlabel("Schedule rank (sorted by logical error rate)")

    ax.set_yscale(args.yscale)
    ax.set_ylabel("Logical error rate")
    ax.set_title(args.title)
    ax.grid(True, axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(output_png, dpi=180)
    plt.close(fig)

    print(f"Wrote sorted CSV: {output_csv}")
    print(f"Wrote plot: {output_png}")
    print("\nTop schedules:")
    top_cols = ["rank", "config_index", "p_logical", "errors", "samples", "cnot_order"]
    print(merged[top_cols].head(10).to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
