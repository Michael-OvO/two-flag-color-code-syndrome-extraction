###############################################################################
# Created by Balint Pato on 05/08/2022.
# Copyright (c) 2022 Balint Pato. All rights reserved.
###############################################################################
import argparse
import math
import os
from typing import List
import matplotlib
import numpy as np
import pandas as pd
from matplotlib import pyplot as plt, rc, ticker as mticker

from concatenated_steane.plot.tools.graphs import (
    plot_avg_rounds,
    plot_error_rates,
    mpl_colors,
)
from concatenated_steane.plot.tools.series import Repository


def get_opt_data(repo_name: str):
    repo = Repository(repository=repo_name)
    s = repo.s

    time_decoders = [
        ("pheno.mshor.bare", "mim_pheno", False),
        ("pheno.m2strong.bare", "mim_pheno_twotail", False),
        ("pheno.m2zx", "mim_pheno_zx", True),
        ("pheno.m2zx", "mim_pheno_zx", True),
        ("pheno.m2xz", "mim_pheno_xz", True),
        ("codecap", "no_mim_codecap", False),
        ("mcodecap", "mim_codecap", False),
        ("shor", "no_mim_shor.delta_no_flags", False),
        ("1sfa", "no_mim_onetail.delta_no_flags.last_zero.exit_early", False),
        ("2sfa", "no_mim_twotail.sfa.delta_no_flags.exit_early", False),
        ("mshor", "mim_shor.delta_no_flags", False),
        ("m1sfa", "mim_onetail.delta_no_flags.last_zero.exit_early", False),
        ("m2sfa", "mim_twotail.sfa.delta_no_flags.exit_early", False),
        ("m2xz", "mim_twotail_twopart.xz.delta_no_flags.exit_early", True),
        ("m2zx", "mim_twotail_twopart.zx.delta_no_flags.exit_early", True),
    ]

    codes = [
        (3, "stl1", 2),
        (9, "ccd9", 5),
        (9, "stl2", 5),
    ]

    opt_data = {
        prefix: {
            k: s(
                f"{prefix}_{v}",
                multi_part=True,
                expected_slope=slope,
                half_rounds=half,
            )
            for (k, v, half) in time_decoders
        }
        for (d, prefix, slope) in codes
    }
    return s, opt_data


show_plots = True
pd.set_option("display.max_columns", None)
pd.set_option("display.max_colwidth", None)
pd.set_option("expand_frame_repr", False)

cmap = matplotlib.cm.get_cmap("tab20")
color = lambda i, n: cmap(0 + math.floor((i + 1) / 2) / n)


def set_legends(ax, user_legends=[], th_legends=[], loc="lower right"):
    h, raw_legends = ax.get_legend_handles_labels()
    legends = user_legends if user_legends else raw_legends
    if len(th_legends) > 0:
        ax.legend(
            h,
            [
                f"{l}: {th}" if l is not None else None
                for l, th in zip(legends, th_legends)
            ],
            loc=loc,
        )
    else:
        print(f"setting legends: {legends}, {h}")
        ax.legend(
            # h,
            legends,
            loc=loc,
        )
    return h, legends


def set_ths_and_legends(ax, user_legends=[], ths=[], vlines=True, loc="lower right"):
    th_legends = []
    for i, (th, lth, hth) in enumerate(ths):
        print(f"{i}: {th, lth, hth}")
        if np.isnan(th) or np.isnan(hth) or np.isnan(lth):
            print("nan!")
            th_legends.append("(can't deduce threshold)")
            continue
        if vlines:
            ax.vlines(
                th,
                0,
                2 / 3 * th,
                colors=mpl_colors[i],
                linestyle="dashed",
                linewidth=0.5,
            )
            ax.fill_between(
                [lth, hth],
                [0, 0],
                [2 / 3 * lth, 2 / 3 * hth],
                alpha=0.3,
                color=mpl_colors[i],
            )
        th_dev = max(abs(hth - th), abs(th - lth))
        th_exp = np.floor(np.log10(th))
        th_fraction = th * 10 ** (-th_exp)
        th_dev_fraction = th_dev * 10 ** (-th_exp)
        th_legends.append(
            rf"$({th_fraction:0.02f} \pm {th_dev_fraction:0.02f}) \times 10^{{{int(th_exp)}}}$"
        )
    h, legends = set_legends(ax, user_legends, th_legends, loc)
    return h, legends


def single_rates_only(
    filename,
    data,
    user_legends=[],
    xmin=0.000063,
    xmax=1,
    title="Logical error rate $p_L$ vs physical error rate $p$",
):
    plt.rcParams["figure.figsize"] = (6, 4)
    matplotlib.rcParams.update({"font.size": 15})
    fig, ax = plt.figure(), plt.gca()

    ths = plot_error_rates(
        ax,
        title,
        True,
        data,
        [np.log10(xmin), np.log10(xmax)],
        xmin,
        xmax,
    )

    set_ths_and_legends(ax, user_legends, ths, vlines=True)

    ax.minorticks_on()

    ax.grid(True, which="both", axis="both", linewidth=0.2)
    ax.set_xscale("log")

    fig.tight_layout(pad=0.1)
    fig.savefig(filename)


