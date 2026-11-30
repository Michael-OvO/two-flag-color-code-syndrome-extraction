"""F2: the two-flag gadget of a weight-8 check and the single-flag gadget of a weight-4 check.

Schedule shown: data order pi = (0, 6, 7, 2, 3, 1, 4, 5), placement
``12DDD1DDDD2D``.  The script checks that this schedule is in the certified
list ``certify/results/d9_valid.txt.gz`` (hence valid at d = 5, 7 and 9, which
it also checks in the d = 5 and d = 7 lists).  The events come from
``twoflag.schedule.Schedule.events`` and ``twoflag.schedule.W4_EVENTS``, the
flag windows from ``twoflag.placements.flag_gaps``.
"""
from __future__ import annotations

import gzip
import math

import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, Polygon, Rectangle

import gadgetdraw as gd
import lattice
import pubstyle as ps
from twoflag.placements import flag_gaps, placement_id
from twoflag.schedule import W4_EVENTS, Schedule

NAME = "fig02_gadget"
PI = (0, 6, 7, 2, 3, 1, 4, 5)
PLACEMENT = "12DDD1DDDD2D"
DX, DY = 18.0, 13.5  # points between events / wires
HEIGHT = 2.9  # inches


def certified_membership(pi, placement) -> dict[int, bool]:
    line = f"{placement} {''.join(map(str, pi))}"
    member = {}
    for d in (5, 7, 9):
        with gzip.open(ps.ROOT / "certify" / "results" / f"d{d}_valid.txt.gz", "rt") as fh:
            member[d] = any(row.strip() == line for row in fh)
    return member


def draw_window_diagram(ax, schedule: Schedule, x0: float, y0: float) -> None:
    """The eight data CNOTs as boxes, the nine gaps between them, and the two flag windows as bars."""
    pitch, box = 13.6, 10.0
    centres = [x0 + (g + 0.5) * pitch for g in range(8)]
    for g, x in enumerate(centres):
        ax.add_patch(Rectangle((x - box / 2, y0 - box / 2), box, box, fc="white", ec=ps.BLACK, lw=0.5))
        ax.text(x, y0 - 0.2, str(schedule.pi[g]), ha="center", va="center_baseline", fontsize=ps.FS_SMALL)
    gap_x = [x0 + g * pitch for g in range(9)]
    for g, x in enumerate(gap_x):
        ax.plot([x, x], [y0 - box / 2 - 1.5, y0 - box / 2 - 4.5], color=ps.BLACK, lw=0.5)
        ax.text(x, y0 - box / 2 - 5.5, str(g), ha="center", va="top", fontsize=ps.FS_TINY)
    ax.text(x0 - 5, y0 - box / 2 - 5.5, "gap", ha="right", va="top", fontsize=ps.FS_TINY)
    ax.text(x0 - 5, y0, r"$\pi$", ha="right", va="center", fontsize=ps.FS)
    for k, (start, end) in enumerate(flag_gaps(schedule.placement)):
        y = y0 + box / 2 + 6.5 + 8.5 * (1 - k)
        colour = ps.FLAG_COLORS[k]
        ax.plot([gap_x[start], gap_x[end]], [y, y], color=colour, lw=1.6, solid_capstyle="butt")
        for x in (gap_x[start], gap_x[end]):
            ax.plot([x, x], [y - 2.6, y + 2.6], color=colour, lw=1.0)
        ax.text(gap_x[end] + 4, y, rf"flag {k + 1}: $({start},{end})$", ha="left", va="center",
                fontsize=ps.FS_SMALL, color=colour)


def draw_order_octagon(ax, pi, cx: float, cy: float, radius: float) -> None:
    """The octagon with its local labels (orientation of F1) and the order of the data CNOTs as arrows."""
    position = {i: (cx + radius * math.cos(math.radians(a)), cy + radius * math.sin(math.radians(a)))
                for i, a in lattice.LABEL_ANGLE.items()}
    order = sorted(position, key=lambda i: lattice.LABEL_ANGLE[i])
    ax.add_patch(Polygon([position[i] for i in order], closed=True, fc=ps.PALEGREY, ec=ps.BLACK, lw=0.8,
                         joinstyle="round", zorder=1))
    r_node = 4.6
    for a, b in zip(pi, pi[1:]):
        (xa, ya), (xb, yb) = position[a], position[b]
        length = math.hypot(xb - xa, yb - ya)
        ux, uy = (xb - xa) / length, (yb - ya) / length
        ax.add_patch(FancyArrowPatch((xa + ux * r_node, ya + uy * r_node), (xb - ux * (r_node + 0.6), yb - uy * (r_node + 0.6)),
                                     arrowstyle="-|>,head_length=3.2,head_width=1.5", mutation_scale=1.0,
                                     color="#404040", lw=0.6, shrinkA=0, shrinkB=0, zorder=2))
    for i, (x, y) in position.items():
        first = i == pi[0]
        ax.add_patch(Circle((x, y), r_node, fc="#303030" if first else "white", ec=ps.BLACK, lw=0.5, zorder=3))
        ax.text(x, y - 0.2, str(i), ha="center", va="center_baseline", fontsize=ps.FS_TINY,
                color="white" if first else ps.BLACK, zorder=4)


