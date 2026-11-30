"""Analysis and figures.

d = 5 (three rounds): reads results/census.csv and results/main.json, writes
    results/summary.json, results/tables.md and logical_error_rates.pdf.
d = 7 (one round):    reads results/census_d7.csv and results/main_d7.json, writes
    results/summary_d7.json, results/tables_d7.md and logical_error_rates_d7.pdf.

Usage:  python analyze.py [--d 5|7]
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

import memlib as ml

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
PREVIEW_DIR = None     # set by --preview DIR: also write a PNG copy of the figure there
TAIL_LIMIT = 0.10      # the subset formula is drawn / compared where P(W > 6) < 10% of its value

# label -> (legend text, colour, marker, line style)
STYLE = {
    5: {
        "2F-V9": (r"two flags, $V_9$ ($D=5$)", "#2a78d6", "o", "-"),
        "2F-V7": (r"two flags, $V_7\setminus V_9$ ($D=5$)", "#2a78d6", "s", "-"),
        "2F-V5": (r"two flags, $V_5\setminus V_7$ ($D=5$)", "#2a78d6", "D", "-"),
        "2F-D4": (r"two flags, invalid, $D=4$", "#eb6834", "^", "--"),
        "2F-D3": (r"two flags, invalid, $D=3$", "#6250d6", "v", "--"),
        "2F-D2": (r"two flags, invalid, $D=2$", "#e34948", "X", ":"),
        "1F-D4": (r"one flag, $D=4$", "#1baf7a", "P", "-."),
        "1F-D3": (r"one flag, $D=3$", "#008300", "*", "-."),
        "bare": (r"no flag on the octagon ($D=3$)", "#52514e", "h", ":"),
    },
    7: {
        "2F-V9": (r"two flags, $V_9$ ($D=7$)", "#2a78d6", "o", "-"),
        "2F-V7": (r"two flags, $V_7\setminus V_9$ ($D=7$)", "#2a78d6", "s", "-"),
        "2F-V5": (r"two flags, $V_5\setminus V_7$", "#eb6834", "D", "--"),
        "2F-D6": (r"two flags, invalid, $D=6$", "#eb6834", "^", "--"),
        "2F-D5": (r"two flags, invalid, $D=5$", "#eb6834", "v", "--"),
        "2F-D4": (r"two flags, invalid, $D=4$", "#6250d6", "<", ":"),
        "2F-D3": (r"two flags, invalid, $D=3$", "#6250d6", ">", ":"),
        "1F-D6": (r"one flag, $D=6$", "#1baf7a", "P", "-."),
        "1F-D5": (r"one flag, $D=5$", "#1baf7a", "P", "-."),
        "1F-D4": (r"one flag, $D=4$", "#1baf7a", "P", "-."),
        "bare": (r"no flag on the octagons", "#52514e", "h", ":"),
    },
}
NOISE_TITLE = {"standard": "with idle errors", "noidle": "without idle errors"}


# ----------------------------------------------------------------------------- f_w and curves
def f_table(unit: dict, decoder: str):
    """({w: f_w}, {w: one-sigma error}, {w: (failures, samples) or None}) for 'mw' / 'bposd'."""
    f = {int(w): v for w, v in unit[f"{decoder}_exact_f"].items()}
    err = {w: 0.0 for w in f}
    raw = {w: None for w in f}
    for entry in unit[f"{decoder}_sampled_f"]:
        k, n = entry["wrong"] + entry["give_up"], entry["samples"]
        f[entry["w"]] = k / n
        err[entry["w"]] = math.sqrt(max(k, 1)) / n
        raw[entry["w"]] = (k, n)
    return f, err, raw


def curve(n_locations: int, f: dict, err: dict, ps):
    value, sigma, tail, slope = [], [], [], []
    for p in ps:
        v, s, t, _ = ml.subset_ler(n_locations, f, err, p)
        num = sum(ml.binomial_pmf(n_locations, w, p) * f[w] * (w - (n_locations - w) * p / (1 - p)) for w in f)
        value.append(v)
        sigma.append(s)
        tail.append(t)
        slope.append(num / v if v > 0 else float("nan"))
    return np.array(value), np.array(sigma), np.array(tail), np.array(slope)


def power_law_fit(ps, ks, ns):
    """Weighted least squares of ln(k/n) = a + b ln p with binomial weights; (b, sigma_b)."""
    ps, ks, ns = (np.asarray(x, dtype=float) for x in (ps, ks, ns))
    keep = ks > 0
    x, y = np.log(ps[keep]), np.log(ks[keep] / ns[keep])
    weight = ks[keep]                      # var(ln rate) ~ 1 / k
    A = np.vstack([np.ones_like(x), x]).T
    cov = np.linalg.inv(A.T @ (A * weight[:, None]))
    coefficient = cov @ (A.T @ (weight * y))
    return float(coefficient[1]), float(math.sqrt(cov[1, 1])), int(keep.sum())


def analyse_unit(unit: dict) -> dict:
    n = unit["n_locations"]
    out = {key: unit[key] for key in ("label", "noise", "family", "placement", "pi", "circuit_distance",
                                      "n_locations", "n_classes", "n_detectors", "trivial_fraction",
                                      "in_V5", "in_V7", "in_V9")}
    for decoder in ("mw", "bposd"):
        f, err, raw = f_table(unit, decoder)
        exact_orders = [w for w in f if raw[w] is None]
        leading = min((w for w in f if f[w] > 0), default=None)
        coefficient = {w: math.comb(n, w) * f[w] for w in f}
        entry = {"f": f, "f_sigma": err, "f_counts": raw, "exact_orders": exact_orders,
                 "leading_order": leading, "leading_order_is_exact": leading in exact_orders,
                 "orders_exactly_zero": [w for w in exact_orders if f[w] == 0],
                 "coefficient": coefficient,
                 "coefficient_sigma": {w: math.comb(n, w) * err[w] for w in f}}
        # p at which the leading term equals the next one
        if leading is not None and leading + 1 in f and f[leading + 1] > 0:
            entry["crossover_p_leading_equals_next"] = coefficient[leading] / coefficient[leading + 1]
        # local exponent of the subset formula
        entry["local_exponent"] = {f"{p:g}": float(curve(n, f, err, [p])[3][0]) for p in (1e-7, 1e-6, 1e-5, 1e-4)}
        entry["subset_ler"] = {}
        for p in (1e-6, 1e-5, 3e-5, 1e-4, 2e-4, 3e-4, 5e-4, 1e-3):
            v, s, t, _ = ml.subset_ler(n, f, err, p)
            entry["subset_ler"][f"{p:g}"] = {"value": v, "sigma": s, "tail": t}
        # direct Monte Carlo
        direct = []
        for point in unit["direct"]:
            k = point["mw_wrong"] + point["mw_give_up"] if decoder == "mw" else point["bposd_wrong"]
            low, high = ml.wilson(k, point["shots"])
            row = {"p": point["p"], "shots": point["shots"], "failures": k, "rate": k / point["shots"],
                   "wilson95": [low, high]}
            if decoder == "mw":
                row["give_up"] = point["mw_give_up"]
                v, s, t, _ = ml.subset_ler(n, f, err, point["p"])
                row["subset_value"], row["subset_tail"] = v, t
                if t < TAIL_LIMIT * v:
                    expected = point["shots"] * (v + t / 2)
                    row["z_vs_subset"] = (k - expected) / math.sqrt(expected + (point["shots"] * s) ** 2
                                                                    + (point["shots"] * t / 2) ** 2)
            direct.append(row)
        entry["direct"] = direct
        b, sb, npts = power_law_fit([r["p"] for r in direct], [r["failures"] for r in direct], [r["shots"] for r in direct])
        entry["direct_fit_exponent"] = {"value": b, "sigma": sb, "points": npts,
                                        "p_min": min(r["p"] for r in direct), "p_max": max(r["p"] for r in direct)}
        low2 = sorted(direct, key=lambda r: r["p"])[:2]
        if all(r["failures"] > 0 for r in low2):
            slope = math.log(low2[1]["rate"] / low2[0]["rate"]) / math.log(low2[1]["p"] / low2[0]["p"])
            sigma = math.sqrt(1 / low2[0]["failures"] + 1 / low2[1]["failures"]) / math.log(low2[1]["p"] / low2[0]["p"])
            entry["direct_two_lowest_points_exponent"] = {"value": slope, "sigma": sigma,
                                                          "p": [low2[0]["p"], low2[1]["p"]]}
        out[decoder] = entry
    return out


# ----------------------------------------------------------------------------- census
FAMILY = {"V9": "2F", "V7minusV9": "2F", "V5minusV7": "2F", "random": "2F", "single": "1F", "bare": "bare"}


def census_groups(d: int):
    with open(RESULTS / ("census.csv" if d == 5 else f"census_d{d}.csv")) as handle:
        rows = list(csv.DictReader(handle))
    groups = defaultdict(list)
    for row in rows:
        distance = int(row["circuit_distance"])
        n = int(row["n_locations"])
        entry = dict(row, D=distance, group=f"{FAMILY[row['family']]} D={distance}", N=n,
                     mw_A1=n * float(row["mw_f1"]), mw_A2=math.comb(n, 2) * float(row["mw_f2"]),
                     mw_A3=math.comb(n, 3) * float(row["mw_f3"]))
        if "mw_f4_failures" in row:
            entry["mw_A4"] = math.comb(n, 4) * int(row["mw_f4_failures"]) / int(row["mw_f4_samples"])
        if row["bposd_f2"] != "":
            entry["bposd_A1"] = n * float(row["bposd_f1"])
            entry["bposd_A2"] = math.comb(n, 2) * float(row["bposd_f2"])
        groups[(row["noise"], entry["group"])].append(entry)
    return rows, groups


def quantiles(values):
    values = np.asarray(values, dtype=float)
    return {"n": int(len(values)), "min": float(values.min()), "median": float(np.median(values)),
            "max": float(values.max()), "n_zero": int((values == 0).sum())}


def census_summary(rows, groups, d: int):
    summary = {"n_rows": len(rows), "n_schedules": len(rows) // 2,
               "dem_set_equal_all": all(row["dem_set_equal"] == "True" for row in rows),
               "dem_max_rel_diff": max(float(row["dem_max_rel_diff"]) for row in rows),
               "distance_histogram": {}, "groups": {}}
    for family in ("V9", "V7minusV9", "V5minusV7", "random", "single", "bare"):
        for noise in ("standard", "noidle"):
            distances = [int(r["circuit_distance"]) for r in rows if r["family"] == family and r["noise"] == noise]
            values, counts = np.unique(distances, return_counts=True)
            summary["distance_histogram"][f"{family}/{noise}"] = {int(v): int(c) for v, c in zip(values, counts)}
    random_rows = [r for r in rows if r["family"] == "random" and r["noise"] == "standard"]
    valid_column = {5: "in_V5", 7: "in_V7"}[d]
    summary[f"random_{valid_column}_iff_D{d}"] = all(
        (r[valid_column] == "True") == (int(r["circuit_distance"]) == d) for r in random_rows)
    summary["distance_equal_in_both_noise_models"] = all(
        a["circuit_distance"] == b["circuit_distance"] for a, b in zip(rows[0::2], rows[1::2]))
    # prediction for the minimum-weight decoder: f_w = 0 for w <= floor((D-1)/2), f_w > 0 for w = ceil(D/2)
    violations = 0
    for row in rows:
        distance = int(row["circuit_distance"])
        f = {1: float(row["mw_f1"]), 2: float(row["mw_f2"]), 3: float(row["mw_f3"])}
        if "mw_f4_failures" in row:
            f[4] = int(row["mw_f4_failures"])
        t = (distance + 1) // 2
        if any(f[w] != 0 for w in range(1, t)) or f[t] <= 0:
            violations += 1
    summary["mw_leading_order_violations"] = violations
    for (noise, group), entries in sorted(groups.items()):
        item = {"N": quantiles([e["N"] for e in entries])}
        for key in ("mw_A1", "mw_A2", "mw_A3", "mw_A4", "bposd_A1", "bposd_A2"):
            if key in entries[0]:
                item[key] = quantiles([e[key] for e in entries])
        summary["groups"][f"{noise}/{group}"] = item
    return summary


# ----------------------------------------------------------------------------- figure
def set_style():
    plt.rcParams.update({
        "font.family": "serif", "mathtext.fontset": "stix", "font.serif": ["STIXGeneral", "Times New Roman", "DejaVu Serif"],
        "font.size": 8, "axes.labelsize": 8.5, "axes.titlesize": 8.5, "legend.fontsize": 7.2,
        "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "axes.linewidth": 0.6, "lines.linewidth": 1.1,
        "xtick.direction": "in", "ytick.direction": "in", "xtick.top": True, "ytick.right": True,
        "xtick.major.width": 0.6, "ytick.major.width": 0.6, "xtick.minor.width": 0.4, "ytick.minor.width": 0.4,
        "pdf.fonttype": 42, "savefig.dpi": 300,
    })


def panel_ler(ax, by_key, labels, style, noise, title, xlim, ylim, guides):
    p_grid = np.logspace(-6, -2, 161)
    for label in labels:
        unit = by_key[(label, noise)]
        _, colour, marker, linestyle = style[label]
        f, err, _ = f_table(unit, "mw")
        value, sigma, tail, _ = curve(unit["n_locations"], f, err, p_grid)
        ok = tail < TAIL_LIMIT * value
        ax.plot(p_grid[ok], value[ok], color=colour, linestyle=linestyle, zorder=2)
        ps, rate, low, high = [], [], [], []
        for point in unit["direct"]:
            k = point["mw_wrong"] + point["mw_give_up"]
            if k == 0:
                continue
            lo, hi = ml.wilson(k, point["shots"])
            ps.append(point["p"]); rate.append(k / point["shots"]); low.append(lo); high.append(hi)
        rate = np.array(rate)
        ax.errorbar(ps, rate, yerr=[rate - np.array(low), np.array(high) - rate], fmt=marker, color=colour,
                    markersize=4.2, markeredgecolor="white", markeredgewidth=0.4, elinewidth=0.7, capsize=1.5,
                    linestyle="none", zorder=3)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlim(*xlim); ax.set_ylim(*ylim)
    ax.set_xlabel(r"physical error rate $p$")
    ax.set_ylabel(r"logical error rate $p_L$")
    ax.set_title(title, loc="left")
    x0 = np.array([2e-6, 2e-5])
    for power, y0 in guides:
        ax.plot(x0, y0 * (x0 / x0[0]) ** power, color="0.55", linewidth=0.6, zorder=1)
        ax.text(x0[1] * 1.15, y0 * 10 ** power, rf"$p^{power}$", color="0.35", fontsize=7, va="center")
    ax.grid(True, which="major", color="0.9", linewidth=0.4, zorder=0)


def panel_exponent(ax, by_key, labels, style, noise, title, ymax):
    p_grid = np.logspace(-7, -2.2, 193)
    for label in labels:
        unit = by_key[(label, noise)]
        _, colour, marker, linestyle = style[label]
        f, err, _ = f_table(unit, "mw")
        value, sigma, tail, slope = curve(unit["n_locations"], f, err, p_grid)
        ok = tail < TAIL_LIMIT * value
        ax.plot(p_grid[ok], slope[ok], color=colour, linestyle=linestyle)
        idx = np.flatnonzero(ok)[::24]
        ax.plot(p_grid[idx], slope[idx], marker=marker, color=colour, linestyle="none", markersize=3.8,
                markeredgecolor="white", markeredgewidth=0.4)
    ax.set_xscale("log")
    ax.set_xlim(1e-7, 4e-3)
    ax.set_ylim(0.8, ymax + 0.25)
    ax.set_yticks(range(1, ymax + 1))
    ax.set_xlabel(r"physical error rate $p$")
    ax.set_ylabel(r"local exponent $\mathrm{d}\ln p_L/\mathrm{d}\ln p$")
    ax.set_title(title, loc="left")
    ax.grid(True, which="major", color="0.9", linewidth=0.4, zorder=0)


def legend_handles(labels, style):
    return [Line2D([], [], color=style[label][1], marker=style[label][2], linestyle=style[label][3], markersize=4.2,
                   markeredgecolor="white", markeredgewidth=0.4, label=style[label][0]) for label in labels]


def make_figure_d5(units, groups, path):
    set_style()
    style = STYLE[5]
    fig, axes = plt.subplots(2, 2, figsize=(7.0, 6.1))
    by_key = {(u["label"], u["noise"]): u for u in units}
    labels = [label for label in style if (label, "standard") in by_key]
    panel_ler(axes[0, 0], by_key, labels, style, "standard", "(a) minimum-weight decoder, with idle errors",
              (1e-6, 2e-3), (1e-10, 1e-1), ((1, 3e-5), (2, 3e-5), (3, 3e-5)))
    panel_ler(axes[0, 1], by_key, labels, style, "noidle", "(b) minimum-weight decoder, without idle errors",
              (1e-6, 6e-3), (1e-12, 1e-1), ((1, 1e-5), (2, 1e-5), (3, 1e-5)))
    panel_exponent(axes[1, 0], by_key, labels, style, "noidle", "(c) local exponent, without idle errors", 4)

    # (d): census of the p^2 coefficient
    ax = axes[1, 1]
    order = ["2F D=5", "2F D=4", "2F D=3", "2F D=2", "1F D=4", "1F D=3", "1F D=2", "bare D=4", "bare D=3", "bare D=2"]
    order = [g for g in order if ("standard", g) in groups]
    colour_of = {"2F D=5": "#2a78d6", "2F D=4": "#eb6834", "2F D=3": "#6250d6", "2F D=2": "#e34948",
                 "1F D=4": "#1baf7a", "1F D=3": "#008300", "1F D=2": "#008300",
                 "bare D=4": "#52514e", "bare D=3": "#52514e", "bare D=2": "#52514e"}
    floor = 4.0
    rng = np.random.default_rng(0)
    for position, group in enumerate(order):
        entries = groups[("standard", group)]
        for key, offset, filled in (("mw_A2", -0.17, True), ("bposd_A2", 0.17, False)):
            values = np.array([e[key] for e in entries])
            shown = np.where(values > 0, values, floor)
            x = position + offset + rng.uniform(-0.11, 0.11, len(values))
            ax.plot(x, shown, linestyle="none", marker="o" if filled else "s", markersize=2.6,
                    markerfacecolor=colour_of[group] if filled else "none", markeredgecolor=colour_of[group],
                    markeredgewidth=0.5, alpha=0.8)
    ax.set_yscale("log")
    ax.set_ylim(2.2, 6e4)
    ax.axhline(8.0, color="0.6", linewidth=0.5, linestyle=(0, (4, 3)))
    ax.text(0.55, floor, "exactly 0 (all 49)", fontsize=7, color="0.25", va="center", ha="left")
    ax.set_xticks(range(len(order)))
    ax.set_xticklabels([g.replace(" D=", "\n$D$=").replace("2F", "2 fl.").replace("1F", "1 fl.").replace("bare", "none")
                        for g in order], fontsize=6.6)
    ax.set_xlim(-0.6, len(order) - 0.4)
    ax.set_ylabel(r"coefficient $A_2$ of $p^2$ in $p_L$")
    ax.set_title("(d) sampled schedules, with idle errors", loc="left")
    ax.legend(handles=[Line2D([], [], linestyle="none", marker="o", color="0.25", markersize=3.5, label="minimum-weight decoder"),
                       Line2D([], [], linestyle="none", marker="s", markerfacecolor="none", color="0.25", markersize=3.5, label="BP+OSD")],
              loc="upper right", frameon=False, handletextpad=0.2, borderaxespad=0.3, ncol=2, columnspacing=1.0)
    ax.grid(True, axis="y", which="major", color="0.9", linewidth=0.4, zorder=0)

    fig.legend(handles=legend_handles(labels, style), loc="upper center", ncol=3, frameon=False,
               bbox_to_anchor=(0.5, 1.0), columnspacing=1.4, handlelength=2.6)
    fig.tight_layout(rect=(0, 0, 1, 0.925), h_pad=1.2, w_pad=1.0)
    fig.savefig(path)
    if PREVIEW_DIR:
        fig.savefig(Path(PREVIEW_DIR) / "logical_error_rates_preview.png", dpi=170)
    plt.close(fig)


def make_figure_d7(units, path):
    set_style()
    style = STYLE[7]
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 3.25))
    by_key = {(u["label"], u["noise"]): u for u in units}
    labels = [label for label in style if (label, "standard") in by_key]
    style = dict(style)
    for label in labels:   # put the measured distance into the legend where the label does not state it
        if label in ("2F-V5", "bare"):
            text, *rest = style[label]
            style[label] = (text + rf" ($D={by_key[(label, 'standard')]['circuit_distance']}$)", *rest)
    panel_ler(axes[0], by_key, labels, style, "standard", "(a) with idle errors",
              (1e-6, 3e-3), (1e-14, 1e-1), ((2, 3e-7), (3, 3e-7), (4, 3e-7)))
    panel_ler(axes[1], by_key, labels, style, "noidle", "(b) without idle errors",
              (1e-6, 8e-3), (1e-16, 1e-1), ((2, 1e-7), (3, 1e-7), (4, 1e-7)))
    panel_exponent(axes[2], by_key, labels, style, "noidle", "(c) local exponent, no idle errors", 5)
    fig.legend(handles=legend_handles(labels, style), loc="upper center", ncol=3, frameon=False,
               bbox_to_anchor=(0.5, 1.0), columnspacing=1.4, handlelength=2.6)
    fig.tight_layout(rect=(0, 0, 1, 0.86), w_pad=0.8)
    fig.savefig(path)
    if PREVIEW_DIR:
        fig.savefig(Path(PREVIEW_DIR) / "logical_error_rates_d7_preview.png", dpi=170)
    plt.close(fig)


# ----------------------------------------------------------------------------- tables
def fmt(x, digits=3):
    if x is None:
        return "n/a"
    if x == 0:
        return "0"
    return f"{x:.{digits}g}"


def tables(summary_units, census, d: int):
    lines = []
    orders = [1, 2, 3] if d == 5 else [1, 2, 3, 4]
    for noise in ("standard", "noidle"):
        lines.append(f"### d = {d}: representative gadgets, {NOISE_TITLE[noise]} (minimum-weight decoder)\n")
        lines.append("| gadget | D | N | " + " | ".join(f"f_{w}" for w in orders) + " | " + " | ".join(f"A_{w}" for w in orders) +
                     " | leading order | p_x | exponent at p=1e-6 | exponent at p=1e-4 |")
        lines.append("|---|---|---|" + "---|" * (2 * len(orders) + 4))
        for u in summary_units:
            if u["noise"] != noise:
                continue
            m = u["mw"]
            def f_cell(w):
                text = fmt(m["f"][w])
                if m["f_counts"][w] is not None:
                    text += f" ± {fmt(m['f_sigma'][w], 1)}"
                return text
            lines.append("| " + " | ".join(
                [u["label"], str(u["circuit_distance"]), str(u["n_locations"])] + [f_cell(w) for w in orders] +
                [fmt(m["coefficient"][w]) for w in orders] +
                [str(m["leading_order"]), fmt(m.get("crossover_p_leading_equals_next"), 2),
                 f"{m['local_exponent']['1e-06']:.2f}", f"{m['local_exponent']['0.0001']:.2f}"]) + " |")
        lines.append("")
        lines.append(f"### d = {d}: direct Monte Carlo, {NOISE_TITLE[noise]}: failures MW; failures BP+OSD / shots\n")
        ps = [r["p"] for r in next(u for u in summary_units if u["noise"] == noise)["mw"]["direct"]]
        lines.append("| gadget | " + " | ".join(f"p = {p:g}" for p in ps) + " | fitted exponent MW | fitted exponent BP+OSD |")
        lines.append("|---|" + "---|" * (len(ps) + 2))
        for u in summary_units:
            if u["noise"] != noise:
                continue
            cells = [f"{a['failures']}; {b['failures']} / {a['shots']:.0e}".replace("e+0", "e")
                     for a, b in zip(u["mw"]["direct"], u["bposd"]["direct"])]
            fm_, fb = u["mw"]["direct_fit_exponent"], u["bposd"]["direct_fit_exponent"]
            lines.append(f"| {u['label']} | " + " | ".join(cells) +
                         f" | {fm_['value']:.2f} ± {fm_['sigma']:.2f} | {fb['value']:.2f} ± {fb['sigma']:.2f} |")
        lines.append("")
        lines.append(f"### d = {d}: logical error rate from the subset formula, {NOISE_TITLE[noise]} (minimum-weight decoder)\n")
        grid = ["1e-06", "1e-05", "0.0001", "0.001"] if noise == "noidle" else ["1e-06", "1e-05", "3e-05", "0.0001"]
        lines.append("| gadget | " + " | ".join(f"p = {float(p):g}" for p in grid) + " | ratio to 2F-V9 at these p |")
        lines.append("|---|" + "---|" * (len(grid) + 1))
        reference = next(u for u in summary_units if u["noise"] == noise and u["label"] == "2F-V9")["mw"]["subset_ler"]
        for u in summary_units:
            if u["noise"] != noise:
                continue
            s = u["mw"]["subset_ler"]
            lines.append(f"| {u['label']} | " + " | ".join(fmt(s[p]["value"]) for p in grid) + " | " +
                         ", ".join(f"{s[p]['value'] / reference[p]['value']:.3g}" for p in grid) + " |")
        lines.append("")
    lines.append(f"### d = {d}: BP+OSD, exact low-order failure probabilities of the representatives\n")
    lines.append("| gadget | noise | D | f_1 | f_2 | A_2 (BP+OSD) | A_2 (minimum weight) | leading order (BP+OSD) | leading order (minimum weight) |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for u in summary_units:
        b = u["bposd"]
        lines.append(f"| {u['label']} | {u['noise']} | {u['circuit_distance']} | {fmt(b['f'][1])} | {fmt(b['f'][2])} | "
                     f"{fmt(b['coefficient'][2])} | {fmt(u['mw']['coefficient'][2])} | {b['leading_order']} | {u['mw']['leading_order']} |")
    lines.append("")
    lines.append(f"### d = {d}: census (sampled schedules), coefficients A_w = C(N, w) f_w, median [min, max]\n")
    keys = ["mw_A1", "mw_A2", "mw_A3"] + (["mw_A4"] if d == 7 else []) + ["bposd_A2"]
    lines.append("| noise | class | n | N | " + " | ".join(k.replace("mw_", "").replace("bposd_A2", "A_2 (BP+OSD)").replace("A", "A_").replace("A__", "A_") + ("" if "bposd" in k else " (MW)") for k in keys) + " |")
    lines.append("|---|---|---|---|" + "---|" * len(keys))
    for key, item in census["groups"].items():
        noise, group = key.split("/")

        def cell(name):
            if name not in item:
                return "n/a"
            q = item[name]
            if q["max"] == 0:
                return "0 (all)"
            return f"{fmt(q['median'])} [{fmt(q['min'])}, {fmt(q['max'])}]"
        lines.append(f"| {noise} | {group} | {item['N']['n']} | {item['N']['median']:.0f} [{item['N']['min']:.0f}, {item['N']['max']:.0f}] | "
                     + " | ".join(cell(k) for k in keys) + " |")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--d", type=int, default=5, choices=(5, 7))
    parser.add_argument("--preview", default=None, help="directory for a PNG copy of the figure")
    args = parser.parse_args()
    global PREVIEW_DIR
    PREVIEW_DIR = args.preview
    d = args.d
    suffix = "" if d == 5 else f"_d{d}"
    data = json.loads((RESULTS / f"main{suffix}.json").read_text())
    units = data["results"]
    rows, groups = census_groups(d)
    summary_units = [analyse_unit(unit) for unit in units]
    census = census_summary(rows, groups, d)
    z = [r["z_vs_subset"] for u in summary_units for r in u["mw"]["direct"] if "z_vs_subset" in r]
    summary = {"meta": data["meta"], "census": census, "units": summary_units,
               "direct_vs_subset": {"points_compared": len(z), "max_abs_z": max(map(abs, z)) if z else None,
                                    "rms_z": float(np.sqrt(np.mean(np.square(z)))) if z else None,
                                    "n_abs_z_above_2": int(sum(abs(v) > 2 for v in z)),
                                    "n_abs_z_above_3": int(sum(abs(v) > 3 for v in z))}}
    (RESULTS / f"summary{suffix}.json").write_text(json.dumps(summary, indent=1))
    (RESULTS / f"tables{suffix}.md").write_text(tables(summary_units, census, d))
    if d == 5:
        make_figure_d5(units, groups, HERE / "logical_error_rates.pdf")
    else:
        make_figure_d7(units, HERE / "logical_error_rates_d7.pdf")
    print(json.dumps(summary["direct_vs_subset"]), json.dumps({k: v for k, v in census.items() if k != "groups"}))


if __name__ == "__main__":
    main()
