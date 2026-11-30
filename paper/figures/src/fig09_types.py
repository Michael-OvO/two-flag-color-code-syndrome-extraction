"""F9: the two types of octagons and their reduced danger profiles.

For a weight-8 check b of the distance-d code and a local pattern E, m_d^b(E)
is the least number of data faults that complete E to a logical operator.  On
the codes of distance 5, 7 and 9 every octagon has
m_d^b(E) = (d - 5) + mu_type(rho_b^{-1} E) with one of two profiles mu
(``twoflag.analysis.structure.block_types``; an exact computation for these
three codes, a conjecture for larger d).

(a) which octagon is of which type; (b), (c) the two profiles as functions of
the number of qubits of E in each label orbit of the profile's symmetry group;
(d) the number of patterns per value of mu.

Data: profiles from ``twoflag.analysis.structure`` /
``twoflag.analysis.common.danger_profile`` (computed from the check supports),
label orbits from ``figures/analysis_summary.json`` (``structure.aut_*``).
Self-checks: each profile depends on E only through the orbit counts used as
axes; the profile histograms equal ``structure.danger_histograms`` of the
summary file shifted by d - 5; every octagon of d = 5, 7, 9 matches one type.
"""
from __future__ import annotations

import json
import math
from collections import Counter

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap
from matplotlib.patches import Circle, Polygon, Rectangle

import lattice
import pubstyle as ps
from twoflag.analysis import structure

NAME = "fig09_types"
HEIGHT = 3.36
TYPE_STYLE = {"interior": {"fc": "#9CC3E6", "hatch": None, "hc": "#9CC3E6"},
              "boundary": {"fc": "#FCEBC8", "hatch": "////", "hc": "#C98A00"}}
MU_COLOURS = ["#003A5D", ps.BLUE, "#7FB2DC", "#CFE2F3", "#FFFFFF"]  # mu = 1 (dark) ... 5 (white)
CELL = 0.19  # inches


def orbit_table(profile: np.ndarray, orbits) -> np.ndarray:
    """mu as an array indexed by the number of qubits of E in each orbit; asserts that this is well defined."""
    table = np.full([len(orbit) + 1 for orbit in orbits], -1, dtype=int)
    for E in range(256):
        index = tuple(sum(E >> label & 1 for label in orbit) for orbit in orbits)
        assert table[index] in (-1, profile[E]), "the profile is not a function of the orbit counts"
        table[index] = profile[E]
    assert (table > 0).all()
    return table


def set_label(orbit) -> str:
    return r"$|E\cap\{" + ",".join(map(str, orbit)) + r"\}|$"


def draw_table(fig, left, bottom, table, xlabel, ylabel, title=None):
    """``table[row, column]``; row 0 at the bottom."""
    rows, columns = table.shape
    fw, fh = fig.get_size_inches()
    ax = fig.add_axes((left / fw, bottom / fh, columns * CELL / fw, rows * CELL / fh))
    ax.imshow(table, origin="lower", cmap=ListedColormap(MU_COLOURS), vmin=0.5, vmax=5.5, aspect="auto")
    for (i, j), value in np.ndenumerate(table):
        ax.text(j, i - 0.03, str(int(value)), ha="center", va="center", fontsize=ps.FS_SMALL,
                color="white" if value <= 2 else ps.BLACK)
    for k in range(columns + 1):
        ax.plot([k - 0.5, k - 0.5], [-0.5, rows - 0.5], color="#606060", lw=0.3)
    for k in range(rows + 1):
        ax.plot([-0.5, columns - 0.5], [k - 0.5, k - 0.5], color="#606060", lw=0.3)
    ax.set_xticks(range(columns))
    ax.set_yticks(range(rows))
    ax.tick_params(length=0, pad=2, labelsize=ps.FS_SMALL)
    if xlabel:
        ax.set_xlabel(xlabel, labelpad=1.5, fontsize=ps.FS_SMALL)
    if ylabel:
        ax.set_ylabel(ylabel, labelpad=2, fontsize=ps.FS_SMALL)
    else:
        ax.tick_params(labelleft=False)
    if title:
        ax.set_title(title, fontsize=ps.FS_SMALL, pad=2.5)
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(0.5)
    return ax


