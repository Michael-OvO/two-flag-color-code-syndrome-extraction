"""Matplotlib figures for the two-flag analysis.

Every function draws into a given ``Axes`` (or creates a figure) and returns
the figure; :func:`save` writes it.  :mod:`twoflag.analysis.make_figures`
supplies the data.

  * :func:`plot_gadget_timeline`       event timeline of one weight-8 gadget
  * :func:`plot_patch`                 a 4.8.8 patch with checks, qubits and a witness
  * :func:`plot_patches_with_witness`  several patches side by side, the last with a witness
  * :func:`plot_toll_vs_danger`        heatmap of patterns by (type profile mu, toll kappa)
  * :func:`plot_toll_vs_danger_grid`   a grid of such heatmaps
  * :func:`plot_danger_profiles`       the two type profiles as count tables
  * :func:`plot_toll_table`            a 16 x 16 heatmap of a schedule's toll table
  * :func:`plot_min_weight_histograms` minimum bad-set weight across the space
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402
from matplotlib.patches import Polygon, Rectangle  # noqa: E402

from ..schedule import Schedule  # noqa: E402
from .common import ALL_ONES, N_PATTERNS, OCTAGON_CYCLE, PATTERNS  # noqa: E402
from .geometry import patch_layout  # noqa: E402
from .structure import REFERENCE_DISTANCE, type_profiles  # noqa: E402

# Colour palette for a light background.
BLUE, ORANGE, GREEN, VIOLET, RED = "#2a78d6", "#eb6834", "#008300", "#6250d6", "#e34948"
INK, INK2, MUTED, GRID, SURFACE = "#0b0b0b", "#52514e", "#8a8984", "#e4e3df", "#fcfcfb"
OCTAGON_FILL, SQUARE_FILL = "#cde2fb", "#eeede9"
SEQ_BLUE = ["#fcfcfb", "#cde2fb", "#b7d3f6", "#9ec5f4", "#86b6ef", "#6da7ec", "#5598e7", "#3987e5",
            "#2a78d6", "#256abf", "#1c5cab", "#184f95", "#104281", "#0d366b"]
PROFILE_BLUES = ["#104281", "#2a78d6", "#6da7ec", "#b7d3f6", "#fcfcfb"]  # mu = 1 (dark) .. 5 (light)
FLAG_COLORS = (ORANGE, VIOLET)

#: Label orbits of the automorphism groups of the two type profiles.  Each profile depends on a
#: pattern only through its number of qubits in every orbit (tests/analysis/test_structure.py).
BOUNDARY_LABEL_ORBITS = ((3, 5, 7), (0, 1, 2, 4, 6))
INTERIOR_LABEL_ORBITS = ((0, 1, 2, 4), (3, 5), (6, 7))

#: Tolls of this size or more share the top row of the toll-vs-danger heatmap.
TOLL_AXIS_MAX = 6


def _style(ax):
    ax.set_facecolor(SURFACE)
    for spine in ax.spines.values():
        spine.set_color(GRID)
    ax.tick_params(colors=INK2, labelsize=8)


def _new(figsize):
    fig, ax = plt.subplots(figsize=figsize, facecolor=SURFACE)
    _style(ax)
    return fig, ax


# ===================================================================== gadget timeline
def plot_gadget_timeline(schedule: Schedule, support=None, ax=None, fault_at: int | None = None,
                         title: str | None = None):
    """Circuit timeline of an X-type weight-8 gadget: ancilla row, two flag rows, eight data rows.

    Data rows are ordered around the octagon.  Each event is a CNOT from the
    ancilla (control dot) to its target.  Flag windows are shaded.  With
    ``fault_at = k`` an X fault on the ancilla before event k is drawn together
    with the data errors and flag flips it propagates to (the suffix column).
    """
    fig, ax = (ax.figure, ax) if ax is not None else _new((9, 4.2))
    events = schedule.events()
    n = len(events)
    first_data_row = 3.6
    row_of = {"anc": 0, ("f", 0): 1, ("f", 1): 2}
    row_name = {"anc": "ancilla", ("f", 0): "flag 1", ("f", 1): "flag 2"}
    for k, label in enumerate(OCTAGON_CYCLE):
        row_of[("d", label)] = first_data_row + k
        qubit = f" (q{support[label]})" if support is not None else ""
        row_name[("d", label)] = f"local {label}{qubit}"
    for y in row_of.values():
        ax.hlines(y, -0.6, n - 0.4, color=MUTED, lw=0.8, zorder=1)
    ax.set_yticks(list(row_of.values()), [row_name[key] for key in row_of])
    for flag in (0, 1):
        start, end = [t for t, event in enumerate(events) if event == ("f", flag)]
        ax.add_patch(Rectangle((start, row_of[("f", flag)] - 0.32), end - start, 0.64,
                               color=FLAG_COLORS[flag], alpha=0.16, lw=0, zorder=0))
    for t, (kind, target) in enumerate(events):
        y = row_of[(kind, target)]
        color = INK if kind == "d" else FLAG_COLORS[target]
        ax.vlines(t, 0, y, color=color, lw=1.4, zorder=2)
        ax.plot(t, 0, "o", color=color, ms=5, zorder=3)
        ax.plot(t, y, "o", mfc=SURFACE, mec=color, ms=10, mew=1.4, zorder=3)
        ax.plot([t - 0.13, t + 0.13], [y, y], color=color, lw=1.2, zorder=4)
        ax.plot([t, t], [y - 0.22, y + 0.22], color=color, lw=1.2, zorder=4)
    if fault_at is not None:
        ax.plot(fault_at - 0.5, 0, "X", color=RED, ms=11, zorder=5)
        hit_data = [target for kind, target in events[fault_at:] if kind == "d"]
        hit_flags = [target for kind, target in events[fault_at:] if kind == "f"]
        for label in hit_data:
            ax.plot(n - 0.1, row_of[("d", label)], "s", color=RED, ms=7, zorder=5)
        for flag in set(hit_flags):
            if hit_flags.count(flag) % 2:
                ax.plot(n - 0.1, row_of[("f", flag)], "s", color=FLAG_COLORS[flag], ms=7, zorder=5)
    ax.set_xticks(range(n), [("D" if kind == "d" else f"F{target + 1}") for kind, target in events])
    ax.set_xlim(-0.8, n + 0.3)
    last_data_row = first_data_row + (len(OCTAGON_CYCLE) - 1)
    ax.set_ylim(last_data_row + 0.6, -0.6)
    ax.set_xlabel("time step (event)", color=INK2, fontsize=9)
    ax.set_title(title or f"pi = {''.join(map(str, schedule.pi))}, placement {schedule.placement}",
                 color=INK, fontsize=10, loc="left")
    return fig


# ===================================================================== patches
def plot_patch(d: int, ax=None, data_errors=(), hook_qubits=(), block_labels: bool = True,
               title: str | None = None, qubit_labels: bool = True):
    """The distance-d 4.8.8 patch: octagons (weight-8 checks) and weight-4 checks.

    ``hook_qubits`` (orange) and ``data_errors`` (red) mark a witness: the data
    error left by gadget faults on a block and the extra data faults that turn
    it into an undetectable logical.
    """
    layout = patch_layout(d)
    code = layout.code
    fig, ax = (ax.figure, ax) if ax is not None else _new((6, 6))
    for check, cycle in enumerate(layout.face_cycles):
        corners = [layout.xy[q] for q in cycle]
        is_octagon = len(cycle) == 8
        ax.add_patch(Polygon(corners, closed=True, fc=OCTAGON_FILL if is_octagon else SQUARE_FILL, ec=MUTED, lw=0.8,
                             zorder=1))
        if is_octagon and block_labels:
            cx, cy = np.mean(corners, axis=0)
            ax.text(cx, cy, f"block {code.weight8.index(check)}\n(row {check})", ha="center", va="center",
                    fontsize=7, color=INK2, zorder=2)
    hook, errors = set(hook_qubits), set(data_errors)
    for q, (x, y) in enumerate(layout.xy):
        color = ORANGE if q in hook else RED if q in errors else INK
        size = 70 if (q in hook or q in errors) else 22
        ax.scatter([x], [y], s=size, color=color, zorder=3, edgecolors=SURFACE, linewidths=1.0)
        if qubit_labels:
            ax.text(x, y + 0.07, str(q), fontsize=6, color=INK2, ha="center", va="bottom", zorder=4)
    ax.set_aspect("equal")
    ax.axis("off")
    default_title = f"d = {d} patch: n = {code.n}, {len(code.weight8)} octagon(s), {len(code.weight4)} weight-4 checks"
    ax.set_title(title or default_title, color=INK, fontsize=10, loc="left")
    return fig


def plot_patches_with_witness(distances, hook_qubits, data_errors, witness_title: str):
    """The patches of ``distances`` side by side; the last one shows a witness (sized for three patches)."""
    fig, axs = plt.subplots(1, len(distances), figsize=(17, 6.2), facecolor=SURFACE,
                            gridspec_kw={"width_ratios": [1, 1.5, 2]})
    for d, ax in zip(distances[:-1], axs):
        plot_patch(d, ax)
    plot_patch(distances[-1], axs[-1], hook_qubits=hook_qubits, data_errors=data_errors, title=witness_title)
    fig.tight_layout()
    return fig


# ===================================================================== toll against danger
def plot_toll_vs_danger(toll: np.ndarray, type_profile: np.ndarray, ax=None, title: str = ""):
    """Heatmap of the 127 nonzero patterns (mod complement) by type profile mu(E) and toll kappa(E).

    The staircase marks the requirement ``kappa(E) >= 5 - mu(E)``; cells below
    it are violations.
    """
    fig, ax = (ax.figure, ax) if ax is not None else _new((4.2, 3.6))
    toll = np.minimum(toll, toll[ALL_ONES - PATTERNS])
    mu_values = range(1, REFERENCE_DISTANCE + 1)
    counts = np.zeros((TOLL_AXIS_MAX + 1, len(mu_values)), dtype=int)  # [toll, mu - 1]
    for E in range(1, N_PATTERNS // 2):  # one pattern of each complementary pair
        counts[min(int(toll[E]), TOLL_AXIS_MAX), int(type_profile[E]) - 1] += 1
    ax.imshow(counts, origin="lower", cmap=ListedColormap(SEQ_BLUE), aspect="auto", vmin=0, vmax=max(1, counts.max()))
    for row in range(counts.shape[0]):
        for column in range(counts.shape[1]):
            if counts[row, column]:
                ax.text(column, row, str(counts[row, column]), ha="center", va="center", fontsize=8,
                        color=SURFACE if counts[row, column] > 0.55 * counts.max() else INK)
    stair_x, stair_y = [], []
    for mu in mu_values:
        required = REFERENCE_DISTANCE - mu
        stair_x += [mu - 1.5, mu - 0.5]
        stair_y += [required - 0.5, required - 0.5]
    ax.plot(stair_x, stair_y, color=RED, lw=1.6)
    ax.set_xticks(range(len(mu_values)), [str(mu) for mu in mu_values])
    ax.set_yticks(range(TOLL_AXIS_MAX + 1),
                  [str(k) if k < TOLL_AXIS_MAX else f"{TOLL_AXIS_MAX}+" for k in range(TOLL_AXIS_MAX + 1)])
    ax.set_xlabel("danger mu(E) = extra data faults to a logical", color=INK2, fontsize=8)
    ax.set_ylabel("toll kappa(E)", color=INK2, fontsize=8)
    ax.set_title(title, color=INK, fontsize=9, loc="left")
    return fig


def plot_toll_vs_danger_grid(panels):
    """A grid of :func:`plot_toll_vs_danger` panels (sized for 2 rows of 3).

    ``panels[row][column]`` is ``(toll table, type profile, title)``.
    """
    fig, axs = plt.subplots(len(panels), len(panels[0]), figsize=(13, 7.4), facecolor=SURFACE)
    for row, row_panels in enumerate(panels):
        for column, (toll, type_profile, title) in enumerate(row_panels):
            _style(axs[row, column])
            plot_toll_vs_danger(toll, type_profile, ax=axs[row, column], title=title)
    fig.tight_layout()
    return fig


# ===================================================================== type profiles
def _profile_by_orbit_counts(profile: np.ndarray, orbits) -> np.ndarray:
    """The profile as an array indexed by the number of qubits of E in each label orbit."""
    table = np.full([len(orbit) + 1 for orbit in orbits], np.nan)
    for E in range(N_PATTERNS):
        table[tuple(sum(E >> label & 1 for label in orbit) for orbit in orbits)] = profile[E]
    return table


def _orbit_axis_label(orbit) -> str:
    return "# in {" + ",".join(map(str, orbit)) + "}"


def _draw_profile_table(ax, table, title, xlabel, ylabel):
    """A count table of profile values, one coloured cell per entry (NaN cells stay empty)."""
    _style(ax)
    ax.imshow(table, origin="lower", cmap=ListedColormap(PROFILE_BLUES), vmin=0.5, vmax=5.5, aspect="equal")
    for (i, j), value in np.ndenumerate(table):
        if not np.isnan(value):
            ax.text(j, i, int(value), ha="center", va="center", fontsize=9, color=SURFACE if value <= 2 else INK)
    ax.set_xticks(range(table.shape[1]))
    ax.set_yticks(range(table.shape[0]))
    ax.set_xlabel(xlabel, color=INK2, fontsize=8)
    ax.set_ylabel(ylabel, color=INK2, fontsize=8)
    ax.set_title(title, color=INK, fontsize=9, loc="left")


def plot_danger_profiles(axs=None):
    """The two type profiles, as functions of how many qubits E has in each label orbit.

    One panel for the boundary octagon (two orbits) and one panel per count in
    the last orbit for the interior octagon (three orbits).
    """
    profiles = type_profiles()
    if axs is None:
        _, axs = plt.subplots(1, 4, figsize=(12, 3.2), facecolor=SURFACE, gridspec_kw={"width_ratios": [6, 5, 5, 5]})
    fig = axs[0].figure
    rows, columns = BOUNDARY_LABEL_ORBITS
    _draw_profile_table(axs[0], _profile_by_orbit_counts(profiles["boundary"], BOUNDARY_LABEL_ORBITS),
                        "boundary octagon", _orbit_axis_label(columns), _orbit_axis_label(rows))
    columns, rows, panels = INTERIOR_LABEL_ORBITS
    interior = _profile_by_orbit_counts(profiles["interior"], INTERIOR_LABEL_ORBITS)
    for count in range(len(panels) + 1):
        _draw_profile_table(axs[count + 1], interior[:, :, count].T,
                            f"interior octagon, {_orbit_axis_label(panels)} = {count}",
                            _orbit_axis_label(columns), _orbit_axis_label(rows))
    fig.suptitle("danger mu(E): data faults needed to complete E to a logical (toll required = 5 - mu)",
                 color=INK, fontsize=10, x=0.01, ha="left")
    fig.tight_layout()
    return fig


# ===================================================================== toll table
def plot_toll_table(toll: np.ndarray, ax=None, title: str = ""):
    """16 x 16 heatmap of kappa(E): column = E restricted to locals 0-3, row = locals 4-7."""
    fig, ax = (ax.figure, ax) if ax is not None else _new((5, 4.4))
    grid = toll.reshape(16, 16)
    image = ax.imshow(grid, origin="lower", cmap=ListedColormap(SEQ_BLUE[::2]), vmin=0, vmax=max(6, int(grid.max())))
    ticks = range(0, 16, 3)
    bit_strings = [format(x, "04b")[::-1] for x in ticks]  # local 0 (or 4) first
    ax.set_xticks(ticks, bit_strings, fontsize=6)
    ax.set_yticks(ticks, bit_strings, fontsize=6)
    ax.set_xlabel("locals 0..3 in E", color=INK2, fontsize=8)
    ax.set_ylabel("locals 4..7 in E", color=INK2, fontsize=8)
    colorbar = fig.colorbar(image, ax=ax, shrink=0.8)
    colorbar.set_label("toll kappa(E)", color=INK2, fontsize=8)
    ax.set_title(title, color=INK, fontsize=9, loc="left")
    return fig


# ===================================================================== histograms
def plot_min_weight_histograms(hists: dict[int, dict[int, int]], notes: dict[int, str] | None = None):
    """One panel per distance: share of schedules by minimum bad-set weight (capped at d)."""
    distances = sorted(hists)
    fig, axs = plt.subplots(1, len(distances), figsize=(4 * len(distances), 3.2), facecolor=SURFACE)
    axs = np.atleast_1d(axs)
    for ax, d in zip(axs, distances):
        _style(ax)
        hist = hists[d]
        total = sum(hist.values())
        weights = list(range(2, d + 1))
        shares = [hist.get(w, 0) / total for w in weights]
        ax.bar(weights, shares, color=[BLUE if w < d else GREEN for w in weights], width=0.7, zorder=2)
        for w, share in zip(weights, shares):
            if share > 0:
                ax.text(w, share, f"{share:.2%}" if share >= 0.0001 else f"{hist.get(w, 0)}", ha="center",
                        va="bottom", fontsize=7, color=INK2)
        ax.set_yscale("log")
        ax.set_ylim(min(share for share in shares if share > 0) / 3, 3)
        ax.set_xticks(weights, [str(w) if w < d else f">={d}" for w in weights])
        ax.grid(axis="y", color=GRID, lw=0.6, zorder=0)
        ax.set_xlabel("minimum bad-set weight w*", color=INK2, fontsize=8)
        ax.set_title(f"d = {d}" + (f"  ({notes[d]})" if notes and d in notes else ""), color=INK,
                     fontsize=9, loc="left")
    axs[0].set_ylabel("share of schedules (log)", color=INK2, fontsize=8)
    fig.tight_layout()
    return fig


def save(fig, out_dir, name: str) -> list[str]:
    """Save ``fig`` as PNG (200 dpi) and PDF; return the paths."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for extension in ("png", "pdf"):
        path = out_dir / f"{name}.{extension}"
        fig.savefig(path, dpi=200, bbox_inches="tight", facecolor=fig.get_facecolor())
        paths.append(str(path))
    plt.close(fig)
    return paths
