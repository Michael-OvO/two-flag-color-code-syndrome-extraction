"""F10: the flag windows of the placements that carry a valid schedule.

A flag window is the pair (a, b) of the gaps of the flag's two CNOTs, gap g
being the slot after g data CNOTs (a < b because the window must enclose a
data CNOT).  For each distance the panel counts, over the placements that
carry at least one valid schedule, the windows (two per placement).

Data: the certified lists ``certify/results/d{5,7,9}_valid.txt.gz`` (which
placements carry a valid schedule) and ``twoflag.placements`` (all 954
placements, for the count of placements with the property).  Self-checks: the
matrices equal ``window_matrix`` of ``figures/report/report_numbers.json``
(computed there from the sweep results); the placements at d = 7 and d = 9
coincide; every valid placement has a window with a <= 1 and a window with
b >= 7.
"""
from __future__ import annotations

import json

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Polygon, Rectangle

import certdata
import pubstyle as ps
from twoflag.placements import all_placements

NAME = "fig10_windows"
N = certdata.N_GAPS
HEIGHT = 2.02
CMAP = LinearSegmentedColormap.from_list("counts", ["#EAF2FA", "#9CC3E6", ps.BLUE, "#003A5D"])


def has_property(placement: str) -> bool:
    (a1, b1), (a2, b2) = certdata.gap_pairs(placement)
    return min(a1, a2) <= 1 and max(b1, b2) >= N - 2


def window_matrix(placements) -> np.ndarray:
    matrix = np.zeros((N, N), dtype=int)  # [start gap a, end gap b]
    for placement in placements:
        for a, b in certdata.gap_pairs(placement):
            assert a < b
            matrix[a, b] += 1
    return matrix


def main() -> dict:
    ps.apply()
    placements = {d: certdata.derived_counts(d)["placements"] for d in certdata.DISTANCES}
    assert placements[7] == placements[9], "the valid placements at d = 7 and d = 9 differ"
    assert set(placements[7]) <= set(placements[5])
    everything = all_placements()
    assert len(everything) == 954 and all(p in everything for p in placements[5])
    n_property = sum(has_property(p) for p in everything)
    for d in certdata.DISTANCES:
        assert all(has_property(p) for p in placements[d]), f"d={d}: a valid placement without the property"
    matrices = {d: window_matrix(placements[d]) for d in certdata.DISTANCES}
    recorded = json.loads((ps.ROOT / "figures" / "report" / "report_numbers.json").read_text())
    for d in certdata.DISTANCES:
        assert matrices[d].tolist() == recorded[str(d)]["window_matrix"], "differs from report_numbers.json"
        assert matrices[d].sum() == 2 * len(placements[d])
    panels = [("(a)", r"$d=5$", 5), ("(b)", r"$d=7,\,9$", 7)]
    vmax = max(int(matrices[d].max()) for _, _, d in panels)

    fig, axs = plt.subplots(1, 2, figsize=(ps.COL, HEIGHT), sharey=True,
                            gridspec_kw={"left": 0.1, "right": 0.995, "bottom": 0.165, "top": 0.885, "wspace": 0.07})
    for ax, (letter, title, d) in zip(axs, panels):
        matrix = matrices[d]
        # windows that cannot occur (b <= a)
        stairs = [(-0.5, -0.5)]
        for a in range(N):
            stairs += [(a + 0.5, a - 0.5), (a + 0.5, a + 0.5)]
        stairs += [(-0.5, N - 0.5)]
        ax.add_patch(Polygon(stairs, closed=True, fc="#F3F3F3", ec="#B0B0B0", lw=0, hatch="/////", zorder=0))
        for a in range(N):
            for b in range(a + 1, N):
                n = int(matrix[a, b])
                ax.add_patch(Rectangle((b - 0.5, a - 0.5), 1, 1, fc=CMAP(n / vmax) if n else "white", ec="#C8C8C8",
                                       lw=0.3, zorder=1))
                if n:
                    ax.text(b, a - 0.04, str(n), ha="center", va="center", fontsize=ps.FS_TINY, zorder=3,
                            color="white" if n / vmax > 0.5 else ps.BLACK)
        # the two strips of the window property: a <= 1 and b >= 7
        ax.add_patch(Rectangle((0.5, -0.5), N - 1, 2, fc="none", ec=ps.VERMILLION, lw=1.0, zorder=4))
        ax.add_patch(Rectangle((N - 2.5, -0.5), 2, N - 1, fc="none", ec=ps.VERMILLION, lw=1.0, ls=(0, (3, 1.5)),
                               zorder=4))
        ax.set_xlim(-0.5, N - 0.5)
        ax.set_ylim(-0.5, N - 0.5)
        ax.set_aspect("equal")
        ax.set_xticks(range(N))
        ax.set_yticks(range(N))
        ax.tick_params(length=0, pad=2, labelsize=ps.FS_SMALL)
        ax.set_xlabel("end gap $b$", labelpad=1.5)
        ax.set_title(rf"{letter}\; {title}: {len(placements[d])} placements", fontsize=ps.FS, pad=3, loc="left",
                     x=-0.02)
        for spine in ax.spines.values():
            spine.set_visible(True)
            spine.set_linewidth(0.5)
    axs[0].set_ylabel("start gap $a$", labelpad=2)
    ps.save(fig, NAME)
    numbers = {
        "figure": NAME, "placements_total": len(everything), "placements_with_property": n_property,
        "valid_placements": {str(d): len(placements[d]) for d in certdata.DISTANCES},
        "valid_placements_d7_equal_d9": True, "every_valid_placement_has_property": True,
        "window_matrix_start_end": {str(d): matrices[d].tolist() for d in certdata.DISTANCES},
        "sources": [f"certify/results/d{d}_valid.txt.gz" for d in certdata.DISTANCES]
        + ["twoflag/placements.py", "figures/report/report_numbers.json"],
    }
    ps.write_numbers(NAME, numbers)
    return numbers


if __name__ == "__main__":
    main()
