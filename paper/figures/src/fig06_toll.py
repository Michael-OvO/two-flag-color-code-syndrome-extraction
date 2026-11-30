"""F6: the toll table of a schedule against the requirement of each octagon of the d = 9 code.

For an octagon b and a local pattern E (a subset of its eight qubits, taken
modulo the octagon itself), kappa(E) is the toll (the least number of faults
inside the gadget that leave the data error E with both flags silent) and
m(E) = m_9^b(E) is the least number of further data faults that complete E to
a logical operator.  The octagon passes iff kappa(E) + m(E) >= 9 for every E.
Each panel counts the 127 nonzero patterns by (m, kappa).

Top row: the certified V9 schedule of F2.  Bottom row: the first schedule of
the certified d = 7 list that is not in the d = 9 list (a member of V7 minus
V9); it has one pattern with kappa + m = 8 on the octagons b = 1, 2.

Data: toll tables from ``twoflag.tables`` (through
``twoflag.analysis.common.schedule_toll_table``), m from
``twoflag.analysis.common.danger_profile``; membership of the two schedules
from the certified lists.  The octagons are grouped by equal m table; the
names "interior" and "boundary" are those of
``twoflag.analysis.structure.block_types``.
"""
from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Polygon, Rectangle

import certdata
import pubstyle as ps
from fig02_gadget import PI, PLACEMENT
from twoflag.analysis import common, structure
from twoflag.schedule import Schedule

NAME = "fig06_toll"
D = 9
ALL_ONES = 255
HEIGHT = 3.05
CMAP = LinearSegmentedColormap.from_list("counts", ["#EAF2FA", "#9CC3E6", ps.BLUE, "#003A5D"])


def groups_of_blocks() -> list[dict]:
    """Octagons of the d = 9 code grouped by identical m table, with their type name."""
    types = {t.block: t.type for t in structure.block_types((D,))}
    groups: dict[bytes, dict] = {}
    for block in sorted(types):
        m = common.danger_profile(D, block).astype(int)
        assert all(m[E] == m[ALL_ONES - E] for E in range(256)), "m is not complement invariant"
        entry = groups.setdefault(m.tobytes(), {"blocks": [], "m": m, "type": types[block]})
        assert entry["type"] == types[block]
        entry["blocks"].append(block)
    return list(groups.values())


def count_table(schedule: Schedule, m: np.ndarray) -> tuple[dict, int, list[int]]:
    toll = common.schedule_toll_table(schedule).astype(int)
    toll = np.minimum(toll, toll[ALL_ONES - np.arange(256)])
    counts: dict[tuple[int, int], int] = {}
    worst, violating = 99, []
    for E in range(1, 128):  # one pattern of every pair {E, complement of E}, the empty pattern excluded
        key = (int(m[E]), int(toll[E]))
        counts[key] = counts.get(key, 0) + 1
        slack = toll[E] + m[E] - D
        worst = min(worst, int(slack))
        if slack < 0:
            violating.append(E)
    return counts, worst, violating


