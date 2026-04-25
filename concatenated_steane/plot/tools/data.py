###############################################################################
# Created by Balint Pato on 05/08/2022.
# Copyright (c) 2022 Balint Pato. All rights reserved.
###############################################################################

import os
import stat
import warnings
from dataclasses import dataclass

import numpy as np
import pandas as pd

try:
    import sinter
except ImportError:  # pragma: no cover - depends on local plotting env
    sinter = None

from concatenated_steane.plot.tools.threshold import log_intersect

show_plots = True
pd.set_option("display.max_columns", None)
pd.set_option("display.max_colwidth", None)
pd.set_option("expand_frame_repr", False)

_WARNED_WILSON_FALLBACK = False


@dataclass(frozen=True)
class BinomialFit:
    low: float
    best: float
    high: float
    source: str


def _coerce_sinter_binomial_fit(
    raw_fit,
    *,
    default_best: float,
) -> BinomialFit:
    if hasattr(raw_fit, "low") and hasattr(raw_fit, "high"):
        return BinomialFit(
            low=float(raw_fit.low),
            best=float(getattr(raw_fit, "best", default_best)),
            high=float(raw_fit.high),
            source="sinter",
        )
    if isinstance(raw_fit, tuple):
        if len(raw_fit) == 2:
            low, high = raw_fit
            best = default_best
        elif len(raw_fit) >= 3:
            low, best, high = raw_fit[:3]
        else:
            raise ValueError(f"Unsupported tuple fit shape: {raw_fit!r}")
        return BinomialFit(
            low=float(low),
            best=float(best),
            high=float(high),
            source="sinter",
        )
    raise TypeError(f"Unsupported sinter.fit_binomial return value: {type(raw_fit)!r}")


def _wilson_binomial_fit(
    *,
    num_shots: int,
    num_hits: int,
    max_likelihood_factor: float,
) -> BinomialFit:
    if num_shots <= 0:
        raise ValueError(f"num_shots must be positive; got {num_shots}")
    if not 0 <= num_hits <= num_shots:
        raise ValueError(
            f"num_hits must satisfy 0 <= num_hits <= num_shots; got {num_hits}/{num_shots}"
        )

    best = num_hits / num_shots
    if max_likelihood_factor <= 1:
        return BinomialFit(low=best, best=best, high=best, source="wilson")

    z = float(np.sqrt(2.0 * np.log(max_likelihood_factor)))
    denom = 1.0 + z * z / num_shots
    center = (best + z * z / (2.0 * num_shots)) / denom
    spread = (
        z
        * np.sqrt((best * (1.0 - best) + z * z / (4.0 * num_shots)) / num_shots)
        / denom
    )
    low = max(0.0, center - spread)
    high = min(1.0, center + spread)
    return BinomialFit(low=low, best=best, high=high, source="wilson")


def fit_binomial_interval(
    *,
    num_shots: int,
    num_hits: int,
    max_likelihood_factor: float = 1e3,
) -> BinomialFit:
    global _WARNED_WILSON_FALLBACK
    best = num_hits / num_shots if num_shots else float("nan")
    if sinter is not None:
        return _coerce_sinter_binomial_fit(
            sinter.fit_binomial(
                num_shots=int(num_shots),
                num_hits=int(num_hits),
                max_likelihood_factor=max_likelihood_factor,
            ),
            default_best=best,
        )
    if not _WARNED_WILSON_FALLBACK:
        warnings.warn(
            "sinter is unavailable; using a Wilson-style approximation instead of "
            "sinter.fit_binomial.",
            RuntimeWarning,
            stacklevel=2,
        )
        _WARNED_WILSON_FALLBACK = True
    return _wilson_binomial_fit(
        num_shots=int(num_shots),
        num_hits=int(num_hits),
        max_likelihood_factor=max_likelihood_factor,
    )


def read_raw(file):
    df = pd.read_csv(
        file,
        sep=";",
        on_bad_lines="warn",
        dtype={
            "p": str,
            "num_logical_error": str,
            "num_samples": np.float64,
            "num_rejected": np.float64,
        },
        engine="c",
    )
    df = df.apply(pd.to_numeric, errors="coerce")
    df = df.drop(columns=df.columns[-1])
    return df


def read_data(file):
    """returns the xs, ys, threshold"""
    print(f"==== {file} ==== ")
    if isinstance(file, list):
        dfs = []
        for f in file:
            if os.path.exists(f):
                dfs.append(read_raw(f))
            else:
                print(f"WARNING: {f} does not exist.")
        df = pd.concat(dfs, ignore_index=True)
    else:
        df = read_raw(file)
    df_points = df.groupby("p").agg(
        {
            "num_logical_error": "sum",
            "num_samples": "sum",
            "total_rounds": "sum",
            "min_rounds": "min",
            "max_rounds": "max",
        }
    )
    df_points["num_logical_error"] = df_points.num_logical_error
    df_points["num_samples"] = df_points.num_samples
    df_points["p_l"] = df_points.num_logical_error / df_points.num_samples
    if "num_rejected" in df.columns:
        df_points["rejection_rate"] = df_points.num_rejected / df_points.num_samples

    print(df_points)
    return df_points


def pl_and_threshold(df_points):
    xs = df_points.index.values
    ys = df_points.p_l.values

    sanitizer_filter = xs < 2
    ys = ys.copy()[sanitizer_filter]
    xs = xs.copy()[sanitizer_filter]
    print(f"intersecting pth: {len(xs)}, {len(ys)}")
    p23 = lambda x: 2.0 / 3.0 * x
    threshold = log_intersect(xs, ys, p23)

    lows = []
    highs = []
    for _, row in df_points.iterrows():
        fit = fit_binomial_interval(
            num_shots=int(row["num_samples"]),
            num_hits=int(row["num_logical_error"]),
            max_likelihood_factor=1e3,
        )
        lows.append(fit.low)
        highs.append(fit.high)

    lows = np.array(lows)
    highs = np.array(highs)
    high_threshold = log_intersect(xs, lows[sanitizer_filter], p23)
    low_threshold = log_intersect(xs, highs[sanitizer_filter], p23)
    print(
        f"th, high_th, low_th: {threshold * 100:0.03f}%, {high_threshold * 100:0.03f}%, {low_threshold * 100:0.03f}%"
    )
    return (
        df_points.index.values,
        df_points.p_l.values,
        (threshold, high_threshold, low_threshold),
        lows,
        highs,
    )


def to_sinter(strong_id, df_points: pd.DataFrame):
    if sinter is None:
        raise ImportError("sinter is required to convert plot data into TaskStats")
    sinter_data = [
        sinter.TaskStats(
            strong_id,
            "",
            {"p": index},
            int(row["num_samples"]),
            int(row["num_logical_error"]),
            int(row["num_rejected"] if "num_rejected" in row else 0),
            0,
        )
        for index, row in df_points.iterrows()
    ]
    return sinter_data


def avg_rounds(df_points):
    xs = df_points.index.values

    df_points["avg_rounds"] = df_points.total_rounds / df_points.num_samples

    return (
        xs,
        df_points["avg_rounds"],
    )
