"""F3: the fault-column model.

(a) An X fault on the syndrome ancilla of an octagon before event p spreads
through the CNOTs of the events p, p + 1, ...: to the data qubits touched by
them and to every flag whose second CNOT is among them.  (b) A set of faults
is bad if its columns (logical parity, syndrome, flags) add up to (1, 0, 0);
the panel shows a bad set of exactly d = 5 faults for the d = 5 code that
contains the fault of (a).

Schedule: the certified example of F2.  The columns are those of
``twoflag.columns.build_columns``; the script checks that the fault of (a)
plus the flag flip is a cheapest way to make its data error (toll table of
``twoflag.tables``), finds the completing data faults with
``twoflag.analysis.common.min_weight_data_error`` and verifies the sum by XOR
of the packed keys.
"""
from __future__ import annotations

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

import gadgetdraw as gd
import pubstyle as ps
from fig02_gadget import PI, PLACEMENT, certified_membership
from twoflag.analysis import common
from twoflag.codes import get_code
from twoflag.columns import build_columns, gadget_location_columns
from twoflag.schedule import Schedule

NAME = "fig03_columns"
D = 5
FAULT_EVENT = 7
DX, DY = 13.0, 11.5
HEIGHT = 3.62


def bad_set(schedule: Schedule, d: int, p: int) -> dict:
    """The fault before event ``p`` of the first octagon, the flag flips that silence it, and completing data faults."""
    code = get_code(d)
    row = code.weight8[0]
    local_data, local_flags = gadget_location_columns(schedule.events())[p]
    toll = common.schedule_toll_table(schedule).astype(int)
    danger = common.danger_profile(d, 0).astype(int)
    n_flag_flips = bin(local_flags).count("1")
    assert toll[local_data] == 1 + n_flag_flips, "the single fault plus flag flips is not a cheapest realisation"
    error = code.embed(row, local_data)
    data = common.min_weight_data_error(d, code.syndrome(error), parity=(error.bit_count() + 1) % 2,
                                        max_weight=int(danger[local_data]))
    assert data is not None and len(data) == danger[local_data]
    labels = [f"g{row}.{p}"] + [f"f{row}.{k}" for k in range(2) if local_flags >> k & 1] + [f"q{q}" for q in data]
    columns = build_columns(code, schedule)
    index = {label: i for i, label in enumerate(columns.labels)}
    keys = columns.keys()
    total = 0
    for label in labels:
        total ^= int(keys[index[label]])
    assert total == 1, "the fault set is not bad: its columns do not sum to (1, 0, 0)"
    assert len(labels) == toll[local_data] + danger[local_data]
    # no smaller bad set exists for a valid schedule; here the set has exactly d faults
    assert len(labels) == d
    rows = [{"label": label, "parity": columns.parity[index[label]], "syndrome": columns.syndrome[index[label]],
             "flags": columns.flags[index[label]]} for label in labels]
    return {"code": code, "row": row, "local_data": local_data, "local_flags": local_flags, "rows": rows,
            "toll": int(toll[local_data]), "danger": int(danger[local_data]),
            "hook_qubits": [q for q in code.checks[row] if error >> q & 1], "data_faults": list(data)}


def row_name(label: str, code) -> str:
    """The printed name of a fault: ``g7.7`` is the ancilla fault, ``f7.1`` flag 2, ``q9`` data qubit 9."""
    if label.startswith("q"):
        return f"qubit {label[1:]}"
    row, index = label[1:].split(".")
    assert int(row) == code.r - 1, "the only octagon of the d = 5 code is its last check"
    return "ancilla" if label[0] == "g" else f"flag {int(index) + 1}"


