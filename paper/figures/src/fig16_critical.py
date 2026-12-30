"""F16: the critical patterns of an octagon.

A critical pattern is a set Y of four qubits of an octagon in which a logical
operator of weight d meets the octagon; equivalently |Y| = 4 and the least
number of data errors that complete Y to a logical operator is d - 4.
(a) A logical operator of weight 9 on the d = 9 patch that meets octagon b = 1
in a critical pattern.  (b), (c) All 35 sets of four labels up to complement:
the critical ones, sorted by the distance at which they first occur, and the
others.  The numbers are the least numbers of faults (in the gadget or on the
data qubits of the octagon) that leave the pattern or its complement with no
raised flag, for the schedule of F2 and for the first schedule of the certified
d = 7 list that is not in the d = 9 list.

Data: completion weights from ``twoflag.analysis.common.danger_profile``, toll
tables from ``schedule_toll_table``, membership of the schedules from the
certified lists.  Self-checks: the numbers of critical pairs are 5, 12, 14; the
operator of (a) commutes with every check, has weight 9 and contains the pattern;
a schedule is in the certified list of distance d iff all critical numbers are at
least 4 (tested for the two schedules).
"""
from __future__ import annotations

import math
from itertools import combinations

import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon

import certdata
import lattice
import pubstyle as ps
from fig02_gadget import PI, PLACEMENT
from twoflag.analysis import common
from twoflag.codes import get_code
from twoflag.schedule import Schedule

NAME = "fig16_critical"
HEIGHT = 4.2
D, BLOCK, SHOWN = 9, 1, (0, 1, 5, 6)  # panel (a)
PAIRS = [(0, *rest) for rest in combinations(range(1, 8), 3)]  # one set of four labels of every complementary pair


def bits(labels) -> int:
    return sum(1 << k for k in labels)


def first_distance() -> dict[tuple, int | None]:
    """For every pair the smallest distance at which it is critical on some octagon (None: never up to 9)."""
    found: dict[tuple, int | None] = {pair: None for pair in PAIRS}
    for d in (9, 7, 5):
        critical = {pair for block in range(len(get_code(d).weight8)) for pair in PAIRS
                    if common.danger_profile(d, block)[bits(pair)] == d - 4}
        assert len(critical) == {5: 5, 7: 12, 9: 14}[d]
        assert all(found[pair] is not None for pair in critical) or d == 9, "the sets are not nested"
        found.update(dict.fromkeys(critical, d))
    return found


def least_faults(row: tuple[str, str]) -> dict[tuple, int]:
    placement, pi = row
    toll = common.schedule_toll_table(Schedule(tuple(int(c) for c in pi), placement)).astype(int)
    cost = lambda y: min(int(toll[E]) + (E ^ y).bit_count() for E in range(256))
    return {pair: min(cost(bits(pair)), cost(255 ^ bits(pair))) for pair in PAIRS}


def logical_through(p: lattice.Patch) -> tuple[list[int], list[int]]:
    """Qubits of a weight-9 logical operator that meets octagon BLOCK in SHOWN: (on the octagon, elsewhere)."""
    support = p.code.checks[p.code.weight8[BLOCK]]
    inside = [support[k] for k in SHOWN]
    column = [sum(1 << c for c, check in enumerate(p.code.checks) if q in check) for q in range(p.code.n)]
    target = 0
    for q in inside:
        target ^= column[q]
    outside = [q for q in range(p.code.n) if q not in support]
    pairs: dict[int, list] = {}
    for pair in combinations(outside, 2):
        pairs.setdefault(column[pair[0]] ^ column[pair[1]], []).append(pair)
    options = []
    for a, b, c in combinations(outside, 3):
        for pair in pairs.get(target ^ column[a] ^ column[b] ^ column[c], []):
            if not {a, b, c} & set(pair):
                options.append(tuple(sorted((a, b, c, *pair))))
    # the operator that looks most like three strings: the least sum of distances to the octagon
    centre = p.centres[p.code.weight8[BLOCK]]
    best = min(set(options), key=lambda qs: (round(sum(math.dist(p.xy[q], centre) for q in qs), 6), qs))
    assert len(inside) + len(best) == D and all(len({*inside, *best} & set(check)) % 2 == 0 for check in p.code.checks)
    return inside, list(best)


def draw_patch(ax, p: lattice.Patch, inside, outside) -> None:
    for check, cycle in enumerate(p.cycles):
        focus = check == p.code.weight8[BLOCK]
        ax.add_patch(Polygon([p.xy[q] for q in cycle], closed=True, fc="#FFF3C4" if focus else "white",
                             ec=ps.BLACK if focus else "#9A9A9A", lw=1.0 if focus else 0.5, joinstyle="round",
                             zorder=2 if focus else 1))
    for q, (x, y) in enumerate(p.xy):
        colour = ps.VERMILLION if q in inside else ps.BLUE if q in outside else "white"
        used = q in inside or q in outside
        ax.add_patch(Circle((x, y), 0.125 if used else 0.06, fc=colour, ec=ps.BLACK if used else "#9A9A9A", lw=0.5,
                            zorder=4 if used else 3))
    xs, ys = zip(*p.xy)
    ax.set_xlim(min(xs) - 0.16, max(xs) + 0.16)
    ax.set_ylim(min(ys) - 0.16, max(ys) + 0.16)
    ax.set_aspect("equal")
    ax.axis("off")


