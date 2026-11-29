###############################################################################
# Created by Balint Pato on 15/05/2023.
# Copyright (c) 2023 Balint Pato. All rights reserved.
###############################################################################

from typing import List, Optional, Tuple
import numpy as np
import sinter
from matplotlib import pyplot as plt
from matplotlib import pyplot as plt, ticker as mticker

from concatenated_steane.plot.tools.data import (
    avg_rounds,
    pl_and_threshold,
    read_data,
    to_sinter,
)
from concatenated_steane.plot.tools.series import Series


mpl_colors = [
    "#1f77b4",
    "#ff7f0e",
    "#2ca02c",
    "#d62728",
    "#9467bd",
    "#8c564b",
    "#e377c2",
    "#7f7f7f",
    "#bcbd22",
    "#17becf",
]

MARKERS: str = "v|*" * 100


def plot_avg_rounds(
    ax,
    main_title: str = "Avg Number of rounds vs Physical Error Rate",
    sample_points: List[int] = [],
    plot_legends: bool = False,
    data_series: List[Series] = [],
    locs=None,
    xmin=0,
    xmax=1,
):
    legends = []
    maxy = 0
    sample_rounds = []
    ax.set_xlabel("$p$")
    ax.set_ylabel("$N$" if locs is None else r"$\langle L \rangle$")
    ax.set_title(main_title)
    if locs is None:
        locs = [1] * len(data_series)
    for i, (series, loc) in enumerate(zip(data_series, locs)):
        title = series.title
        file = series.samples

        print(f"======={title}============")
        df = read_data(file)
        xs, avg = avg_rounds(df)
        avg = avg[xs <= xmax]
        xs = xs[xs <= xmax]
        avg = avg[xmin <= xs]
        xs = xs[xmin <= xs]
        if series.half_rounds:
            avg /= 2
        sp = avg.to_numpy()[np.isin(xs, sample_points)]
        print(sp, type(sp))
        print(sample_points, type(sample_points))
        print(list(zip(sample_points, sp)))
        sample_rounds.append(
            (
                title,
                list(
                    zip(
                        sample_points,
                        avg.to_numpy()[np.isin(xs, sample_points)],
                    )
                ),
            )
        )
        ts = (
            "n/a"
            if series.meta is None
            else ",".join(
                ["n/a" if m is None else m["timestamp"][:-10] for m in series.meta]
            )
        )
        ax.plot(xs, avg * loc)
        # ax.plot(xs, avg_err)
        # ax.plot(xs, avg_no_err)
        legends += [
            f"avg - {series.title}",
            # f"avg_error - {series.title}",
            # f"avg_no_error - {series.title}",
        ]
        maxy = max(np.max(loc * avg), maxy)
        print(f"{title} max rounds: {np.max(avg)}")
    if plot_legends:
        ax.legend(legends)

    return maxy, sample_rounds


def restore_minor_ticks_log_plot(ax: Optional[plt.Axes] = None, n_subticks=9) -> None:
    """For axes with a logrithmic scale where the span (max-min) exceeds
    10 orders of magnitude, matplotlib will not set logarithmic minor ticks.
    If you don't like this, call this function to restore minor ticks.

    Args:
        ax:
        n_subticks: Number of Should be either 4 or 9.

    Returns:
        None
    """
    if ax is None:
        ax = plt.gca()
    # Method from SO user importanceofbeingernest at
    # https://stackoverflow.com/a/44079725/5972175
    locmaj = mticker.LogLocator(base=10, numticks=1000)
    ax.yaxis.set_major_locator(locmaj)
    locmin = mticker.LogLocator(
        base=10.0, subs=np.linspace(0, 1.0, n_subticks + 2)[1:-1], numticks=1000
    )
    ax.yaxis.set_minor_locator(locmin)
    ax.yaxis.set_minor_formatter(mticker.NullFormatter())


def plot_error_rates(
    ax,
    main_title: str = "Logical Error Rate vs Physical Error Rate",
    plot_legends: bool = False,
    data_series: List[Series] = [],
    helper_bounds: Tuple[float, float] = None,
    xmin=0,
    xmax=1,
):
    extra_legends = []
    ths = []
    coeffs = []

    for i, series in enumerate(data_series):
        title = series.title
        file = series.samples

        print(f"======={title}============")
        df = read_data(file)
        xs, ys, th, lows, highs = pl_and_threshold(df)

        ys = ys[xs <= xmax]
        lows = lows[xs <= xmax]
        highs = highs[xs <= xmax]
        xs = xs[xs <= xmax]
        df = df[df.index <= xmax]

        ys = ys[xmin <= xs]
        lows = lows[xmin <= xs]
        highs = highs[xmin <= xs]
        xs = xs[xmin <= xs]
        df = df[xmin <= df.index]

        ths.append(th)

        sinter.plot_error_rate(
            ax=ax,
            stats=to_sinter(title, df),
            group_func=lambda stat: (f"{series.title}"),
            x_func=lambda stat: stat.json_metadata["p"],
            plot_args_func=lambda k, curve_id: {
                "marker": MARKERS[i] if i > 0 else "*",
                "color": mpl_colors[i],
            },
        )

    helper_xs = xs
    if helper_bounds is not None:
        helper_xs = np.logspace(helper_bounds[0], helper_bounds[1], 100, base=10)

    ax.plot(
        helper_xs,
        2.0 / 3.0 * helper_xs,
        linestyle="-.",
        linewidth=1.0,
        label="$p_L=2p/3$",
        color="black",
    )

    for i, (exp, (th, hth, lth)) in enumerate(
        zip([s.expected_slope for s in data_series], ths)
    ):
        if th <= 0:
            continue
        ax.plot(
            helper_xs,
            # as we are looking for alpha*th^exp = 2th/3 => alpha = 2/3* th/th^exp
            2.0 / 3.0 * (th ** (1 - exp)) * helper_xs**exp,
            linestyle="dotted",
            linewidth=1.0,
            # color=color(i, len(data_series)),
        )

    ax.loglog()
    ax.set_ylim(1e-10, 1)

    restore_minor_ticks_log_plot(ax)
    ax.grid(True, axis="both", which="major", linewidth=0.5)
    ax.grid(True, axis="both", which="minor", linewidth=0.1)

    # ax.set_xlim(1e-5, 0.001833)

    ax.set_title(main_title)
    ax.set_ylabel("$p_L$ ")
    ax.set_xlabel("$p$")
    # ax.set_xscale("linear")
    # ax.set_yscale("linear")
    if plot_legends:
        ax.legend()
    return ths
