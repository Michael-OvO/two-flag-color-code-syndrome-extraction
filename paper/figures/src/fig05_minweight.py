"""F5: the minimum bad weight w* over the whole schedule space at d = 5, 7 and 9.

Data and their status (the caption must keep the three apart):

  d = 5, 7  all 38,465,280 schedules.  Invalid schedules: weight of the
            minimum-weight witness emitted by the generator and verified by the
            checker, ``certify/results/d{5,7}_minimum_witnesses.json``
            (``min_weight_histogram_invalid``).  Each witness is a certified
            upper bound on w*; that it is the minimum rests on the generator
            (d = 5: also on an independent recomputation; d = 7: on the
            reduction theorem), not on the checker.  Valid schedules: certified
            count, w* = d.
  d = 9     a uniform random sample of 100,000 schedules evaluated exactly by
            the C++ verifier, ``figures/analysis_summary.json``
            (``min_weight_histograms``).  The certified fraction of valid
            schedules is drawn on top of the sample for comparison.

Self-checks: the histograms add up to the space (d = 5, 7) or to the sample
size (d = 9); the d = 7 sample of the same summary file agrees with the full
d = 7 histogram within sampling error; the sampled valid fraction at d = 9
agrees with the certified one within sampling error; the d = 5 histogram is
recomputed with ``twoflag.analysis.structure.block_minimum`` and agrees.
"""
from __future__ import annotations

import json
import math

import matplotlib.pyplot as plt

import certdata
import pubstyle as ps

NAME = "fig05_minweight"
HEIGHT = 2.25
INVALID_COLOUR = "#C9C9C9"
VALID_COLOUR = ps.BLUE


def load() -> dict:
    summary = certdata.summary()
    out = {}
    for d in (5, 7):
        data = json.loads((certdata.RESULTS / f"d{d}_minimum_witnesses.json").read_text())
        assert data["ok"] is True and data["certcheck_rc"] == 0
        hist = {int(w): n for w, n in data["min_weight_histogram_invalid"].items()}
        entry = summary["distances"][str(d)]
        assert data["n_valid"] == entry["valid"] and sum(hist.values()) == entry["invalid"]
        assert data["witnesses_verified"] == entry["invalid"]
        assert max(hist) < d
        hist[d] = entry["valid"]
        out[d] = {"hist": hist, "total": entry["space"], "kind": "all"}
    analysis = json.loads((ps.ROOT / "figures" / "analysis_summary.json").read_text())["min_weight_histograms"]
    for d in (7, 9):
        assert analysis["notes"][str(d)] == "uniform sample of 100,000"
    sample9 = {int(w): n for w, n in analysis["hists"]["9"].items()}
    assert sum(sample9.values()) == 100_000
    out[9] = {"hist": sample9, "total": 100_000, "kind": "sample",
              "certified_valid_fraction": summary["counts"]["9"] / summary["distances"]["9"]["space"]}
    # consistency of the sampling: the d = 7 sample against the full d = 7 histogram
    sample7 = {int(w): n for w, n in analysis["hists"]["7"].items()}
    deviations = {}
    for w, n in out[7]["hist"].items():
        p = n / out[7]["total"]
        sigma = math.sqrt(100_000 * p * (1 - p))
        deviations[w] = (sample7.get(w, 0) - 100_000 * p) / sigma
    assert max(abs(z) for z in deviations.values()) < 4, f"d=7 sample disagrees with the full histogram: {deviations}"
    p9 = out[9]["certified_valid_fraction"]
    z9 = (sample9.get(9, 0) - 100_000 * p9) / math.sqrt(100_000 * p9 * (1 - p9))
    assert abs(z9) < 4
    # d = 5 has one octagon, so the per-octagon minimum of the reduction is the exact w*: recompute it
    import numpy as np
    from twoflag.analysis import structure

    values, counts = np.unique(structure.block_minimum(5, 0), return_counts=True)
    assert {int(v): int(c) for v, c in zip(values, counts)} == out[5]["hist"], "d=5 histogram: recomputation differs"
    out["checks"] = {"d5_histogram_recomputed_by_the_reduction": True, "d7_sample_z_scores": {str(w): round(z, 2) for w, z in deviations.items()},
                     "d9_valid_fraction_z_score": round(z9, 2)}
    return out


def main() -> dict:
    ps.apply()
    data = load()
    fig, axs = plt.subplots(1, 3, figsize=(ps.DBL, HEIGHT), sharey=True,
                            gridspec_kw={"width_ratios": [5.3, 5.3, 6.2], "wspace": 0.05, "left": 0.072, "right": 0.995,
                                         "bottom": 0.175, "top": 0.93})
    notes = {5: "all schedules", 7: "all schedules", 9: "sample of $10^5$ schedules"}
    for ax, d, letter in zip(axs, (5, 7, 9), "abc"):
        hist, total = data[d]["hist"], data[d]["total"]
        weights = sorted(hist)
        fractions = [hist[w] / total for w in weights]
        colours = [VALID_COLOUR if w == d else INVALID_COLOUR for w in weights]
        ax.bar(weights, fractions, width=0.72, color=colours, edgecolor=ps.BLACK, linewidth=0.5, zorder=2)
        errors = [0.0] * len(weights)
        if data[d]["kind"] == "sample":
            errors = [math.sqrt(f * (1 - f) / total) for f in fractions]
            ax.errorbar(weights, fractions, yerr=errors, fmt="none", ecolor=ps.BLACK, elinewidth=0.6, capsize=1.6,
                        capthick=0.6, zorder=4)
            exact = data[d]["certified_valid_fraction"]
            ax.plot([d - 0.5, d + 0.5], [exact, exact], color=ps.VERMILLION, lw=1.1, zorder=5)
        for w, fraction, error in zip(weights, fractions, errors):
            ax.text(w, (fraction + error) * 1.3, ps.mathnum(hist[w]), ha="center", va="bottom", fontsize=ps.FS_TINY,
                    color=ps.BLACK)
        ax.set_yscale("log")
        ax.set_xticks(weights)
        ax.set_xlim(weights[0] - 0.56, weights[-1] + 0.56)
        ax.set_xlabel(r"minimum bad weight $w^{*}$", labelpad=1.5)
        ax.text(0.03, 0.965, rf"({letter})\; $d={d}$, {notes[d]}", transform=ax.transAxes, ha="left", va="top",
                fontsize=ps.FS)
        ax.tick_params(axis="x", length=0)
    axs[0].set_ylim(4e-5, 9)
    axs[0].set_yticks([1e-4, 1e-3, 1e-2, 1e-1, 1])
    axs[0].set_ylabel("fraction of schedules", labelpad=2)
    for ax in axs[1:]:
        ax.tick_params(axis="y", which="both", left=True, labelleft=False)
    ps.save(fig, NAME)
    numbers = {
        "figure": NAME,
        "d5": {"histogram": {str(w): n for w, n in data[5]["hist"].items()}, "total": data[5]["total"]},
        "d7": {"histogram": {str(w): n for w, n in data[7]["hist"].items()}, "total": data[7]["total"]},
        "d9_sample": {"histogram": {str(w): n for w, n in data[9]["hist"].items()}, "total": data[9]["total"],
                      "certified_valid_fraction": data[9]["certified_valid_fraction"]},
        "checks": data["checks"],
        "sources": ["certify/results/d5_minimum_witnesses.json", "certify/results/d7_minimum_witnesses.json",
                    "certify/results/certificate_summary.json", "figures/analysis_summary.json"],
    }
    ps.write_numbers(NAME, numbers)
    return numbers


if __name__ == "__main__":
    main()
