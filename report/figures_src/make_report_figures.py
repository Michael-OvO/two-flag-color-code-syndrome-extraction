"""Figures for the research report (report/main.tex) that figures/ does not have.

    .venv/bin/python report/figures_src/make_report_figures.py

Reads only the committed sweep results twoflag/results/d{5,7,9}_counts.csv and
twoflag/results/d{5,7,9}_valid.csv.gz (read-only) and writes
    figures/report/counts.pdf          valid-schedule counts (log scale)
    figures/report/flag_windows.pdf    flag windows (gap pairs) of valid placements
    figures/report/report_numbers.json every number shown in the two figures
The valid lists are identical to the certified lists (certify/, recorded as
matches_twoflag_results); the numbers printed here are derived from them.
"""
from __future__ import annotations

import csv
import gzip
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "twoflag" / "results"
OUT = ROOT / "figures" / "report"
DS = (5, 7, 9)


def gap_pairs(placement: str):
    """Gap pairs (a, b) of flags '1' and '2'; gap g lies before the g-th data event."""
    g, pos = 0, {"1": [], "2": []}
    for ch in placement:
        if ch == "D":
            g += 1
        else:
            pos[ch].append(g)
    return [tuple(pos["1"]), tuple(pos["2"])]


def load(d: int) -> dict:
    rows = list(csv.DictReader(open(RES / f"d{d}_counts.csv")))
    total = sum(int(r["valid_count"]) for r in rows)
    legacy = sum(int(r["valid_count"]) for r in rows if int(r["legacy_pair"]) >= 0)
    vpl = [r for r in rows if int(r["valid_count"]) > 0]
    with gzip.open(RES / f"d{d}_valid.csv.gz", "rt") as fh:
        vrows = list(csv.DictReader(fh))
    assert len(vrows) == total
    pis = {r["pi"] for r in vrows}
    pis_legacy = {r["pi"] for r in vrows if r["legacy_config_index"] != ""}
    win = np.zeros((9, 9), dtype=int)
    for r in vpl:
        for a, b in gap_pairs(r["placement"]):
            win[a, b] += 1
    # Time reversal is a fixed-point-free involution on the valid set
    # (Theorem T3; claim C7), so the number of reversal pairs is total / 2.
    assert total % 2 == 0, "odd valid count: reversal pairing violated"
    return {
        "valid": total, "valid_legacy714": legacy, "valid_extra240": total - legacy,
        "reversal_pairs": total // 2, "distinct_pi": len(pis),
        "distinct_pi_legacy714": len(pis_legacy),
        "valid_placements": len(vpl),
        "valid_placements_legacy714": sum(int(r["legacy_pair"]) >= 0 for r in vpl),
        "window_matrix": win.tolist(),
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    data = {d: load(d) for d in DS}
    plt.rcParams.update({"font.size": 9, "font.family": "serif"})

    # ---------------------------------------------------------------- counts
    keys = [("valid", "valid schedules in $\\mathcal{S}$"),
            ("valid_legacy714", "of which in the legacy space"),
            ("reversal_pairs", "reversal pairs"),
            ("distinct_pi", "distinct data orders $\\pi$"),
            ("valid_placements", "placements carrying a valid schedule")]
    colors = ["#1f4e79", "#5b8fc9", "#9dbbe0", "#c0504d", "#7f7f7f"]
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    w = 0.16
    x = np.arange(len(DS))
    for i, (k, lab) in enumerate(keys):
        vals = [data[d][k] for d in DS]
        bars = ax.bar(x + (i - 2) * w, vals, w, label=lab, color=colors[i])
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v * 1.15, f"{v:,}", ha="center",
                    va="bottom", fontsize=5.5, rotation=90)
    ax.set_yscale("log")
    ax.set_ylim(50, 2e7)
    ax.set_xticks(x, [f"$d={d}$" for d in DS])
    ax.set_ylabel("number")
    ax.legend(fontsize=6.5, loc="upper right", frameon=False, ncol=1)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "counts.pdf")
    plt.close(fig)

    # ---------------------------------------------------------- flag windows
    fig, axs = plt.subplots(1, 3, figsize=(6.6, 2.4))
    for ax, d in zip(axs, DS):
        m = np.array(data[d]["window_matrix"], dtype=float)
        mm = np.where(m > 0, m, np.nan)
        ax.imshow(mm, cmap="Blues", vmin=0, origin="upper")
        for a in range(9):
            for b in range(9):
                if m[a, b] > 0:
                    ax.text(b, a, int(m[a, b]), ha="center", va="center", fontsize=5,
                            color="white" if m[a, b] > 0.6 * np.nanmax(mm) else "black")
        ax.set_xticks(range(9))
        ax.set_yticks(range(9))
        ax.tick_params(labelsize=6)
        ax.set_xlabel("end gap $b$", fontsize=7)
        if d == 5:
            ax.set_ylabel("start gap $a$", fontsize=7)
        ax.set_title(f"$d={d}$: {data[d]['valid_placements']} placements", fontsize=8)
        ax.grid(False)
    fig.tight_layout()
    fig.savefig(OUT / "flag_windows.pdf")
    plt.close(fig)
    (OUT / "report_numbers.json").write_text(json.dumps(data, indent=1))
    for d in DS:
        print(d, {k: v for k, v in data[d].items() if k != "window_matrix"})


if __name__ == "__main__":
    main()