def single_avg_rounds_only(
    filename,
    data,
    user_legends=[],
    xmin=0,
    xmax=1,
    title="Average number of rounds $N$ vs physical error rate $p$",
):
    plt.rcParams["figure.figsize"] = (6, 4)
    fig, ax = plt.figure(), plt.gca()

    maxy, samples = plot_avg_rounds(
        ax,
        title,
        [0.001, 0.01, 0.1, 1],
        True,
        data,
        [1] * len(data),
        xmin,
        xmax,
    )

    set_legends(ax, user_legends, [], "lower left")
    ax.minorticks_on()

    ax.grid(True, which="both", axis="both", linewidth=0.2)
    ax.set_xscale("log")

    fig.tight_layout(pad=0.1)
    fig.savefig(filename)


def single_avg_locations_only(
    filename,
    data,
    fault_locations_per_round=None,
    user_legends=[],
    xmin=0,
    xmax=1,
    title=r"Average no. of fault locations $\langle L \rangle$ vs physical error rate $p$",
):
    plt.rcParams["figure.figsize"] = (6, 4)
    fig, ax = plt.figure(), plt.gca()

    maxy, samples = plot_avg_rounds(
        ax,
        title,
        [0.001, 0.01, 0.1, 1],
        True,
        data,
        fault_locations_per_round,
        xmin,
        xmax,
    )

    set_legends(ax, user_legends, [], "lower left")
    ax.minorticks_on()

    ax.grid(True, which="both", axis="both", linewidth=0.2)
    ax.set_xscale("log")

    fig.tight_layout(pad=0.1)
    fig.savefig(filename)


def fig_circuit(repo="49_qubit_paper_v1"):
    s, opt_data = get_opt_data(repo)
    stl2_data = opt_data["stl2"]["m2zx"]
    ccd9_data = opt_data["ccd9"]["m2zx"]
    data = []
    legends = []
    if not stl2_data.empty():
        data.append(stl2_data)
        legends.append("[[49,1,9]] with ZX")
    else:
        print("WARNING: missing stl2 data for ZX.")

    if not ccd9_data.empty():
        data.append(ccd9_data)
        legends.append(
            "[[61,1,9]] with ZX",
        )
    else:
        print("WARNING: missing color code d9 data for ZX.")
    if len(data) > 0:
        single_rates_only(
            ".tmp/d9paper_fig_circuit.pdf",
            data,
            legends,
            xmax=0.01,
            title="Logical error rate under circuit-level noise",
        )


def fig_codecap(repo="49_qubit_paper_v1"):
    s, opt_data = get_opt_data(repo)

    stl2_data = opt_data["stl2"]["mcodecap"]
    ccd9_data = opt_data["ccd9"]["mcodecap"]
    data = []
    legends = []
    if not stl2_data.empty():
        data.append(stl2_data)
        legends.append("[[49,1,9]] code capacity")
    else:
        print("WARNING: missing stl2 data for code capacity.")

    if not ccd9_data.empty():
        data.append(ccd9_data)
        legends.append(
            "[[61,1,9]] code capacity",
        )
    else:
        print("WARNING: missing color code d9 data for ZX.")
    if len(data) > 0:

        single_rates_only(
            ".tmp/d9paper_fig_cc.pdf",
            data,
            legends,
            xmin=0.003981,
            xmax=0.501187,
            title="Logical error rate under code capacity noise",
        )


def fig_app_circuit_rounds(repo="49_qubit_paper_v1"):
    s, opt_data = get_opt_data(repo)
    single_avg_rounds_only(
        ".tmp/d9paper_fig_app_circuit_rounds.pdf",
        [
            opt_data["stl2"]["m2zx"],
            opt_data["ccd9"]["m2zx"],
        ],
        [
            "[[49,1,9]] with ZX",
            "[[61,1,9]] with ZX",
        ],
        xmax=0.01,
    )


def fig_app_circuit_locs(repo="49_qubit_paper_v1"):
    s, opt_data = get_opt_data(repo)
    single_avg_locations_only(
        ".tmp/d9paper_fig_app_circuit_locs.pdf",
        [
            opt_data["stl2"]["m2zx"],
            opt_data["ccd9"]["m2zx"],
        ],
        [312 * 2, 396 * 2],
        [
            "[[49,1,9]] with ZX",
            "[[61,1,9]] with ZX",
        ],
        xmax=0.01,
    )


if __name__ == "__main__":
    os.makedirs(".tmp", exist_ok=True)
    parser = argparse.ArgumentParser(description="Produce plots for the paper.")
    parser.add_argument(
        "-repo",
        required=False,
        default="49_qubit_paper_v1",
    )
    args = parser.parse_args()

    rc("font", **{"family": "serif", "serif": ["Computer Modern"], "size": 13})
    rc("text", usetex=True)
    fig_circuit(args.repo)
    fig_codecap(args.repo)
