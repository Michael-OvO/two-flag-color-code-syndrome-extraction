"""Common style of the paper figures (Physical Review A, REVTeX 4.2).

Every figure script imports this module.  It fixes

  * the two figure widths of the journal: one column (3.375 in) and two
    columns (7.0 in);
  * the fonts: Computer Modern through LaTeX (``text.usetex``), which is what
    REVTeX sets the manuscript in; 8 pt for labels, never below 6 pt;
  * a colour-blind-safe palette (Okabe and Ito) whose members used together
    also differ in lightness, so that the figures survive greyscale printing;
  * vector output: every figure is written as a PDF with embedded fonts.

Set the environment variable ``PAPERFIG_NO_TEX=1`` to draw the text with
matplotlib's own Computer Modern (mathtext) when no LaTeX is installed; the
committed figures were made with LaTeX.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

SRC = Path(__file__).resolve().parent
FIGDIR = SRC.parent
ROOT = FIGDIR.parents[1]
DATADIR = FIGDIR / "data"
if str(ROOT) not in sys.path:  # the scripts import the repository's own packages
    sys.path.insert(0, str(ROOT))

#: Figure widths in inches (REVTeX 4.2, aps, reprint: \columnwidth and \textwidth).
COL = 3.375
DBL = 7.0

#: Font sizes in points.
FS = 8.0  # axis labels, tick labels, legends
FS_SMALL = 7.0  # annotations
FS_TINY = 6.0  # the smallest size used anywhere
FS_PANEL = 9.0  # panel labels (a), (b), ...

# Okabe-Ito palette.  Approximate CIE lightness L* in brackets.
BLACK = "#000000"
BLUE = "#0072B2"  # [45]
SKY = "#56B4E9"  # [70]
GREEN = "#009E73"  # [58]
ORANGE = "#E69F00"  # [72]
VERMILLION = "#D55E00"  # [53]
PURPLE = "#CC79A7"  # [62]
YELLOW = "#F0E442"  # [89]
GREY = "#7F7F7F"
LIGHTGREY = "#D9D9D9"
PALEGREY = "#F0F0F0"

#: Face tints of the three colours of the 4.8.8 lattice.  The names follow the
#: usual red / green / blue of colour codes; the tints are chosen so that the
#: two octagon colours differ strongly in lightness (L* about 95 and 73) and
#: the squares (which also differ from the octagons by shape) lie in between (about 85).
FACE_TINT = {"r": "#F6C9B4", "g": "#E4F5EC", "b": "#8FBAE1"}
FACE_EDGE = {"r": VERMILLION, "g": GREEN, "b": BLUE}
FACE_NAME = {"r": "red", "g": "green", "b": "blue"}

#: The two flag qubits.
FLAG_COLORS = (VERMILLION, BLUE)
FLAG_TINTS = ("#F6D3C1", "#C5DDF0")

USE_TEX = os.environ.get("PAPERFIG_NO_TEX", "") == ""


def apply() -> None:
    """Set the matplotlib defaults of the paper."""
    rc = {
        "figure.dpi": 150,
        "savefig.dpi": 600,
        "pdf.fonttype": 42,
        "font.size": FS,
        "axes.labelsize": FS,
        "axes.titlesize": FS,
        "xtick.labelsize": FS,
        "ytick.labelsize": FS,
        "legend.fontsize": FS_SMALL,
        "axes.linewidth": 0.5,
        "lines.linewidth": 1.0,
        "lines.markersize": 3.5,
        "patch.linewidth": 0.5,
        "hatch.linewidth": 0.4,
        "xtick.major.width": 0.5,
        "ytick.major.width": 0.5,
        "xtick.minor.width": 0.4,
        "ytick.minor.width": 0.4,
        "xtick.major.size": 2.5,
        "ytick.major.size": 2.5,
        "xtick.minor.size": 1.5,
        "ytick.minor.size": 1.5,
        "xtick.direction": "in",
        "ytick.direction": "in",
        "legend.frameon": False,
        "legend.handlelength": 1.4,
        "legend.borderaxespad": 0.3,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.facecolor": "white",
        "savefig.pad_inches": 0.01,
    }
    if USE_TEX:
        rc.update({
            "text.usetex": True,
            "font.family": "serif",
            "font.serif": ["Computer Modern Roman"],
            "text.latex.preamble": r"\usepackage{amsmath}\usepackage{amssymb}",
        })
    else:
        rc.update({
            "text.usetex": False,
            "font.family": "serif",
            "font.serif": ["cmr10", "DejaVu Serif"],
            "mathtext.fontset": "cm",
            "axes.formatter.use_mathtext": True,
            "axes.unicode_minus": False,
        })
    plt.rcParams.update(rc)


def tt(text: str) -> str:
    """Typewriter text (placement words, file names)."""
    if USE_TEX:
        return r"\texttt{" + text.replace("_", r"\_") + "}"
    return r"$\mathtt{" + text.replace("_", r"\_") + "}$"


def num(value: int) -> str:
    """An integer with thin-space thousands separators, as in the text of the paper."""
    return f"{value:,}".replace(",", r"{,}") if USE_TEX else f"{value:,}"


def mathnum(value: int) -> str:
    return "$" + f"{value:,}".replace(",", r"{,}") + "$"


def panel_label(ax, label: str, x: float = 0.0, y: float = 1.0, dx: float = 0.0, dy: float = 0.0, **kwargs):
    """Put a panel label such as ``(a)`` at axes-fraction ``(x, y)`` shifted by ``(dx, dy)`` points."""
    from matplotlib.transforms import ScaledTranslation

    transform = ax.transAxes + ScaledTranslation(dx / 72, dy / 72, ax.figure.dpi_scale_trans)
    options = {"fontsize": FS_PANEL, "ha": "left", "va": "bottom"}
    options.update(kwargs)
    return ax.text(x, y, label, transform=transform, **options)


def save(fig, name: str, tight: bool = False) -> Path:
    """Write ``paper/figures/<name>.pdf`` at the figure's own size and close the figure.

    The size of the figure is the size on the page; ``tight`` is off by
    default so that the width stays exactly one or two columns.
    """
    path = FIGDIR / f"{name}.pdf"
    metadata = {"Creator": "paper/figures/src", "Producer": None, "CreationDate": None}  # reproducible bytes
    fig.savefig(path, bbox_inches="tight" if tight else None, metadata=metadata)
    plt.close(fig)
    return path


def write_numbers(name: str, numbers: dict) -> Path:
    """Record every number a figure shows in ``paper/figures/data/<name>.numbers.json``."""
    DATADIR.mkdir(parents=True, exist_ok=True)
    path = DATADIR / f"{name}.numbers.json"
    path.write_text(json.dumps(numbers, indent=1, sort_keys=True) + "\n")
    return path


def repo_path(path: Path) -> str:
    """Path relative to the repository root, for provenance records."""
    return str(Path(path).resolve().relative_to(ROOT))
