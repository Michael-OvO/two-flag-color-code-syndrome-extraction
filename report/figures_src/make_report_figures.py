"""Figures for the research report (report/main.tex) that figures/ does not have.

    .venv/bin/python report/figures_src/make_report_figures.py [--out figures/report]

Reads the committed sweep results twoflag/results/d{5,7,9}_counts.csv and
twoflag/results/d{5,7,9}_valid.csv.gz and writes, into ``--out``,
    counts.pdf          valid-schedule counts (log scale)
    flag_windows.pdf    flag windows (gap pairs) of valid placements
    report_numbers.json every number shown in the two figures
The valid lists are identical to the certified lists (certify/, recorded as
matches_twoflag_results).  The script does not import the twoflag package: the
numbers come from the result files alone.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "twoflag" / "results"
DISTANCES = (5, 7, 9)
N_GAPS = 9  # gap g lies before the g-th data CNOT; gap 8 is after the last

#: Bars of the counts figure: (key in the numbers of one distance, legend label, colour).
COUNT_BARS = (
    ("valid", "valid schedules in $\\mathcal{S}$", "#1f4e79"),
    ("valid_legacy714", "of which in the legacy space", "#5b8fc9"),
    ("reversal_pairs", "reversal pairs", "#9dbbe0"),
    ("distinct_pi", "distinct data orders $\\pi$", "#c0504d"),
    ("valid_placements", "placements carrying a valid schedule", "#7f7f7f"),
)


def gap_pairs(placement: str) -> list[tuple[int, ...]]:
    """The (start gap, end gap) pair of flag '1' and of flag '2'."""
    gap = 0
    gaps: dict[str, list[int]] = {"1": [], "2": []}
    for event in placement:
        if event == "D":
            gap += 1
        else:
            gaps[event].append(gap)
    return [tuple(gaps["1"]), tuple(gaps["2"])]


def distance_numbers(d: int) -> dict:
    """Every number the figures show for distance d, from the two result files of that distance."""
    with open(RESULTS / f"d{d}_counts.csv") as fh:
        placements = list(csv.DictReader(fh))
    with gzip.open(RESULTS / f"d{d}_valid.csv.gz", "rt") as fh:
        schedules = list(csv.DictReader(fh))
    n_valid = sum(int(row["valid_count"]) for row in placements)
    n_valid_legacy714 = sum(int(row["valid_count"]) for row in placements if int(row["legacy_pair"]) >= 0)
    valid_placements = [row for row in placements if int(row["valid_count"]) > 0]
    assert len(schedules) == n_valid
    # Time reversal is a fixed-point-free involution on the valid set
    # (Theorem T3; claim C7), so the number of reversal pairs is n_valid / 2.
    assert n_valid % 2 == 0, "odd valid count: reversal pairing violated"
    window_matrix = np.zeros((N_GAPS, N_GAPS), dtype=int)  # [start gap, end gap] -> number of valid placements
    for row in valid_placements:
        for start, end in gap_pairs(row["placement"]):
            window_matrix[start, end] += 1
    return {
        "valid": n_valid, "valid_legacy714": n_valid_legacy714, "valid_extra240": n_valid - n_valid_legacy714,
        "reversal_pairs": n_valid // 2, "distinct_pi": len({row["pi"] for row in schedules}),
        "distinct_pi_legacy714": len({row["pi"] for row in schedules if row["legacy_config_index"] != ""}),
        "valid_placements": len(valid_placements),
        "valid_placements_legacy714": sum(int(row["legacy_pair"]) >= 0 for row in valid_placements),
        "window_matrix": window_matrix.tolist(),
    }


def plot_counts(numbers: dict[int, dict], path: Path) -> None:
    """Grouped bars, one group per distance, of the counts listed in COUNT_BARS."""
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    bar_width = 0.16
    group_centres = np.arange(len(DISTANCES))
    for i, (key, label, colour) in enumerate(COUNT_BARS):
        values = [numbers[d][key] for d in DISTANCES]
        offset = (i - len(COUNT_BARS) // 2) * bar_width
        bars = ax.bar(group_centres + offset, values, bar_width, label=label, color=colour)
        for bar, value in zip(bars, values):
            ax.text(bar.get_x() + bar.get_width() / 2, value * 1.15, f"{value:,}", ha="center",
                    va="bottom", fontsize=5.5, rotation=90)
    ax.set_yscale("log")
    ax.set_ylim(50, 2e7)
    ax.set_xticks(group_centres, [f"$d={d}$" for d in DISTANCES])
    ax.set_ylabel("number")
    ax.legend(fontsize=6.5, loc="upper right", frameon=False, ncol=1)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def plot_flag_windows(numbers: dict[int, dict], path: Path) -> None:
    """Per distance, the number of valid placements with a flag window from gap a to gap b."""
    fig, axs = plt.subplots(1, len(DISTANCES), figsize=(6.6, 2.4))
    for ax, d in zip(axs, DISTANCES):
        counts = np.array(numbers[d]["window_matrix"], dtype=float)
        shown = np.where(counts > 0, counts, np.nan)
        ax.imshow(shown, cmap="Blues", vmin=0, origin="upper")
        for start in range(N_GAPS):
            for end in range(N_GAPS):
                if counts[start, end] > 0:
                    ax.text(end, start, int(counts[start, end]), ha="center", va="center", fontsize=5,
                            color="white" if counts[start, end] > 0.6 * np.nanmax(shown) else "black")
        ax.set_xticks(range(N_GAPS))
        ax.set_yticks(range(N_GAPS))
        ax.tick_params(labelsize=6)
        ax.set_xlabel("end gap $b$", fontsize=7)
        if d == DISTANCES[0]:
            ax.set_ylabel("start gap $a$", fontsize=7)
        ax.set_title(f"$d={d}$: {numbers[d]['valid_placements']} placements", fontsize=8)
        ax.grid(False)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", default=str(ROOT / "figures" / "report"),
                        help="output directory (default: <repo>/figures/report)")
    out_dir = Path(parser.parse_args(argv).out)
    out_dir.mkdir(parents=True, exist_ok=True)
    numbers = {d: distance_numbers(d) for d in DISTANCES}
    plt.rcParams.update({"font.size": 9, "font.family": "serif"})
    plot_counts(numbers, out_dir / "counts.pdf")
    plot_flag_windows(numbers, out_dir / "flag_windows.pdf")
    (out_dir / "report_numbers.json").write_text(json.dumps(numbers, indent=1))
    for d in DISTANCES:
        print(d, {key: value for key, value in numbers[d].items() if key != "window_matrix"})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