def draw_pattern(ax, x: float, y: float, pair, values, critical: bool) -> None:
    r = 0.135  # inches
    corner = {k: (x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a)))
              for k, a in lattice.LABEL_ANGLE.items()}
    around = sorted(corner, key=lambda k: lattice.LABEL_ANGLE[k])
    ax.add_patch(Polygon([corner[k] for k in around], closed=True, fc="#FFF3C4" if critical else "white",
                         ec=ps.BLACK if critical else "#9A9A9A", lw=0.6, zorder=1))
    for k, at in corner.items():
        colour = (ps.VERMILLION if critical else "#7A7A7A") if k in pair else "white"
        ax.add_patch(Circle(at, 0.036, fc=colour, ec=ps.BLACK if critical else "#7A7A7A", lw=0.4, zorder=2))
    for dx, value in zip((-0.075, 0.075), values):
        fails = critical and value < 4
        ax.text(x + dx, y - 0.27, rf"\textbf{{{value}}}" if fails and ps.USE_TEX else str(value), ha="center",
                va="center", fontsize=ps.FS_SMALL, color=ps.VERMILLION if fails else ps.BLACK)
    ax.plot([x, x], [y - 0.315, y - 0.225], color="#9A9A9A", lw=0.4)


def main() -> dict:
    ps.apply()
    lattice.verify()
    first = first_distance()
    valid9 = set(certdata.valid_list(9))
    rows = [(PLACEMENT, "".join(map(str, PI))), next(r for r in certdata.valid_list(7) if r not in valid9)]
    assert rows[0] in valid9
    values = [least_faults(row) for row in rows]
    for d, passes in ((7, (True, True)), (9, (True, False))):
        assert tuple(all(v[pair] >= 4 for pair in PAIRS if first[pair] and first[pair] <= d) for v in values) == passes
    assert first[SHOWN] == 9 and values[1][SHOWN] == 3
    p = lattice.patch(D)
    inside, outside = logical_through(p)

    fig = plt.figure(figsize=(ps.DBL, HEIGHT))
    left = fig.add_axes((0.008, 0.13, 0.4, 0.74))
    draw_patch(left, p, inside, outside)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_xlim(0, ps.DBL)
    ax.set_ylim(0, HEIGHT)
    ax.axis("off")
    ax.text(0.06, HEIGHT - 0.12, r"(a)\; a logical operator of weight 9", ha="left", va="center", fontsize=ps.FS_PANEL)
    x0, step = 3.42, 0.53
    ax.text(x0 - 0.28, HEIGHT - 0.12, r"(b)\; critical patterns", ha="left", va="center", fontsize=ps.FS_PANEL)
    groups = {d: [pair for pair in PAIRS if first[pair] == d] for d in (5, 7, 9)}
    others = [pair for pair in PAIRS if first[pair] is None]
    y = HEIGHT - 0.6
    for d in (5, 7, 9):
        ax.text(x0 - 0.18, y + 0.27, rf"$d\ge{d}$", ha="left", va="center", fontsize=ps.FS_SMALL)
        for i, pair in enumerate(groups[d]):
            draw_pattern(ax, x0 + step * i, y, pair, [v[pair] for v in values], True)
        y -= 0.66
    # key for the two numbers, in the free part of the last row
    key = x0 + step * 2.45
    ax.text(key, y + 0.84, "Numbers below a drawing:", ha="left", va="center", fontsize=ps.FS_SMALL)
    ax.text(key, y + 0.68, r"left: schedule of Eq.~(1), valid at $d=9$", ha="left", va="center", fontsize=ps.FS_SMALL)
    ax.text(key, y + 0.52, r"right: a schedule in $V_7\setminus V_9$", ha="left", va="center", fontsize=ps.FS_SMALL)
    y += 0.14
    ax.text(x0 - 0.28, y, r"(c)\; other sets of four qubits", ha="left", va="center", fontsize=ps.FS_PANEL)
    y -= 0.29
    for i, pair in enumerate(others):
        draw_pattern(ax, x0 + step * (i % 7), y - 0.505 * (i // 7), pair, [v[pair] for v in values], False)
    ps.save(fig, NAME)
    numbers = {"figure": NAME, "schedules": [{"placement": a, "pi": b} for a, b in rows],
               "operator": {"on_octagon": inside, "elsewhere": outside},
               "patterns": {"".join(map(str, pair)): {"critical_from_d": first[pair], "least_faults": [v[pair] for v in values]}
                            for pair in PAIRS},
               "other_patterns_below_four": [sum(v[pair] < 4 for pair in others) for v in values],
               "sources": ["twoflag/analysis/common.py", "certify/results/d7_valid.txt.gz",
                           "certify/results/d9_valid.txt.gz"]}
    ps.write_numbers(NAME, numbers)
    return numbers


if __name__ == "__main__":
    main()
