"""F12 (optional): time per schedule of six exact checkers on schedules valid at d = 7.

Data: ``paper/figures/data/baseline_comparison.json``, copied from the scratch
report of the baseline comparison by ``collect_scratch_data.py`` (the JSON
file records the provenance and the caveats).  Single thread, lists of 1,000
schedules valid at d = 7 (80 for the slowest tool), measured once on a loaded
shared machine: the values are indicative, with an uncertainty of a few tens
of percent, and the fast tools are prototypes and an earlier build of the
checker, not the certified ``certcheck 2.0``.  The names of the tools follow
``docs/baseline_comparison.md`` (the durable report of the same comparison,
whose Section 6 gives in-process times of ``certcheck 2.0``; those are not
shown here because they exclude process start-up).
"""
from __future__ import annotations

import json

import matplotlib.pyplot as plt

import pubstyle as ps

NAME = "fig12_timing"
D = 7
HEIGHT = 1.75
#: Label in the figure for each tool key of the data file, slowest first.
LABELS = [
    ("spark_logical (parent paper's search) on the two-flag effective matrix", "search of Ref.~[parent]"),
    ("legacy checker, effective matrix + rewritten search", "earlier checker, classic path"),
    ("legacy checker, packed-bit meet-in-the-middle (unmodified binary)", "earlier checker, bit path"),
    ("certcheck (earlier binary, plain search)", "plain search (certcheck 1.1)"),
    ("block-method prototype (blockcheck)", "block method (second prototype)"),
    ("algebraic prototype (algcheck)", "block method (prototype)"),
]


def duration(seconds: float) -> str:
    """Two significant figures with a unit."""
    for factor, unit in ((1, "s"), (1e-3, "ms"), (1e-6, r"$\mu$s")):
        if seconds >= factor:
            value = seconds / factor
            return f"{float(f'{value:.2g}'):g}" + r"\," + unit
    return f"{seconds:.1e} s"


def main() -> dict:
    ps.apply()
    data = json.loads((ps.DATADIR / "baseline_comparison.json").read_text())
    times = data["timing"][str(D)]["seconds_per_valid_schedule"]
    assert set(times) == {key for key, _ in LABELS}
    values = [times[key]["value"] for key, _ in LABELS]
    assert values == sorted(values, reverse=True)

    fig = plt.figure(figsize=(ps.COL, HEIGHT))
    ax = fig.add_axes((0.515, 0.235, 0.47, 0.745))
    ys = list(range(len(values)))[::-1]
    for y, value in zip(ys, values):
        ax.plot([2e-5, value], [y, y], color="#B0B0B0", lw=0.5, zorder=1)
        ax.text(value * 1.6, y, duration(value), ha="left", va="center", fontsize=ps.FS_SMALL)
    ax.plot(values, ys, "o", color=ps.BLUE, ms=4.2, zorder=3, clip_on=False)
    ax.set_xscale("log")
    ax.set_xlim(2e-5, 30)
    ax.set_ylim(-0.6, len(values) - 0.4)
    ax.set_yticks(ys, [label.replace("Ref.~[parent]", "the parent paper") for _, label in LABELS],
                  fontsize=ps.FS_SMALL)
    ax.set_xticks([1e-4, 1e-2, 1])
    ax.set_xticks([1e-3, 1e-1, 10], minor=True)
    ax.tick_params(axis="x", which="minor", labelbottom=False, length=2.5)
    ax.tick_params(axis="y", length=0, pad=3)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("seconds per schedule", labelpad=1.5)
    ps.save(fig, NAME)
    numbers = {"figure": NAME, "distance": D,
               "seconds_per_schedule": {label: times[key]["value"] for key, label in LABELS},
               "n_schedules": {label: times[key]["n"] for key, label in LABELS},
               "ratio_to_fastest": {label: round(times[key]["value"] / values[-1], 1) for key, label in LABELS},
               "caveats": data["caveats"], "sources": ["paper/figures/data/baseline_comparison.json"]}
    ps.write_numbers(NAME, numbers)
    return numbers


if __name__ == "__main__":
    main()