def main() -> dict:
    ps.apply()
    lattice.verify()
    schedule = Schedule(PI, PLACEMENT)
    member = certified_membership(PI, PLACEMENT)
    assert all(member.values()), f"the example schedule is not in every certified list: {member}"
    events = schedule.events()
    assert "".join("D" if kind == "d" else str(index + 1) for kind, index in events) == PLACEMENT
    assert tuple(index for kind, index in events if kind == "d") == PI

    fig = plt.figure(figsize=(ps.DBL, HEIGHT))
    # ---------------------------------------------------------------- (a) weight-8 gadget
    ax = gd.pt_axes(fig, 0.0, 0.0, 4.3, HEIGHT)
    top = HEIGHT * 72
    x0 = 66.0
    geometry = gd.draw_gadget(ax, events, data_rows=range(8), x0=x0, y_top=top - 23, dx=DX, dy=DY)
    ax.text(2, top - 2, "(a)", ha="left", va="top", fontsize=ps.FS_PANEL)
    y_data_mid = 0.5 * (geometry.y_data[0] + geometry.y_data[7])
    ax.text(x0 - 1.1 * DX - 16, y_data_mid, "data qubit (local label)", ha="center", va="center", rotation=90,
            fontsize=ps.FS)
    y_rows = [geometry.y_data[7] - 15 - 10.5 * k for k in range(3)]
    for (kind, index), x, p in zip(events, geometry.x_event, range(len(events))):
        colour = ps.BLACK if kind == "d" else ps.FLAG_COLORS[index]
        ax.text(x, y_rows[0], str(p), ha="center", va="center", fontsize=ps.FS_SMALL)
        ax.text(x, y_rows[1], ps.tt(PLACEMENT[p]), ha="center", va="center", fontsize=ps.FS, color=colour)
        if kind == "d":
            ax.text(x, y_rows[2], str(index), ha="center", va="center", fontsize=ps.FS_SMALL)
    for y, text in zip(y_rows, ("position $p$", "placement $P$", r"data order $\pi$")):
        ax.text(x0 - 0.7 * DX, y, text, ha="right", va="center", fontsize=ps.FS_SMALL)
    # ---------------------------------------------------------------- (b) weight-4 gadget
    left_b = 4.62
    ax = gd.pt_axes(fig, left_b, 0.0, ps.DBL - left_b, HEIGHT)
    ax.text(0, top - 2, "(b)", ha="left", va="top", fontsize=ps.FS_PANEL)
    gd.draw_gadget(ax, W4_EVENTS, data_rows=range(4), x0=42.0, y_top=top - 23, dx=DX, dy=DY, wire_labels=False)
    # ---------------------------------------------------------------- (c) windows and order
    ax.text(0, 101, "(c)", ha="left", va="top", fontsize=ps.FS_PANEL)
    draw_window_diagram(ax, schedule, x0=16.0, y0=21.5)
    draw_order_octagon(ax, PI, cx=132.0, cy=75.5, radius=22.0)
    ax.text(97.0, 75.5, "order of the\ndata CNOTs", ha="right", va="center", fontsize=ps.FS_SMALL, linespacing=1.15)
    ps.save(fig, NAME)
    numbers = {
        "figure": NAME, "pi": list(PI), "placement": PLACEMENT, "placement_id": placement_id(PLACEMENT),
        "in_certified_valid_list": {str(d): bool(v) for d, v in member.items()},
        "events": [list(e) for e in events], "w4_events": [list(e) for e in W4_EVENTS],
        "flag_gaps": [list(g) for g in flag_gaps(PLACEMENT)],
        "sources": ["certify/results/d5_valid.txt.gz", "certify/results/d7_valid.txt.gz",
                    "certify/results/d9_valid.txt.gz", "twoflag/schedule.py", "twoflag/placements.py"],
    }
    ps.write_numbers(NAME, numbers)
    return numbers


if __name__ == "__main__":
    main()
