"""F4: the number of distance-preserving schedules at d = 5, 7, 9 and the nesting of the three sets.

Data: ``certify/results/certificate_summary.json`` (counts, space size, the
3,072 schedules of V7 minus V9 and their certified minimum bad weight) and the
certified lists ``certify/results/d{5,7,9}_valid.txt.gz`` (distinct data
orders, placements that carry a valid schedule, set inclusions).  The script
asserts that the lists have the certified lengths, that V9 is a subset of V7
and V7 of V5, and that the set differences have the sizes drawn.
"""
from __future__ import annotations

import math

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

import certdata
import gadgetdraw as gd
import pubstyle as ps

NAME = "fig04_counts"
N_ORDERS = math.factorial(8)
HEIGHT = 3.0


def main() -> dict:
    ps.apply()
    summary = certdata.summary()
    distances = certdata.DISTANCES
    derived = {d: certdata.derived_counts(d) for d in distances}
    sets = {d: set(certdata.valid_list(d)) for d in distances}
    assert sets[9] <= sets[7] <= sets[5], "the certified lists are not nested"
    space = summary["distances"]["5"]["space"]
    assert all(summary["distances"][str(d)]["space"] == space for d in distances)
    n_placements = space // N_ORDERS
    assert n_placements * N_ORDERS == space and n_placements == 954
    gap = summary["distances"]["9"]["gap_exact_weight"]
    assert gap["certified"] and gap["n"] == len(sets[7] - sets[9]) == gap["lower_bound_confirmed"]
    assert gap["plain_search_cross_check"]["lower_bound_confirmed"] == gap["n"]
    only5 = len(sets[5] - sets[7])
    diff = summary["distances"]["7"]["difference_min_weight"]
    assert diff["n"] == only5 and sorted(diff["min_weight_histogram"]) == ["5", "6"]

    fig = plt.figure(figsize=(ps.COL, HEIGHT))
    # ---------------------------------------------------------------- (a) counts
    ax = fig.add_axes((0.135, 0.42, 0.845, 0.525))
    series = [
        ("valid", f"schedules $(P,\\pi)$, of {ps.mathnum(space)}", space, ps.BLUE, "o", "-", True),
        ("distinct_pi", f"data orders $\\pi$, of {ps.mathnum(N_ORDERS)}", N_ORDERS, ps.VERMILLION, "s", "--", False),
        ("valid_placements", f"placements $P$, of {ps.mathnum(n_placements)}", n_placements, ps.BLACK, "^", ":", False),
    ]
    for key, label, total, colour, marker, style, filled in series:
        values = [derived[d][key] for d in distances]
        ax.plot(distances, values, style, color=colour, marker=marker, ms=4.2, lw=0.9, mew=0.8,
                mfc=colour if filled else "white", label=label, zorder=3, clip_on=False)
        for d, value in zip(distances, values):
            ax.annotate(ps.mathnum(value), (d, value), xytext=(4.5, 3.5), textcoords="offset points",
                        fontsize=ps.FS_SMALL, color=colour, ha="left", va="bottom")
    ax.set_yscale("log")
    ax.set_xlim(4.35, 10.45)
    ax.set_ylim(40, 6e6)
    ax.set_xticks(distances)
    ax.set_xlabel("code distance $d$", labelpad=1.5)
    ax.set_ylabel("number valid at $d$", labelpad=2)
    ax.legend(loc="upper right", bbox_to_anchor=(1.01, 1.03), handlelength=2.2, labelspacing=0.25)
    ps.panel_label(ax, "(a)", x=-0.155, y=1.0, dy=1)
    # ---------------------------------------------------------------- (b) nesting
    width_in, height_in = ps.COL, 0.92
    bx = gd.pt_axes(fig, 0.0, 0.0, width_in, height_in)
    w, h = width_in * 72, height_in * 72
    bx.text(1, h - 1, "(b)", ha="left", va="top", fontsize=ps.FS_PANEL)
    boxes = [  # (left, bottom, width, height, face colour)
        (20.0, 3.0, w - 24.0, h - 8.0, "#FFFFFF"),
        (88.0, 7.0, w - 96.0, h - 16.0, "#DCE9F5"),
        (176.0, 11.0, w - 188.0, h - 24.0, "#9CC3E6"),
    ]
    for left, bottom, width, height, colour in boxes:
        bx.add_patch(FancyBboxPatch((left, bottom), width, height, boxstyle="round,pad=0,rounding_size=4",
                                    fc=colour, ec=ps.BLACK, lw=0.6))
    mid = 3.0 + (h - 8.0) / 2 - 3.5
    bx.text(25.0, h - 8.5, rf"$V_5$: {ps.mathnum(len(sets[5]))}", ha="left", va="top", fontsize=ps.FS_SMALL)
    bx.text(93.0, h - 12.5, rf"$V_7$: {ps.mathnum(len(sets[7]))}", ha="left", va="top", fontsize=ps.FS_SMALL)

    def entry(x, title, count, note=None):
        lines = [title, ps.mathnum(count)] + ([note] if note else [])
        offsets = [6.0, -3.0, -12.0] if note else [3.0, -6.5]
        for line, dy in zip(lines, offsets):
            bx.text(x, mid + dy, line, ha="center", va="center", fontsize=ps.FS_SMALL)

    entry(0.5 * (20.0 + 88.0), r"$V_5\setminus V_7$", only5, r"$w^{*}\in\{5,6\}$")
    entry(0.5 * (88.0 + 176.0), r"$V_7\setminus V_9$", gap["n"], r"$w^{*}=8$ at $d=9$")
    mid += 3.5
    entry(176.0 + 0.5 * (w - 188.0), r"$V_9$", len(sets[9]))
    ps.save(fig, NAME)
    numbers = {
        "figure": NAME, "space": space, "placements": n_placements, "orders": N_ORDERS,
        "per_distance": {str(d): {k: v for k, v in derived[d].items() if k != "placements"} for d in distances},
        "nested": True, "V5_minus_V7": only5, "V7_minus_V9": gap["n"], "V9": len(sets[9]),
        "gap_minimum_bad_weight": 8, "diff_min_weight_histogram": diff["min_weight_histogram"], "gap_certified": bool(gap["certified"]),
        "sources": ["certify/results/certificate_summary.json"] + [f"certify/results/d{d}_valid.txt.gz" for d in distances],
    }
    ps.write_numbers(NAME, numbers)
    return numbers


if __name__ == "__main__":
    main()
