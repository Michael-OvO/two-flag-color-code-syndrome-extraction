"""Drawing of flagged syndrome-extraction gadgets as circuits (used by F2 and F3).

A gadget is given by its time-ordered events as in :mod:`twoflag.schedule`:
``('d', local index)`` for a CNOT from the syndrome ancilla to a data qubit and
``('f', flag index)`` for a CNOT from the syndrome ancilla to a flag qubit
(X-type check).  All lengths are in points: the axes made by :func:`pt_axes`
have one data unit per point, so glyphs keep their shape.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from matplotlib.patches import Circle, Rectangle

import pubstyle as ps

WIRE = "#505050"


def pt_axes(fig, left: float, bottom: float, width: float, height: float):
    """Axes at ``(left, bottom)`` of size ``width x height`` (inches) whose data unit is one point."""
    fw, fh = fig.get_size_inches()
    ax = fig.add_axes((left / fw, bottom / fh, width / fw, height / fh))
    ax.set_xlim(0, width * 72)
    ax.set_ylim(0, height * 72)
    ax.set_aspect("equal")
    ax.axis("off")
    return ax


@dataclass
class GadgetGeometry:
    """Where the wires and events of a drawn gadget are (points)."""

    x_event: list[float]
    y_anc: float
    y_flag: dict[int, float]
    y_data: dict[int, float]
    x_wire: tuple[float, float]
    x_meas: float
    dx: float
    dy: float
    extra: dict = field(default_factory=dict)

    def y_of(self, event) -> float:
        kind, index = event
        return self.y_data[index] if kind == "d" else self.y_flag[index]


def cnot(ax, x: float, y_control: float, y_target: float, colour: str = ps.BLACK, lw: float = 0.7,
         r_dot: float = 1.5, r_target: float = 3.2, zorder: int = 4) -> None:
    ax.plot([x, x], [y_control, y_target - r_target if y_target > y_control else y_target + r_target],
            color=colour, lw=lw, zorder=zorder, solid_capstyle="butt")
    ax.add_patch(Circle((x, y_control), r_dot, fc=colour, ec=colour, lw=0.3, zorder=zorder + 1))
    ax.add_patch(Circle((x, y_target), r_target, fc="white", ec=colour, lw=lw, zorder=zorder + 1))
    ax.plot([x - r_target, x + r_target], [y_target, y_target], color=colour, lw=lw, zorder=zorder + 2,
            solid_capstyle="butt")
    ax.plot([x, x], [y_target - r_target, y_target + r_target], color=colour, lw=lw, zorder=zorder + 2,
            solid_capstyle="butt")


def draw_gadget(ax, events, data_rows, *, x0: float, y_top: float, dx: float, dy: float,
                flag_colours=ps.FLAG_COLORS, flag_tints=ps.FLAG_TINTS, data_gap: float = 0.45,
                wire_labels: bool = True, data_label=lambda i: str(i), fontsize: float = ps.FS,
                prep_room: float = 1.1, meas_room: float = 1.25, highlight_from: int | None = None,
                highlight_colour: str = ps.ORANGE, flag_names=None, ancilla_name: str = "ancilla",
                meas_fontsize: float | None = None) -> GadgetGeometry:
    """Draw an X-type gadget.  ``data_rows`` lists the local indices from the top data wire down.

    ``x0`` is the x position of event 0 and ``y_top`` the y position of the
    ancilla wire.  With ``highlight_from = p`` the CNOTs of the events
    ``p, p + 1, ...`` are drawn thicker in ``highlight_colour`` (an X fault on
    the ancilla before event p propagates through exactly these).
    """
    n_flags = 1 + max((index for kind, index in events if kind == "f"), default=-1)
    flag_names = flag_names or ([r"flag"] if n_flags == 1 else [rf"flag {k + 1}" for k in range(n_flags)])
    y_anc = y_top
    y_flag = {k: y_top - (k + 1) * dy for k in range(n_flags)}
    y_first_data = y_top - (n_flags + 1 + data_gap) * dy
    y_data = {label: y_first_data - k * dy for k, label in enumerate(data_rows)}
    x_event = [x0 + t * dx for t in range(len(events))]
    x_left = x0 - prep_room * dx
    x_right = x_event[-1] + meas_room * dx
    geometry = GadgetGeometry(x_event, y_anc, y_flag, y_data, (x_left, x_right), x_right, dx, dy)
    # flag windows
    for k in range(n_flags):
        first, second = [t for t, event in enumerate(events) if event == ("f", k)]
        ax.add_patch(Rectangle((x_event[first], y_flag[k] - 0.36 * dy), x_event[second] - x_event[first], 0.72 * dy,
                               fc=flag_tints[k], ec="none", zorder=1))
    # wires, preparations, measurements
    rows = [(y_anc, ancilla_name, r"$|{+}\rangle$", "$M_X$", ps.BLACK)]
    rows += [(y_flag[k], flag_names[k], r"$|0\rangle$", "$M_Z$", flag_colours[k]) for k in range(n_flags)]
    for y, name, prep, meas, colour in rows:
        ax.plot([x_left, x_right], [y, y], color=WIRE, lw=0.5, zorder=2, solid_capstyle="butt")
        ax.text(x_left - 1.5, y, prep, ha="right", va="center", fontsize=fontsize, color=colour)
        ax.text(x_right + 0.5, y, meas, ha="left", va="center", fontsize=meas_fontsize or fontsize - 1, color=colour,
                bbox={"boxstyle": "square,pad=0.22", "fc": "white", "ec": colour, "lw": 0.5})
        if wire_labels:
            ax.text(x_left - 17.5, y, name, ha="right", va="center", fontsize=fontsize, color=colour)
    for label, y in y_data.items():
        ax.plot([x_left, x_right + 14.0], [y, y], color=WIRE, lw=0.5, zorder=2, solid_capstyle="butt")
        ax.text(x_left - 1.5, y, data_label(label), ha="right", va="center", fontsize=fontsize)
    # CNOTs
    for t, event in enumerate(events):
        kind, index = event
        colour = ps.BLACK if kind == "d" else flag_colours[index]
        if highlight_from is not None and t >= highlight_from:
            ax.plot([x_event[t], x_event[t]], [y_anc, geometry.y_of(event)], color=highlight_colour, lw=2.6,
                    alpha=0.55, zorder=3, solid_capstyle="round")
        cnot(ax, x_event[t], y_anc, geometry.y_of(event), colour=colour)
    return geometry


def fault_marker(ax, x: float, y: float, size: float = 3.0, colour: str = ps.VERMILLION, label: str | None = "$X$",
                 fontsize: float = ps.FS_SMALL) -> None:
    """A fault location: a small filled star-like cross with an optional Pauli label above it."""
    ax.plot([x - size, x + size], [y - size, y + size], color=colour, lw=1.6, zorder=8, solid_capstyle="round")
    ax.plot([x - size, x + size], [y + size, y - size], color=colour, lw=1.6, zorder=8, solid_capstyle="round")
    if label:
        ax.text(x, y + size + 1.5, label, ha="center", va="bottom", fontsize=fontsize, color=colour, zorder=8)
