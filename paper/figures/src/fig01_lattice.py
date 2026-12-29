"""F1: the 4.8.8 triangular patches of distance 5, 7 and 9.

Data: check supports of ``twoflag/codes.py``; coordinates from
``twoflag/analysis/geometry.py`` (embedding of the supports into the regular
4.8.8 tiling), corner qubits placed by ``lattice.patch``.  ``lattice.verify``
is run first: the figure is only drawn if every polygon is a check, every
qubit appears, the colouring is proper, and the local labels have the same
orientation on every octagon.
"""
from __future__ import annotations

import math

import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon

import lattice
import pubstyle as ps

NAME = "fig01_lattice"
DISTANCES = (5, 7, 9)
QUBIT_RADIUS = 0.105  # tiling units
GAP = 0.42  # between patches
MARGIN = 0.16
LABEL_ROOM = 0.42  # above the patches, for the panel labels
INSET_SCALE = 1.22


def draw_patch(ax, p: lattice.Patch, ox: float, oy: float) -> None:
    def at(q):
        return (p.xy[q][0] + ox, p.xy[q][1] + oy)

    # the three sides, in the colour of the boundary; the faces cover the inner half of the line
    for colour, edges in p.sides:
        for a, b in edges:
            (xa, ya), (xb, yb) = at(a), at(b)
            ax.plot([xa, xb], [ya, yb], color=ps.FACE_EDGE[colour], lw=3.4, solid_capstyle="round", zorder=1)
    for check, cycle in enumerate(p.cycles):
        ax.add_patch(Polygon([at(q) for q in cycle], closed=True, fc=ps.FACE_TINT[p.colours[check]],
                             ec="#404040", lw=0.45, joinstyle="round", zorder=2))
    for block, row in enumerate(p.code.weight8):
        cx, cy = p.centres[row]
        ax.add_patch(Polygon([at(q) for q in p.cycles[row]], closed=True, fc="none", ec=ps.BLACK, lw=1.0,
                             joinstyle="round", zorder=3))
        ax.text(cx + ox, cy + oy, rf"$b={block}$", ha="center", va="center", fontsize=ps.FS, zorder=4)
    for q in range(p.code.n):
        x, y = at(q)
        ax.add_patch(Circle((x, y), QUBIT_RADIUS, fc="white", ec=ps.BLACK, lw=0.45, zorder=5))
        ax.text(x, y - 0.004, str(q), ha="center", va="center_baseline", fontsize=ps.FS_TINY, zorder=6)


def draw_label_inset(ax, cx: float, cy: float, angles: dict[int, float]) -> None:
    """One octagon with the local labels 0..7 at the directions found on every octagon of the patches."""
    r = lattice.RADIUS * INSET_SCALE
    order = sorted(angles, key=lambda i: angles[i])
    corners = [(cx + r * math.cos(math.radians(angles[i])), cy + r * math.sin(math.radians(angles[i]))) for i in order]
    ax.add_patch(Polygon(corners, closed=True, fc="white", ec=ps.BLACK, lw=1.0, joinstyle="round", zorder=3))
    for i, (x, y) in zip(order, corners):
        ax.add_patch(Circle((x, y), QUBIT_RADIUS * 1.08, fc="#303030", ec=ps.BLACK, lw=0.45, zorder=5))
        ax.text(x, y - 0.004, rf"\textbf{{{i}}}" if ps.USE_TEX else str(i), ha="center", va="center_baseline",
                fontsize=ps.FS_SMALL, color="white", zorder=6)
    ax.text(cx, cy, "local\nlabels", ha="center", va="center", fontsize=ps.FS, linespacing=1.1, zorder=4)


