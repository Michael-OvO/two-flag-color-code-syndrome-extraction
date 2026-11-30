"""F8: circuit-level corroboration with Stim circuits.

For every one of the 17,664 schedules of V7 the exact circuit distance was
computed at d = 7 and at d = 9 in four memory experiments (A: one noisy round,
X sector; AX: one noisy round, Z sector; B2, B3: two and three noisy rounds, X
sector).  Panel (a) counts the (schedule, experiment) pairs by the value
predicted by the certified one-round result and the circuit distance found;
panel (b) shows the CPU time per schedule.

Data: ``twoflag_stim/results/d7valid_at7__A+AX+B2+B3.{json,csv.gz}``,
``d7valid_at9__A+AX+B2.{json,csv.gz}``, ``d7valid_at9__B3.{json,csv.gz}``.
The script reads the per-schedule tables, not only the summaries, and checks
them against the certified lists of ``certify/results``: the schedules are
exactly V7; the predicted value at d = 9 is 9 on V9 and 8 on V7 minus V9; the
circuit distance equals the predicted value in every row and experiment.
No claim of the paper rests on these numbers (corroboration only).
"""
from __future__ import annotations

import csv
import gzip
import json

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

import certdata
import pubstyle as ps
from twoflag.placements import placement_string

NAME = "fig08_stim"
RESULTS = ps.ROOT / "twoflag_stim" / "results"
FILES = {7: ["d7valid_at7__A+AX+B2+B3"], 9: ["d7valid_at9__A+AX+B2", "d7valid_at9__B3"]}
EXPERIMENTS = ["A", "AX", "B2", "B3"]
HEIGHT = 2.05


def load() -> dict:
    valid7 = set(certdata.valid_list(7))
    valid9 = set(certdata.valid_list(9))
    pairs: dict[tuple[int, int, int], int] = {}  # (d, predicted, measured) -> number of (schedule, experiment) pairs
    cpu: dict[int, dict[str, float]] = {7: {}, 9: {}}
    stim_versions = set()
    for d, names in FILES.items():
        seen_experiments = []
        for name in names:
            summary = json.loads((RESULTS / f"{name}.json").read_text())
            cpu[d].update(summary["cpu_seconds_per_schedule"])
            if "stim_version" in summary:
                stim_versions.add(summary["stim_version"])
            with gzip.open(RESULTS / f"{name}.csv.gz", "rt") as fh:
                rows = list(csv.DictReader(fh))
            assert len(rows) == len(valid7)
            schedules = {(placement_string(int(row["placement_id"])), row["pi"]) for row in rows}
            assert schedules == valid7, f"{name}: the schedules are not the certified V7"
            experiments = [e for e in EXPERIMENTS if e in rows[0]]
            seen_experiments += experiments
            for row in rows:
                schedule = (placement_string(int(row["placement_id"])), row["pi"])
                predicted = int(row["expected"])
                certified = d if d == 7 or schedule in valid9 else d - 1
                assert predicted == certified, f"{name}: predicted value differs from the certificate"
                for experiment in experiments:
                    key = (d, predicted, int(row[experiment]))
                    pairs[key] = pairs.get(key, 0) + 1
        assert sorted(seen_experiments) == sorted(EXPERIMENTS)
    return {"pairs": pairs, "cpu": cpu, "n": len(valid7), "n9": len(valid9), "stim_versions": sorted(stim_versions)}


