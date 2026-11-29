"""Matplotlib figures for the two-flag analysis.

Every function draws into a given ``Axes`` (or creates a figure) and returns
the figure, so the figures can be composed or saved by
:mod:`twoflag.analysis.make_figures`.

  * :func:`plot_gadget_timeline`  event timeline of one weight-8 gadget
  * :func:`plot_patch`            a 4.8.8 patch with checks, qubits and a witness
  * :func:`plot_toll_vs_danger`   heatmap of patterns by (danger mu, toll kappa)
  * :func:`plot_danger_profiles`  the two universal danger profiles as count tables
  * :func:`plot_toll_table`       a 16 x 16 heatmap of a schedule's toll table
  * :func:`plot_min_weight_histograms` minimum bad-set weight across the space
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402
from matplotlib.patches import Polygon, Rectangle  # noqa: E402

from ..codes import get_code  # noqa: E402
from ..schedule import Schedule  # noqa: E402
from .common import PATTERNS  # noqa: E402
from .geometry import patch_layout  # noqa: E402

# Reference palette (dataviz skill, light mode).
BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN, VIOLET, RED = (
    "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948")
INK, INK2, MUTED, GRID, SURFACE = "#0b0b0b", "#52514e", "#8a8984", "#e4e3df", "#fcfcfb"
SEQ_BLUE = ["#fcfcfb", "#cde2fb", "#b7d3f6", "#9ec5f4", "#86b6ef", "#6da7ec", "#5598e7", "#3987e5",
            "#2a78d6", "#256abf", "#1c5cab", "#184f95", "#104281", "#0d366b"]
FLAG_COLORS = (ORANGE, VIOLET)


def _style(ax):
    ax.set_facecolor(SURFACE)
    for s in ax.spines.values():
        s.set_color(GRID)
    ax.tick_params(colors=INK2, labelsize=8)


def _new(figsize):
    fig, ax = plt.subplots(figsize=figsize, facecolor=SURFACE)
    _style(ax)
    return fig, ax


# ===================================================================== (i) gadget timeline
def plot_gadget_timeline(schedule: Schedule, support=None, ax=None, fault_at: int | None = None,
                         title: str | None = None):
    """Circuit timeline of an X-type weight-8 gadget: ancilla row, two flag rows, eight data rows.

    Data rows are ordered around the octagon.  Each event is a CNOT from the
    ancilla (control dot) to its target.  Flag windows are shaded.  With
    ``fault_at = k`` an X fault on the ancilla before event k is drawn together
    with the data errors and flag flips it propagates to (the suffix column).
    """
    from .common import OCTAGON_CYCLE

    fig, ax = (ax.figure, ax) if ax is not None else _new((9, 4.2))
    events = schedule.events()
    rows = {"anc": 0, ("f", 0): 1, ("f", 1): 2}
    for k, lab in enumerate(OCTAGON_CYCLE):
        rows[("d", lab)] = 3.6 + k
    n = len(events)
    ymax = 3.6 + 7
    for key, y in rows.items():
        ax.hlines(y, -0.6, n - 0.4, color=MUTED, lw=0.8, zorder=1)
    names = {"anc": "ancilla", ("f", 0): "flag 1", ("f", 1): "flag 2"}
    for k, lab in enumerate(OCTAGON_CYCLE):
        q = f" (q{support[lab]})" if support is not None else ""
        names[("d", lab)] = f"local {lab}{q}"
    ax.set_yticks(list(rows.values()), [names[k] for k in rows])
    for f in (0, 1):
        ts = [t for t, e in enumerate(events) if e == ("f", f)]
        ax.add_patch(Rectangle((ts[0], rows[("f", f)] - 0.32), ts[1] - ts[0], 0.64,
                               color=FLAG_COLORS[f], alpha=0.16, lw=0, zorder=0))
    for t, (kind, x) in enumerate(events):
        y = rows[(kind, x)]
        color = INK if kind == "d" else FLAG_COLORS[x]
        ax.vlines(t, 0, y, color=color, lw=1.4, zorder=2)
        ax.plot(t, 0, "o", color=color, ms=5, zorder=3)
        ax.plot(t, y, "o", mfc=SURFACE, mec=color, ms=10, mew=1.4, zorder=3)
        ax.plot([t - 0.13, t + 0.13], [y, y], color=color, lw=1.2, zorder=4)
        ax.plot([t, t], [y - 0.22, y + 0.22], color=color, lw=1.2, zorder=4)
    if fault_at is not None:
        ax.plot(fault_at - 0.5, 0, "X", color=RED, ms=11, zorder=5)
        hit_d = [x for kind, x in events[fault_at:] if kind == "d"]
        hit_f = [x for kind, x in events[fault_at:] if kind == "f"]
        for lab in hit_d:
            ax.plot(n - 0.1, rows[("d", lab)], "s", color=RED, ms=7, zorder=5)
        for f in set(hit_f):
            if hit_f.count(f) % 2:
                ax.plot(n - 0.1, rows[("f", f)], "s", color=FLAG_COLORS[f], ms=7, zorder=5)
    ax.set_xticks(range(n), [("D" if k == "d" else f"F{x + 1}") for k, x in events])
    ax.set_xlim(-0.8, n + 0.3)
    ax.set_ylim(ymax + 0.6, -0.6)
    ax.set_xlabel("time step (event)", color=INK2, fontsize=9)
    ax.set_title(title or f"pi = {''.join(map(str, schedule.pi))}, placement {schedule.placement}",
                 color=INK, fontsize=10, loc="left")
    return fig


# ===================================================================== (ii) patch
def plot_patch(d: int, ax=None, data_errors=(), hook_qubits=(), block_labels: bool = True,
               title: str | None = None, qubit_labels: bool = True):
    """The distance-d 4.8.8 patch: octagons (weight-8 checks) and weight-4 checks.

    ``hook_qubits`` (orange) and ``data_errors`` (red) mark a witness: the data
    error left by gadget faults on a block and the extra data faults that turn
    it into an undetectable logical.
    """
    lay = patch_layout(d)
    code = lay.code
    fig, ax = (ax.figure, ax) if ax is not None else _new((6, 6))
    for c, cyc in enumerate(lay.face_cycles):
        pts = [lay.xy[q] for q in cyc]
        is8 = len(cyc) == 8
        ax.add_patch(Polygon(pts, closed=True, fc="#cde2fb" if is8 else "#eeede9", ec=MUTED, lw=0.8, zorder=1))
        if is8 and block_labels:
            cx, cy = np.mean(pts, axis=0)
            b = code.weight8.index(c)
            ax.text(cx, cy, f"block {b}\n(row {c})", ha="center", va="center", fontsize=7, color=INK2, zorder=2)
    hook, err = set(hook_qubits), set(data_errors)
    for q, (x, y) in enumerate(lay.xy):
        color = ORANGE if q in hook else RED if q in err else INK
        size = 70 if (q in hook or q in err) else 22
        ax.scatter([x], [y], s=size, color=color, zorder=3, edgecolors=SURFACE, linewidths=1.0)
        if qubit_labels:
            ax.text(x, y + 0.07, str(q), fontsize=6, color=INK2, ha="center", va="bottom", zorder=4)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(title or f"d = {d} patch: n = {code.n}, {len(code.weight8)} octagon(s), {len(code.weight4)} weight-4 checks",
                 color=INK, fontsize=10, loc="left")
    return fig


def min_weight_data_error(d: int, syndrome: int, parity: int, max_weight: int) -> tuple[int, ...] | None:
    """A smallest set of data qubits with the given syndrome and parity (brute force up to ``max_weight``)."""
    import itertools

    code = get_code(d)
    syn = [code.syndrome(1 << q) for q in range(code.n)]
    for w in range(0, max_weight + 1):
        if w % 2 != parity:
            continue
        for qs in itertools.combinations(range(code.n), w):
            s = 0
            for q in qs:
                s ^= syn[q]
            if s == syndrome:
                return qs
    return None


# ===================================================================== (iii) tables
def plot_toll_vs_danger(kappa: np.ndarray, mu: np.ndarray, ax=None, title: str = ""):
    """Heatmap of the 127 nonzero patterns (mod complement) by danger mu(E) and toll kappa(E).

    The staircase marks the requirement ``kappa(E) >= 5 - mu(E)``; cells below
    it are violations.
    """
    fig, ax = (ax.figure, ax) if ax is not None else _new((4.2, 3.6))
    kap = np.minimum(kappa, kappa[255 - PATTERNS])
    sel = [E for E in range(1, 255) if E < 255 - E]
    grid = np.zeros((7, 5), dtype=int)  # kappa 0..6, mu 1..5
    for E in sel:
        grid[min(int(kap[E]), 6), int(mu[E]) - 1] += 1
    cmap = ListedColormap(SEQ_BLUE)
    ax.imshow(grid, origin="lower", cmap=cmap, aspect="auto", vmin=0, vmax=max(1, grid.max()))
    for k in range(7):
        for m in range(5):
            if grid[k, m]:
                ax.text(m, k, str(grid[k, m]), ha="center", va="center", fontsize=8,
                        color=SURFACE if grid[k, m] > 0.55 * grid.max() else INK)
    xs, ys = [], []
    for m in range(1, 6):
        req = 5 - m
        xs += [m - 1.5, m - 0.5]
        ys += [req - 0.5, req - 0.5]
    ax.plot(xs, ys, color=RED, lw=1.6)
    ax.set_xticks(range(5), [str(m) for m in range(1, 6)])
    ax.set_yticks(range(7), [str(k) if k < 6 else "6+" for k in range(7)])
    ax.set_xlabel("danger mu(E) = extra data faults to a logical", color=INK2, fontsize=8)
    ax.set_ylabel("toll kappa(E)", color=INK2, fontsize=8)
    ax.set_title(title, color=INK, fontsize=9, loc="left")
    return fig


def plot_danger_profiles(axs=None):
    """The universal danger profiles, as functions of how many qubits E has in each label orbit.

    Boundary octagon: mu depends on (|E n {3,5,7}|, |E n {0,1,2,4,6}|).
    Interior octagon: mu depends on (|E n {0,1,2,4}|, |E n {3,5}|, |E n {6,7}|).
    """
    from .structure import reference_profiles

    refs = reference_profiles()
    if axs is None:
        fig, axs = plt.subplots(1, 4, figsize=(12, 3.2), facecolor=SURFACE,
                                gridspec_kw={"width_ratios": [6, 5, 5, 5]})
    fig = axs[0].figure
    # boundary
    mB = refs["boundary"]
    tab = np.full((4, 6), np.nan)
    for E in range(256):
        a = sum(E >> i & 1 for i in (3, 5, 7))
        b = sum(E >> i & 1 for i in (0, 1, 2, 4, 6))
        tab[a, b] = mB[E]
    _heat(axs[0], tab, "boundary octagon", "# in {0,1,2,4,6}", "# in {3,5,7}")
    mI = refs["interior"]
    for c in range(3):
        tab = np.full((5, 3), np.nan)
        for E in range(256):
            a = sum(E >> i & 1 for i in (0, 1, 2, 4))
            b = sum(E >> i & 1 for i in (3, 5))
            cc = sum(E >> i & 1 for i in (6, 7))
            if cc == c:
                tab[a, b] = mI[E]
        _heat(axs[c + 1], tab.T, f"interior octagon, # in {{6,7}} = {c}", "# in {0,1,2,4}", "# in {3,5}")
    fig.suptitle("danger mu(E): data faults needed to complete E to a logical (toll required = 5 - mu)",
                 color=INK, fontsize=10, x=0.01, ha="left")
    fig.tight_layout()
    return fig


def _heat(ax, tab, title, xlabel, ylabel):
    _style(ax)
    cmap = ListedColormap(["#104281", "#2a78d6", "#6da7ec", "#b7d3f6", "#fcfcfb"])
    ax.imshow(tab, origin="lower", cmap=cmap, vmin=0.5, vmax=5.5, aspect="equal")
    for (i, j), v in np.ndenumerate(tab):
        if not np.isnan(v):
            ax.text(j, i, int(v), ha="center", va="center", fontsize=9, color=SURFACE if v <= 2 else INK)
    ax.set_xticks(range(tab.shape[1]))
    ax.set_yticks(range(tab.shape[0]))
    ax.set_xlabel(xlabel, color=INK2, fontsize=8)
    ax.set_ylabel(ylabel, color=INK2, fontsize=8)
    ax.set_title(title, color=INK, fontsize=9, loc="left")


def plot_toll_table(kappa: np.ndarray, ax=None, title: str = ""):
    """16 x 16 heatmap of kappa(E): column = E restricted to locals 0-3, row = locals 4-7."""
    fig, ax = (ax.figure, ax) if ax is not None else _new((5, 4.4))
    grid = kappa.reshape(16, 16)
    cmap = ListedColormap(SEQ_BLUE[::2])
    im = ax.imshow(grid, origin="lower", cmap=cmap, vmin=0, vmax=max(6, int(grid.max())))
    ax.set_xticks(range(0, 16, 3), [format(x, "04b")[::-1] for x in range(0, 16, 3)], fontsize=6)
    ax.set_yticks(range(0, 16, 3), [format(x, "04b")[::-1] for x in range(0, 16, 3)], fontsize=6)
    ax.set_xlabel("locals 0..3 in E", color=INK2, fontsize=8)
    ax.set_ylabel("locals 4..7 in E", color=INK2, fontsize=8)
    cb = fig.colorbar(im, ax=ax, shrink=0.8)
    cb.set_label("toll kappa(E)", color=INK2, fontsize=8)
    ax.set_title(title, color=INK, fontsize=9, loc="left")
    return fig


# ===================================================================== (iv) histograms
def plot_min_weight_histograms(hists: dict[int, dict[int, int]], notes: dict[int, str] | None = None):
    """One panel per distance: share of schedules by minimum bad-set weight (capped at d)."""
    ds = sorted(hists)
    fig, axs = plt.subplots(1, len(ds), figsize=(4 * len(ds), 3.2), facecolor=SURFACE)
    axs = np.atleast_1d(axs)
    for ax, d in zip(axs, ds):
        _style(ax)
        h = hists[d]
        total = sum(h.values())
        ws = list(range(2, d + 1))
        vals = [h.get(w, 0) / total for w in ws]
        colors = [BLUE if w < d else GREEN for w in ws]
        ax.bar(ws, vals, color=colors, width=0.7, zorder=2)
        for w, v in zip(ws, vals):
            if v > 0:
                ax.text(w, v, f"{v:.2%}" if v >= 0.0001 else f"{h.get(w, 0)}", ha="center", va="bottom",
                        fontsize=7, color=INK2)
        ax.set_yscale("log")
        ax.set_ylim(min(v for v in vals if v > 0) / 3, 3)
        ax.set_xticks(ws, [str(w) if w < d else f">={d}" for w in ws])
        ax.grid(axis="y", color=GRID, lw=0.6, zorder=0)
        ax.set_xlabel("minimum bad-set weight w*", color=INK2, fontsize=8)
        ax.set_title(f"d = {d}" + (f"  ({notes[d]})" if notes and d in notes else ""), color=INK,
                     fontsize=9, loc="left")
    axs[0].set_ylabel("share of schedules (log)", color=INK2, fontsize=8)
    fig.tight_layout()
    return fig


def save(fig, out_dir, name: str) -> list[str]:
    """Save ``fig`` as PNG (200 dpi) and PDF; return the paths."""
    from pathlib import Path

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for ext in ("png", "pdf"):
        p = out / f"{name}.{ext}"
        fig.savefig(p, dpi=200, bbox_inches="tight", facecolor=fig.get_facecolor())
        paths.append(str(p))
    plt.close(fig)
    return paths
