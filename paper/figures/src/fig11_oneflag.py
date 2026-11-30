"""F11: one flag against two flags on the octagon, at d = 5.

Distribution of the minimum bad weight w* over all gadgets and data orders:
single-flag octagon gadgets (36 flag windows x 8! orders = 1,451,520; the
setting of Pato, Tansuwannont and Brown, Appendix B) and two-flag gadgets
(954 placements x 8! = 38,465,280).  No single-flag gadget reaches w* = 5.

Data: single flag, ``twoflag.analysis.literature.pato_no_go(5)`` recomputed
here and compared with ``figures/analysis_summary.json``
(``pato_single_flag_no_go``); two flags, the d = 5 histogram of F5
(``certify/results/d5_minimum_witnesses.json`` and the certified count).
The single-flag numbers are a regression check of a published theorem; they
are not part of the certificate.
"""
from __future__ import annotations

import json

import matplotlib.pyplot as plt

import pubstyle as ps
from fig05_minweight import load as load_two_flag
from twoflag.analysis import literature

NAME = "fig11_oneflag"
D = 5
HEIGHT = 2.1


def main() -> dict:
    ps.apply()
    result = literature.pato_no_go(D, classify=False)
    one = {int(w): int(n) for w, n in result.min_weight_hist.items()}
    recorded = json.loads((ps.ROOT / "figures" / "analysis_summary.json").read_text())["pato_single_flag_no_go"][str(D)]
    assert recorded["exact"] is True and recorded["n_schedules"] == result.n_schedules == sum(one.values())
    assert {int(w): n for w, n in recorded["min_weight_hist"].items()} == one
    assert result.no_go_holds and max(one) == D - 1 == result.max_min_weight
    assert result.n_schedules == len(literature.WINDOWS) * 40320 and len(literature.WINDOWS) == 36
    two_data = load_two_flag()[D]
    two, two_total = two_data["hist"], two_data["total"]
    weights = list(range(2, D + 1))

    fig = plt.figure(figsize=(ps.COL, HEIGHT))
    ax = fig.add_axes((0.125, 0.17, 0.865, 0.8))
    series = [("one flag", one, result.n_schedules, "#FCEBC8", "#C98A00", "////", -0.2),
              ("two flags", two, two_total, ps.BLUE, ps.BLUE, None, 0.2)]
    for label, hist, total, face, hatch_colour, hatch, shift in series:
        fractions = [hist.get(w, 0) / total for w in weights]
        xs = [w + shift for w in weights]
        ax.bar(xs, fractions, width=0.38, color=face, edgecolor=hatch_colour, linewidth=0, hatch=hatch)
        ax.bar(xs, fractions, width=0.38, color="none", edgecolor=ps.BLACK, linewidth=0.5,
               label=rf"{label} ({ps.mathnum(total)} gadgets)")
        for x, w, fraction in zip(xs, weights, fractions):
            ax.text(x, fraction + 0.012, ps.mathnum(hist.get(w, 0)), ha="center", va="bottom", rotation=90,
                    fontsize=ps.FS_TINY)
    handles = [plt.Rectangle((0, 0), 1, 1, fc=face, ec=hatch_colour, lw=0.5, hatch=hatch)
               for _, _, _, face, hatch_colour, hatch, _ in series]
    ax.legend(handles, [rf"{label}: {ps.mathnum(total)} schedules" for label, _, total, *_ in series],
              loc="upper left", handlelength=1.6, borderaxespad=0.2)
    ax.axvline(D - 0.5, color=ps.BLACK, lw=0.5, ls=(0, (2, 2)))
    ax.text(D, 0.36, "valid", ha="center", va="bottom", fontsize=ps.FS_SMALL)
    ax.set_xticks(weights)
    ax.set_xlim(1.45, D + 0.55)
    ax.set_ylim(0, 0.86)
    ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8])
    ax.set_xlabel(rf"minimum bad weight $w^{{*}}$ at $d={D}$", labelpad=1.5)
    ax.set_ylabel("fraction of schedules", labelpad=2)
    ax.tick_params(axis="x", length=0)
    ps.save(fig, NAME)
    numbers = {"figure": NAME, "distance": D,
               "one_flag": {"histogram": {str(w): one.get(w, 0) for w in weights}, "total": result.n_schedules,
                            "windows": len(literature.WINDOWS)},
               "two_flags": {"histogram": {str(w): two.get(w, 0) for w in weights}, "total": two_total},
               "sources": ["twoflag/analysis/literature.py", "figures/analysis_summary.json",
                           "certify/results/d5_minimum_witnesses.json", "certify/results/certificate_summary.json"]}
    ps.write_numbers(NAME, numbers)
    return numbers


if __name__ == "__main__":
    main()