def main() -> dict:
    ps.apply()
    data = load()
    pairs = data["pairs"]
    assert all(predicted == measured for (_, predicted, measured) in pairs), "a circuit distance differs"
    n_exp = len(EXPERIMENTS)
    assert pairs == {(7, 7, 7): n_exp * data["n"], (9, 9, 9): n_exp * data["n9"],
                     (9, 8, 8): n_exp * (data["n"] - data["n9"])}

    fig = plt.figure(figsize=(ps.COL, HEIGHT))
    # ---------------------------------------------------------------- (a) predicted against found
    ax = fig.add_axes((0.105, 0.24, 0.47, 0.64))
    columns = [(7, 7), (9, 8), (9, 9)]  # (code distance, predicted value)
    values = [7, 8, 9]
    for i, (d, predicted) in enumerate(columns):
        for j, measured in enumerate(values):
            possible = measured <= d
            n = pairs.get((d, predicted, measured), 0)
            if not possible:
                ax.add_patch(Rectangle((i - 0.5, j - 0.5), 1, 1, fc="#F3F3F3", ec="#A8A8A8", lw=0, hatch="////"))
                continue
            ax.add_patch(Rectangle((i - 0.5, j - 0.5), 1, 1, fc=ps.BLUE if n else "white", ec="none"))
            if n:
                text = rf"${n_exp}\times$" + "\n" + ps.mathnum(n // n_exp)
                ax.text(i, j, text, ha="center", va="center", fontsize=ps.FS_SMALL, color="white", linespacing=1.1)
            else:
                ax.text(i, j, "0", ha="center", va="center", fontsize=ps.FS_SMALL, color=ps.BLACK)
    for k in range(len(columns) + 1):
        ax.plot([k - 0.5, k - 0.5], [-0.5, 2.5], color=ps.BLACK, lw=0.5)
        ax.plot([-0.5, 2.5], [k - 0.5, k - 0.5], color=ps.BLACK, lw=0.5)
    ax.set_xlim(-0.5, 2.5)
    ax.set_ylim(-0.5, 2.5)
    ax.set_xticks(range(3), [rf"${p}$" + "\n" + rf"\footnotesize $d={d}$" if ps.USE_TEX else f"{p}\nd={d}"
                             for d, p in columns])
    ax.set_yticks(range(3), [str(v) for v in values])
    ax.tick_params(length=0, pad=2.5)
    ax.set_xlabel(r"certified $w^{*}$ (one round)", labelpad=2)
    ax.set_ylabel("circuit distance", labelpad=2)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ps.panel_label(ax, "(a)", x=-0.2, y=1.0, dy=3)
    # ---------------------------------------------------------------- (b) CPU time
    bx = fig.add_axes((0.735, 0.24, 0.255, 0.64))
    styles = {7: {"marker": "o", "mfc": "white", "color": ps.VERMILLION, "ls": "--"},
              9: {"marker": "s", "mfc": ps.BLUE, "color": ps.BLUE, "ls": "-"}}
    for d in (7, 9):
        times = [data["cpu"][d][e] for e in EXPERIMENTS]
        bx.plot(range(n_exp), times, label=rf"$d={d}$", ms=3.8, lw=0.8, mew=0.8, **styles[d])
    bx.set_yscale("log")
    bx.set_xticks(range(n_exp), EXPERIMENTS)
    bx.set_xlim(-0.4, n_exp - 0.6)
    bx.set_ylim(8e-3, 2)
    bx.set_xlabel("experiment", labelpad=2)
    bx.set_ylabel("CPU s per schedule", labelpad=1)
    bx.legend(loc="upper left", handlelength=1.8, borderaxespad=0.1)
    ps.panel_label(bx, "(b)", x=-0.52, y=1.0, dy=3)
    ps.save(fig, NAME)
    numbers = {
        "figure": NAME, "schedules": data["n"], "experiments": EXPERIMENTS,
        "pairs": {f"d={d},predicted={p},found={m}": n for (d, p, m), n in sorted(pairs.items())},
        "mismatches": 0, "cpu_seconds_per_schedule": {str(d): data["cpu"][d] for d in (7, 9)},
        "stim_versions_recorded": data["stim_versions"],
        "sources": [f"twoflag_stim/results/{name}.{ext}" for names in FILES.values() for name in names
                    for ext in ("json", "csv.gz")] + ["certify/results/d7_valid.txt.gz",
                                                      "certify/results/d9_valid.txt.gz"],
    }
    ps.write_numbers(NAME, numbers)
    return numbers


if __name__ == "__main__":
    main()