def main() -> dict:
    ps.apply()
    valid9 = set(certdata.valid_list(9))
    valid_row = (PLACEMENT, "".join(map(str, PI)))
    assert valid_row in valid9
    gap_row = next(row for row in certdata.valid_list(7) if row not in valid9)
    schedules = [("$V_9$", valid_row), (r"$V_7\setminus V_9$", gap_row)]
    groups = groups_of_blocks()
    m_values = sorted({int(v) for g in groups for v in g["m"][1:ALL_ONES]})
    tables = {}
    for name, (placement, pi) in schedules:
        schedule = Schedule(tuple(int(c) for c in pi), placement)
        tables[name] = [count_table(schedule, g["m"]) for g in groups]
    k_max = max(k for name in tables for counts, _, _ in tables[name] for (_, k) in counts)
    k_values = list(range(1, k_max + 1))
    vmax = max(n for name in tables for counts, _, _ in tables[name] for n in counts.values())

    fig, axs = plt.subplots(2, len(groups), figsize=(ps.COL, HEIGHT), sharex=True, sharey=True,
                            gridspec_kw={"left": 0.118, "right": 0.935, "bottom": 0.105, "top": 0.925,
                                         "wspace": 0.07, "hspace": 0.2})
    record = {}
    for row, (name, (placement, pi)) in enumerate(schedules):
        for column, group in enumerate(groups):
            ax = axs[row, column]
            counts, worst, violating = tables[name][column]
            # the region kappa + m < d, where a pattern would be a bad set of fewer than d faults
            corners = [(m_values[0] - 0.5, 0.5)]
            for m in m_values:
                required = D - m
                corners += [(m - 0.5, required - 0.5), (m + 0.5, required - 0.5)]
            corners += [(m_values[-1] + 0.5, 0.5)]
            ax.add_patch(Polygon(corners, closed=True, fc="#F3F3F3", ec="#A8A8A8", lw=0.0, hatch="////", zorder=0))
            for (m, k), n in counts.items():
                bad = k + m < D
                ax.add_patch(Rectangle((m - 0.5, k - 0.5), 1, 1, fc=CMAP(n / vmax), ec="white", lw=0.4, zorder=1))
                ax.text(m, k - 0.03, str(n), ha="center", va="center", fontsize=ps.FS_SMALL, zorder=3,
                        color="white" if n / vmax > 0.5 else ps.BLACK)
                if bad:
                    ax.add_patch(Rectangle((m - 0.5, k - 0.5), 1, 1, fc="none", ec=ps.VERMILLION, lw=1.4, zorder=4))
            ax.plot([c[0] for c in corners[1:-1]], [c[1] for c in corners[1:-1]], color=ps.VERMILLION, lw=1.1,
                    zorder=2, solid_joinstyle="miter")
            ax.set_xlim(m_values[0] - 0.5, m_values[-1] + 0.5)
            ax.set_ylim(0.5, k_max + 0.5)
            ax.set_xticks(m_values)
            ax.set_yticks(k_values)
            ax.tick_params(length=0, pad=2)
            for spine in ax.spines.values():
                spine.set_visible(True)
                spine.set_linewidth(0.5)
            if row == 0:
                blocks = ",".join(str(b) for b in group["blocks"])
                ax.set_title(rf"{group['type']}, $b{{=}}{blocks}$", fontsize=ps.FS_SMALL, pad=3)
            else:
                ax.set_xlabel(rf"$m^{{b}}_{{{D}}}(E)$", labelpad=1.5)
            if column == 0:
                ax.set_ylabel(r"toll $\kappa_S(E)$", labelpad=2)
                ps.panel_label(ax, f"({'ab'[row]})", x=-0.36, y=1.0, dy=2)
            record[f"{name} / b={group['blocks']}"] = {
                "placement": placement, "pi": pi, "type": group["type"], "min_slack": worst,
                "patterns_with_negative_slack": len(violating),
                "tight_patterns": sum(n for (m, k), n in counts.items() if k + m == D),
                "counts": {f"m={m},kappa={k}": n for (m, k), n in sorted(counts.items())}}
            assert sum(counts.values()) == 127
        axs[row, -1].text(1.045, 0.5, rf"$S\in {name[1:-1]}$", transform=axs[row, -1].transAxes, rotation=270,
                          ha="left", va="center", fontsize=ps.FS)
    # the two examples must behave as their lists say
    assert all(worst >= 0 for _, worst, _ in tables["$V_9$"]), "the V9 example violates a block condition"
    assert min(worst for _, worst, _ in tables[r"$V_7\setminus V_9$"]) == -1
    ps.save(fig, NAME)
    numbers = {"figure": NAME, "distance": D, "panels": record,
               "sources": ["certify/results/d7_valid.txt.gz", "certify/results/d9_valid.txt.gz", "twoflag/tables.py",
                           "twoflag/analysis/common.py", "twoflag/analysis/structure.py"]}
    ps.write_numbers(NAME, numbers)
    return numbers


if __name__ == "__main__":
    main()
