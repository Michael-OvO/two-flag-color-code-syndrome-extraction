#!/usr/bin/env python3
"""Plot sorted D5 schedule logical error rates from Monte Carlo summary data."""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mplconfig")
os.environ.setdefault("XDG_CACHE_HOME", "/tmp")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from concatenated_steane.plot.tools.data import fit_binomial_interval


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
    parser.add_argument(
        "--max-likelihood-factor",
        type=float,
        default=1e3,
        help="Likelihood-ratio width passed to sinter.fit_binomial (or fallback).",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=0,
        help=(
            "Optional shortlist size to audit. The script reports whether the "
            "top-k schedules are confidence-separated from the rest."
        ),
    )
    return parser.parse_args()


def extract_config_index(config_key: str) -> int:
    match = re.search(r"d5_cfg(\d+)_p", str(config_key))
    if not match:
        raise ValueError(f"Could not parse config index from key: {config_key}")
    return int(match.group(1))


def add_binomial_uncertainty(
    summary_df: pd.DataFrame,
    *,
    max_likelihood_factor: float,
) -> pd.DataFrame:
    fits = [
        fit_binomial_interval(
            num_shots=int(samples),
            num_hits=int(errors),
            max_likelihood_factor=max_likelihood_factor,
        )
        for errors, samples in zip(summary_df["errors"], summary_df["samples"])
    ]
    summary_df = summary_df.copy()
    summary_df["p_logical_best"] = [fit.best for fit in fits]
    summary_df["p_logical_low"] = [fit.low for fit in fits]
    summary_df["p_logical_high"] = [fit.high for fit in fits]
    summary_df["p_logical_err_lo"] = (
        summary_df["p_logical_best"] - summary_df["p_logical_low"]
    )
    summary_df["p_logical_err_hi"] = (
        summary_df["p_logical_high"] - summary_df["p_logical_best"]
    )
    summary_df["uncertainty_source"] = [fit.source for fit in fits]
    return summary_df


def add_rank_confidence_columns(merged: pd.DataFrame) -> pd.DataFrame:
    merged = merged.copy()
    merged["next_p_logical_best"] = merged["p_logical_best"].shift(-1)
    merged["next_p_logical_low"] = merged["p_logical_low"].shift(-1)
    merged["gap_to_next"] = merged["next_p_logical_best"] - merged["p_logical_best"]
    merged["ci_margin_to_next"] = merged["next_p_logical_low"] - merged["p_logical_high"]
    merged["significant_gap_to_next"] = merged["ci_margin_to_next"] > 0

    prefix_high = np.maximum.accumulate(merged["p_logical_high"].to_numpy(dtype=float))
    suffix_low = np.minimum.accumulate(
        merged["p_logical_low"].to_numpy(dtype=float)[::-1]
    )[::-1]
    split_margin = np.full(len(merged), np.nan, dtype=float)
    if len(merged) > 1:
        split_margin[:-1] = suffix_low[1:] - prefix_high[:-1]
    merged["top_k_split_margin"] = split_margin
    merged["top_k_is_certified"] = merged["top_k_split_margin"] > 0
    return merged


def summarize_ranks(ranks: list[int], *, max_items: int = 8) -> str:
    if not ranks:
        return "none"
    if len(ranks) <= max_items:
        return ", ".join(str(rank) for rank in ranks)
    head = ", ".join(str(rank) for rank in ranks[:max_items])
    return f"{head}, ... ({len(ranks)} total)"


def print_confidence_report(merged: pd.DataFrame, *, top_k: int) -> None:
    if len(merged) < 2:
        print("Confidence report: need at least two schedules.")
        return

    certified = merged.loc[merged["top_k_is_certified"], ["rank", "top_k_split_margin"]]
    print("")
    print("Confidence report:")
    print(
        "  Adjacent significant gaps: "
        f"{int(merged['significant_gap_to_next'].fillna(False).sum())}/{max(len(merged) - 1, 0)}"
    )
    if certified.empty:
        print("  Certified top-k splits: none")
    else:
        print(
            "  Largest certified prefix: "
            f"top {int(certified['rank'].iloc[-1])} "
            f"(margin {float(certified['top_k_split_margin'].iloc[-1]):.3e})"
        )
        preview = certified.head(5)
        print("  First certified splits:")
        for _, row in preview.iterrows():
            print(f"    top {int(row['rank'])}: margin={float(row['top_k_split_margin']):.3e}")

    if top_k <= 0:
        return
    if not 1 <= top_k < len(merged):
        print(
            f"  Requested top {top_k}: skipped "
            f"(need 1 <= k < {len(merged)} for this data set)"
        )
        return

    margin = float(merged.iloc[top_k - 1]["top_k_split_margin"])
    if margin > 0:
        print(
            f"  Requested top {top_k}: certified "
            f"(best selected upper < best rejected lower by {margin:.3e})"
        )
        return

    selected = merged.iloc[:top_k]
    rejected = merged.iloc[top_k:]
    selected_upper = float(selected["p_logical_high"].max())
    rejected_lower = float(rejected["p_logical_low"].min())
    ambiguous_selected = selected.loc[
        selected["p_logical_high"] >= rejected_lower, "rank"
    ].astype(int).tolist()
    ambiguous_rejected = rejected.loc[
        rejected["p_logical_low"] <= selected_upper, "rank"
    ].astype(int).tolist()
    print(
        f"  Requested top {top_k}: not certified yet "
        f"(boundary overlap margin {margin:.3e})"
    )
    print(f"    selected ranks needing more shots: {summarize_ranks(ambiguous_selected)}")
    print(f"    rejected ranks needing more shots: {summarize_ranks(ambiguous_rejected)}")


