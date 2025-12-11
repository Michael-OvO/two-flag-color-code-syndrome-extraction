###############################################################################
# Created by Balint Pato on 05/08/2022.
# Copyright (c) 2022 Balint Pato. All rights reserved.
###############################################################################

import os
import stat
import numpy as np
import pandas as pd
import sinter

from concatenated_steane.plot.tools.threshold import log_intersect

show_plots = True
pd.set_option("display.max_columns", None)
pd.set_option("display.max_colwidth", None)
pd.set_option("expand_frame_repr", False)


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
        fit = sinter.fit_binomial(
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