def draw_matrix(ax, result: dict, x0: float, y_top: float, cell: float = 9.4) -> None:
    code = result["code"]
    r, n_flags = code.r, code.n_flags
    flag_names = [str(row) for row in code.weight4] + ["$f_1$", "$f_2$"]
    flag_colours = [ps.BLACK] * len(code.weight4) + list(ps.FLAG_COLORS)
    group_gap = 5.0
    x_parity = x0
    x_syndrome = x0 + cell + group_gap
    x_flags = x_syndrome + r * cell + group_gap
    xs = [x_parity] + [x_syndrome + i * cell for i in range(r)] + [x_flags + i * cell for i in range(n_flags)]
    # headers
    y_head = y_top
    ax.text(x_parity + cell / 2, y_head + 9.5, r"$\ell$", ha="center", va="bottom", fontsize=ps.FS)
    ax.text(x_syndrome + r * cell / 2, y_head + 9.5, "violated checks $s$", ha="center", va="bottom", fontsize=ps.FS_SMALL)
    ax.text(x_flags + n_flags * cell / 2, y_head + 9.5, "raised flags $f$", ha="center", va="bottom",
            fontsize=ps.FS_SMALL)
    for i in range(r):
        ax.text(x_syndrome + (i + 0.5) * cell, y_head + 1.5, str(i), ha="center", va="bottom", fontsize=ps.FS_TINY)
    for i in range(n_flags):
        ax.text(x_flags + (i + 0.5) * cell, y_head + 1.5, flag_names[i], ha="center", va="bottom",
                fontsize=ps.FS_TINY, color=flag_colours[i])
    rows = list(result["rows"])
    total = {"label": "sum", "parity": 0, "syndrome": 0, "flags": 0}
    for entry in rows:
        for key in ("parity", "syndrome", "flags"):
            total[key] ^= entry[key]
    y = y_head - cell
    for k, entry in enumerate(rows + [total]):
        is_sum = entry["label"] == "sum"
        if is_sum:
            y -= 3.5
            ax.plot([x0 - 30, xs[-1] + cell], [y + cell + 1.75, y + cell + 1.75], color=ps.BLACK, lw=0.5)
        bits = [entry["parity"]] + [entry["syndrome"] >> i & 1 for i in range(r)] + \
               [entry["flags"] >> i & 1 for i in range(n_flags)]
        for x, bit in zip(xs, bits):
            ax.add_patch(Rectangle((x + 0.6, y + 0.6), cell - 1.2, cell - 1.2, lw=0.4, ec="#909090",
                                   fc="#303030" if bit else "white"))
        text = r"$\sum$" if is_sum else row_name(entry["label"], code)
        ax.text(x0 - 4, y + cell / 2, text, ha="right", va="center", fontsize=ps.FS_SMALL)
        y -= cell
    result["sum"] = total


def main() -> dict:
    ps.apply()
    schedule = Schedule(PI, PLACEMENT)
    assert all(certified_membership(PI, PLACEMENT).values())
    result = bad_set(schedule, D, FAULT_EVENT)
    events = schedule.events()
    fig = plt.figure(figsize=(ps.COL, HEIGHT))
    ax = gd.pt_axes(fig, 0.0, 0.0, ps.COL, HEIGHT)
    top = HEIGHT * 72
    # ---------------------------------------------------------------- (a)
    ax.text(1, top - 1, "(a)", ha="left", va="top", fontsize=ps.FS_PANEL)
    x0 = 56.0
    g = gd.draw_gadget(ax, events, data_rows=range(8), x0=x0, y_top=top - 27, dx=DX, dy=DY, fontsize=ps.FS_SMALL,
                       highlight_from=FAULT_EVENT, ancilla_name="ancilla", meas_fontsize=ps.FS_TINY)
    gd.fault_marker(ax, 0.5 * (g.x_event[FAULT_EVENT - 1] + g.x_event[FAULT_EVENT]), g.y_anc)
    x_out = g.x_wire[1] + 20.5
    hit = [index for kind, index in events[FAULT_EVENT:] if kind == "d"]
    assert sum(1 << i for i in hit) == result["local_data"]
    for label in hit:
        ax.text(x_out, g.y_data[label], "$X$", ha="center", va="center", fontsize=ps.FS_SMALL, color=ps.VERMILLION)
    for k in range(2):
        raised = result["local_flags"] >> k & 1
        ax.text(x_out, g.y_flag[k], str(raised), ha="center", va="center", fontsize=ps.FS_SMALL,
                color=ps.FLAG_COLORS[k])
    y_events = g.y_data[7] - 11
    for p, x in enumerate(g.x_event):
        ax.text(x, y_events, str(p), ha="center", va="center", fontsize=ps.FS_TINY)
    ax.text(x0 - 0.8 * DX, y_events, "position $k$", ha="right", va="center", fontsize=ps.FS_TINY)
    # ---------------------------------------------------------------- (b)
    y_b = y_events - 12
    ax.text(1, y_b, "(b)", ha="left", va="top", fontsize=ps.FS_PANEL)
    draw_matrix(ax, result, x0=36.0, y_top=y_b - 30)
    total = result["sum"]
    assert (total["parity"], total["syndrome"], total["flags"]) == (1, 0, 0)
    ps.save(fig, NAME)
    numbers = {
        "figure": NAME, "pi": list(PI), "placement": PLACEMENT, "distance": D, "fault_event": FAULT_EVENT,
        "data_error_local_labels": hit, "data_error_qubits": result["hook_qubits"],
        "flags_raised": [result["local_flags"] >> k & 1 for k in range(2)],
        "toll_of_the_data_error": result["toll"], "completing_data_faults": result["data_faults"],
        "bad_set": [row["label"] for row in result["rows"]], "bad_set_size": len(result["rows"]),
        "column_sum": [total["parity"], total["syndrome"], total["flags"]],
        "sources": ["twoflag/columns.py", "twoflag/tables.py", "twoflag/analysis/common.py", "twoflag/codes.py"],
    }
    ps.write_numbers(NAME, numbers)
    return numbers


if __name__ == "__main__":
    main()