def prepare_plot_series(
    merged: pd.DataFrame,
    *,
    yscale: str,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    best = merged["p_logical_best"].to_numpy(dtype=float)
    low = merged["p_logical_low"].to_numpy(dtype=float)
    high = merged["p_logical_high"].to_numpy(dtype=float)
    if yscale != "log":
        return best, low, high

    positive_chunks = [arr[arr > 0] for arr in (best, low, high) if np.any(arr > 0)]
    positive = (
        np.concatenate(positive_chunks)
        if positive_chunks
        else np.array([], dtype=float)
    )
    floor = (
        np.finfo(float).tiny
        if positive.size == 0
        else max(np.min(positive) * 0.5, np.finfo(float).tiny)
    )
    return np.clip(best, floor, None), np.clip(low, floor, None), np.clip(high, floor, None)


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
    summary_df["errors"] = pd.to_numeric(summary_df["errors"], errors="raise").astype(int)
    summary_df["samples"] = pd.to_numeric(summary_df["samples"], errors="raise").astype(int)
    summary_df["p_logical"] = pd.to_numeric(summary_df["p_logical"], errors="raise")
    summary_df = add_binomial_uncertainty(
        summary_df,
        max_likelihood_factor=args.max_likelihood_factor,
    )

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
        by=["p_logical_best", "errors", "samples", "config_index"],
        ascending=[True, True, False, True],
    ).reset_index(drop=True)
    merged["rank"] = merged.index + 1
    merged = add_rank_confidence_columns(merged)

    output_csv.parent.mkdir(parents=True, exist_ok=True)
    output_png.parent.mkdir(parents=True, exist_ok=True)
    merged.to_csv(output_csv, index=False)

    x_mode = args.x_axis
    if x_mode == "auto":
        x_mode = "schedule" if len(merged) <= args.schedule_label_limit else "rank"

    fig, ax = plt.subplots(figsize=(12, 6))
    x = merged["rank"].to_numpy(dtype=float)
    y_best, y_low, y_high = prepare_plot_series(merged, yscale=args.yscale)
    line_color = "#1f77b4"
    marker = "o" if len(merged) <= 300 else None
    ax.fill_between(
        x,
        y_low,
        y_high,
        color=line_color,
        alpha=0.22,
        linewidth=0.0,
        label="Binomial uncertainty band",
        rasterized=len(merged) > 2000,
    )
    ax.plot(
        x,
        y_best,
        marker=marker,
        markersize=3.5 if marker else 0.0,
        linewidth=1.2,
        alpha=0.95,
        color=line_color,
        label="Best estimate",
        rasterized=len(merged) > 2000,
    )
    if x_mode == "schedule":
        if "cnot_order" in merged.columns:
            cnot_col = merged["cnot_order"].astype(str)
        else:
            cnot_col = pd.Series(["NA"] * len(merged), index=merged.index)
        merged["schedule_label"] = (
            "#" + merged["rank"].astype(str) + " " + cnot_col
        )
        ax.set_xticks(x)
        ax.set_xticklabels(merged["schedule_label"], rotation=70, fontsize=8)
        ax.set_xlabel("Schedule (sorted)")
    else:
        ax.set_xlabel("Schedule rank (sorted by logical error rate)")

    ax.set_yscale(args.yscale)
    ax.set_ylabel("Logical error rate")
    ax.set_title(args.title)
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(output_png, dpi=180)
    plt.close(fig)

    print(f"Wrote sorted CSV: {output_csv}")
    print(f"Wrote plot: {output_png}")
    print_confidence_report(merged, top_k=args.top_k)
    print("\nTop schedules:")
    top_cols = [
        "rank",
        "config_index",
        "p_logical_best",
        "p_logical_low",
        "p_logical_high",
        "ci_margin_to_next",
        "significant_gap_to_next",
        "errors",
        "samples",
        "cnot_order",
    ]
    top_cols = [col for col in top_cols if col in merged.columns]
    print(merged[top_cols].head(10).to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