def draw_legend(ax, x: float, y: float) -> None:
    """Two entries: what an octagon is and what the other faces are.  Shapes only, without the face colours."""
    scale = 0.34
    r = lattice.RADIUS * scale
    rows = [(y + 0.26, "weight-8 check $b$: two flag qubits"), (y - 0.26, "weight-4 check: one flag qubit")]
    octagon = [(x + r * math.cos(math.radians(22.5 + 45 * k)), rows[0][0] + r * math.sin(math.radians(22.5 + 45 * k)))
               for k in range(8)]
    ax.add_patch(Polygon(octagon, closed=True, fc="white", ec=ps.BLACK, lw=1.0, joinstyle="round"))
    half = 0.5 * scale * 0.62
    cx, cy = x - 0.11, rows[1][0]
    ax.add_patch(Polygon([(cx + half, cy), (cx, cy + half), (cx - half, cy), (cx, cy - half)], closed=True,
                         fc="white", ec="#404040", lw=0.45, joinstyle="round"))
    cx = x + 0.12
    trapezoid = [(cx - 0.05, cy - r), (cx - 0.05, cy + r), (cx + 0.07, cy + 0.42 * r), (cx + 0.07, cy - 0.42 * r)]
    ax.add_patch(Polygon(trapezoid, closed=True, fc="white", ec="#404040", lw=0.45, joinstyle="round"))
    for row_y, text in rows:
        ax.text(x + 0.36, row_y, text, ha="left", va="center", fontsize=ps.FS)


def main() -> dict:
    ps.apply()
    facts = lattice.verify(DISTANCES)
    patches = [lattice.patch(d) for d in DISTANCES]
    extents = []
    for p in patches:
        xs = [x for x, _ in p.xy]
        ys = [y for _, y in p.xy]
        extents.append((min(xs), max(xs), min(ys), max(ys)))
    widths = [e[1] - e[0] for e in extents]
    heights = [e[3] - e[2] for e in extents]
    total_width = sum(widths) + GAP * (len(patches) - 1) + 2 * (MARGIN + QUBIT_RADIUS)
    total_height = max(heights) + 2 * (MARGIN + QUBIT_RADIUS) + LABEL_ROOM
    unit = ps.DBL / total_width  # inches per tiling unit
    fig = plt.figure(figsize=(ps.DBL, total_height * unit))
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_xlim(0, total_width)
    ax.set_ylim(-total_height + LABEL_ROOM + MARGIN + QUBIT_RADIUS, LABEL_ROOM + MARGIN + QUBIT_RADIUS)
    ax.set_aspect("equal")
    ax.axis("off")
    x_left = MARGIN + QUBIT_RADIUS
    lefts = []
    for p, extent, width, letter in zip(patches, extents, widths, "abc"):
        ox, oy = x_left - extent[0], -extent[3]  # top edge of every patch at y = 0
        draw_patch(ax, p, ox, oy)
        ax.text(x_left - QUBIT_RADIUS, QUBIT_RADIUS + 0.2, rf"({letter})\; $d={p.d}$, $n={p.code.n}$",
                ha="left", va="bottom", fontsize=ps.FS_PANEL)
        lefts.append(x_left)
        x_left += width + GAP
    # panel (d): local labels, in the free corner below the d = 5 patch and the hypotenuse of d = 7
    inset_x = lefts[0] + 0.5 * INSET_SCALE + 0.12
    inset_y = -max(heights) + 0.5 * INSET_SCALE + 0.02
    draw_label_inset(ax, inset_x, inset_y, lattice.LABEL_ANGLE)
    ax.text(lefts[0] - QUBIT_RADIUS, inset_y + 0.5 * INSET_SCALE + 0.2, "(d)", ha="left", va="bottom",
            fontsize=ps.FS_PANEL)
    draw_legend(ax, inset_x + 0.5 * INSET_SCALE + 0.75, inset_y)
    ps.save(fig, NAME)
    numbers = {"figure": NAME, "sources": ["twoflag/codes.py", "twoflag/analysis/geometry.py"],
               "checks_passed": "lattice.verify", "facts": {str(k): v for k, v in facts.items()},
               "inches_per_tiling_unit": round(unit, 4)}
    ps.write_numbers(NAME, numbers)
    return numbers


if __name__ == "__main__":
    main()