def draw_icon(ax, cx, cy, radius, orbits, fills) -> None:
    """An octagon with the local labels; the nodes of orbit k are filled with ``fills[k]``."""
    position = {i: (cx + radius * math.cos(math.radians(a)), cy + radius * math.sin(math.radians(a)))
                for i, a in lattice.LABEL_ANGLE.items()}
    order = sorted(position, key=lambda i: lattice.LABEL_ANGLE[i])
    ax.add_patch(Polygon([position[i] for i in order], closed=True, fc="white", ec=ps.BLACK, lw=0.8,
                         joinstyle="round", zorder=1))
    for k, orbit in enumerate(orbits):
        for i in orbit:
            x, y = position[i]
            ax.add_patch(Circle((x, y), 4.6, fc=fills[k][0], ec=ps.BLACK, lw=0.5, zorder=3))
            ax.text(x, y - 0.2, str(i), ha="center", va="center_baseline", fontsize=ps.FS_TINY, color=fills[k][1],
                    zorder=4)


def draw_small_patch(ax, p: lattice.Patch, ox, oy, types: dict[int, structure.BlockType]) -> None:
    def at(q):
        return (p.xy[q][0] + ox, p.xy[q][1] + oy)

    for check, cycle in enumerate(p.cycles):
        ax.add_patch(Polygon([at(q) for q in cycle], closed=True, fc="white", ec="#808080", lw=0.4,
                             joinstyle="round", zorder=1))
    for block, row in enumerate(p.code.weight8):
        info = types[block]
        style = TYPE_STYLE[info.type]
        ax.add_patch(Polygon([at(q) for q in p.cycles[row]], closed=True, fc=style["fc"], ec=style["hc"], lw=0.0,
                             hatch=style["hatch"], zorder=2))
        ax.add_patch(Polygon([at(q) for q in p.cycles[row]], closed=True, fc="none", ec=ps.BLACK, lw=0.8,
                             joinstyle="round", zorder=3))
        cx, cy = p.centres[row]
        relabelled = tuple(info.sigma) != tuple(range(8))
        label = rf"${block}^{{\rho}}$" if relabelled else rf"${block}$"
        ax.text(cx + ox, cy + oy, label, ha="center", va="center", fontsize=ps.FS, zorder=4,
                bbox={"boxstyle": "circle,pad=0.12", "fc": "white", "ec": "none"})


def main() -> dict:
    ps.apply()
    lattice.verify()
    summary = json.loads((ps.ROOT / "figures" / "analysis_summary.json").read_text())["structure"]
    profiles = structure.type_profiles()
    block_types = structure.block_types((5, 7, 9))
    by_distance: dict[int, dict[int, structure.BlockType]] = {}
    for info in block_types:
        by_distance.setdefault(info.d, {})[info.block] = info
    # the type profiles against the summary file: histograms of m_d^b shifted by d - 5
    for info in block_types:
        recorded = {int(m) - (info.d - 5): n for m, n in summary["danger_histograms"][str(info.d)][info.block].items()}
        assert recorded == dict(Counter(int(v) for v in profiles[info.type])), "profile histogram differs"
    orbits = {"boundary": [tuple(o) for o in summary["aut_boundary"]["label_orbits"]],
              "interior": [tuple(o) for o in summary["aut_interior"]["label_orbits"]]}
    # axes: boundary rows = smaller orbit; interior rows = {3,5}, columns = {0,1,2,4}, panels = {6,7}
    boundary_rows, boundary_columns = sorted(orbits["boundary"], key=len)
    interior_columns, interior_rows, interior_panels = orbits["interior"]
    assert (len(interior_columns), len(interior_rows), len(interior_panels)) == (4, 2, 2)
    boundary_table = orbit_table(profiles["boundary"], [boundary_rows, boundary_columns])
    interior_table = orbit_table(profiles["interior"], [interior_rows, interior_columns, interior_panels])

    fig = plt.figure(figsize=(ps.DBL, HEIGHT))
    fw, fh = fig.get_size_inches()
    # ---------------------------------------------------------------- (a) which octagon is of which type
    unit = 0.335
    patches = [lattice.patch(d) for d in (5, 7, 9)]
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_xlim(0, fw / unit)
    ax.set_ylim(0, fh / unit)
    ax.set_aspect("equal")
    ax.axis("off")
    top = (fh - 0.44) / unit
    x_left = 0.12 / unit
    ax.text(0.03 / unit, (fh - 0.02) / unit, "(a)", ha="left", va="top", fontsize=ps.FS_PANEL)
    for p in patches:
        xs = [x for x, _ in p.xy]
        ys = [y for _, y in p.xy]
        draw_small_patch(ax, p, x_left - min(xs), top - max(ys), by_distance[p.d])
        ax.text(x_left + 0.02, top + 0.22, rf"$d={p.d}$", ha="left", va="bottom", fontsize=ps.FS)
        x_left += max(xs) - min(xs) + 0.5
    # legend of the two types, in the free corner below the d = 5 patch
    for k, name in enumerate(("interior", "boundary")):
        y = top - 3.25 - 0.55 * k
        ax.add_patch(Rectangle((0.2 / unit, y - 0.17), 0.5, 0.34, fc=TYPE_STYLE[name]["fc"], lw=0.0,
                               ec=TYPE_STYLE[name]["hc"], hatch=TYPE_STYLE[name]["hatch"]))
        ax.add_patch(Rectangle((0.2 / unit, y - 0.17), 0.5, 0.34, fc="none", ec=ps.BLACK, lw=0.6))
        ax.text(0.2 / unit + 0.68, y, name, ha="left", va="center", fontsize=ps.FS)
    # ---------------------------------------------------------------- (b) boundary profile
    pt = fig.add_axes((0, 0, 1, 1))
    pt.set_xlim(0, fw * 72)
    pt.set_ylim(0, fh * 72)
    pt.axis("off")
    fills3 = [("#303030", "white"), ("white", ps.BLACK), ("#B8B8B8", ps.BLACK)]
    x_b = 4.42
    pt.text(x_b * 72, (fh - 0.02) * 72, r"(b)\; boundary octagon, $\mu_{\mathrm{bd}}(E)$", ha="left", va="top",
            fontsize=ps.FS_PANEL)
    draw_icon(pt, (x_b + 0.42) * 72, (fh - 0.92) * 72, 21.0, [boundary_rows, boundary_columns], fills3)
    draw_table(fig, x_b + 1.32, fh - 1.33, boundary_table, set_label(boundary_columns), set_label(boundary_rows))
    # ---------------------------------------------------------------- (c) interior profile
    y_c = 1.52
    pt.text(0.03 * 72, y_c * 72, r"(c)\; interior octagon, $\mu_{\mathrm{in}}(E)$", ha="left", va="top",
            fontsize=ps.FS_PANEL)
    draw_icon(pt, 0.5 * 72, (y_c - 0.82) * 72, 21.0, [interior_columns, interior_rows, interior_panels],
              [fills3[1], fills3[0], fills3[2]])
    for count in range(len(interior_panels) + 1):
        draw_table(fig, 1.42 + count * 1.12, y_c - 1.1, interior_table[:, :, count],
                   set_label(interior_columns), set_label(interior_rows) if count == 0 else None,
                   title=set_label(interior_panels)[:-1] + f"={count}$")
    # ---------------------------------------------------------------- (d) histogram of the two profiles
    hx = fig.add_axes((5.42 / fw, 0.42 / fh, 1.52 / fw, 0.92 / fh))
    values = [1, 2, 3, 4, 5]
    histograms = {name: Counter(int(v) for v in profile) for name, profile in profiles.items()}
    for k, name in enumerate(("interior", "boundary")):
        heights = [histograms[name].get(v, 0) for v in values]
        offsets = [v + (k - 0.5) * 0.38 for v in values]
        hx.bar(offsets, heights, width=0.36, color=TYPE_STYLE[name]["fc"], edgecolor=TYPE_STYLE[name]["hc"],
               linewidth=0.0, hatch=TYPE_STYLE[name]["hatch"])
        hx.bar(offsets, heights, width=0.36, color="none", edgecolor=ps.BLACK, linewidth=0.5)
        for x, h in zip(offsets, heights):
            hx.text(x + (k - 0.5) * 0.1, h + 3, str(h), ha="center", va="bottom", fontsize=ps.FS_TINY)
    hx.set_xticks(values)
    hx.set_ylim(0, 145)
    hx.set_yticks([0, 50, 100])
    hx.set_xlabel(r"$\mu(E)$", labelpad=1.5)
    hx.set_ylabel("patterns $E$", labelpad=2)
    hx.tick_params(axis="x", length=0)
    pt.text(4.9 * 72, y_c * 72, "(d)", ha="left", va="top", fontsize=ps.FS_PANEL)
    ps.save(fig, NAME)
    numbers = {
        "figure": NAME,
        "block_types": [{"d": t.d, "block": t.block, "row": t.row, "type": t.type, "rho": list(t.sigma)}
                        for t in block_types],
        "label_orbits": {k: [list(o) for o in v] for k, v in orbits.items()},
        "boundary_table_rows_columns": [list(boundary_rows), list(boundary_columns)],
        "boundary_table": boundary_table.tolist(),
        "interior_table_axes_rows_columns_panels": [list(interior_rows), list(interior_columns), list(interior_panels)],
        "interior_table": interior_table.tolist(),
        "histograms": {name: {str(v): histograms[name].get(v, 0) for v in values} for name in histograms},
        "sources": ["twoflag/analysis/structure.py", "twoflag/analysis/common.py", "twoflag/codes.py",
                    "figures/analysis_summary.json"],
    }
    ps.write_numbers(NAME, numbers)
    return numbers


if __name__ == "__main__":
    main()
