"""Event strings of the weight-8 gadget (Definition: placements and schedules).

A two-flag gadget is a 12-character string over 'D', '1', '2': a data CNOT,
a CNOT to flag 1, a CNOT to flag 2, in time order, each flag coupled exactly
twice.  The *window* of a flag is the stretch between its two events; a
string is *admissible* if every window contains a data CNOT.  Exchanging the
flag labels gives the same gadget, so the placement space is the set of
canonical strings (first flag event labelled '1'): 954 placements.

Single-flag strings use the letter 'F' (10 characters); the bare gadget is
'DDDDDDDD'.
"""
from __future__ import annotations

import itertools
from functools import lru_cache

N_EVENTS = 12           # 8 data CNOTs + 2 flags x 2 CNOTs
N_GAPS = 9              # positions for a flag event relative to the 8 data CNOTs: before, between, after


@lru_cache(maxsize=None)
def labelled_strings() -> tuple[str, ...]:
    """All 2970 event strings with eight 'D', two '1' and two '2'."""
    out = []
    flag_orders = sorted(set(itertools.permutations("1122")))
    for positions in itertools.combinations(range(N_EVENTS), 4):
        for labels in flag_orders:
            events = ["D"] * N_EVENTS
            for position, label in zip(positions, labels):
                events[position] = label
            out.append("".join(events))
    return tuple(out)


def single_flag_strings() -> list[str]:
    """All 45 event strings with eight 'D' and two 'F'."""
    return ["".join("F" if i in pair else "D" for i in range(10)) for pair in itertools.combinations(range(10), 2)]


def flag_chars(seq: str) -> list[str]:
    return sorted(set(seq) - {"D"})


def window(seq: str, flag: str) -> tuple[int, int]:
    """Positions of the two events of ``flag``."""
    first = seq.index(flag)
    return first, seq.index(flag, first + 1)


def window_has_data(seq: str, flag: str) -> bool:
    first, second = window(seq, flag)
    return "D" in seq[first:second]


def admissible(seq: str) -> bool:
    return all(window_has_data(seq, flag) for flag in flag_chars(seq))


def swap_flags(seq: str) -> str:
    return seq.translate(str.maketrans("12", "21"))


def canonical(seq: str) -> str:
    """The representative of {seq, swap_flags(seq)} whose first flag event is '1'."""
    for ch in seq:
        if ch in "12":
            return seq if ch == "1" else swap_flags(seq)
    return seq


@lru_cache(maxsize=None)
def canonical_placements() -> tuple[str, ...]:
    """The 954 canonical admissible placements, ASCII-sorted; the index is the placement id."""
    return tuple(sorted({canonical(s) for s in labelled_strings() if admissible(s)}))


def delete_flag(seq: str, flag: str) -> str:
    return seq.replace(flag, "")


def reverse_string(seq: str) -> str:
    return seq[::-1]


# ---------------------------------------------------------------- the legacy 714 placements
@lru_cache(maxsize=None)
def legacy_pairs():
    """The 714 legacy placements as (gaps of flag 1, gaps of flag 2, twist gap or -1).

    Gap g is the position just before data CNOT g (g = 8: after the last one).
    630 pairs of distinct gap pairs, and 84 chained pairs (a, b), (b, c) with
    a twist at the shared gap b (Definition legacy)."""
    gap_pairs = list(itertools.combinations(range(N_GAPS), 2))
    standard = [(first, second, -1) for first, second in itertools.combinations(gap_pairs, 2)]
    chained = [((a, b), (b, c), b) for a, b, c in itertools.combinations(range(N_GAPS), 3)]
    return tuple(standard + chained)


def legacy_sequence(pair: int) -> str:
    """Event string of a legacy placement: the flag events of gap g precede data CNOT g.

    Inside a gap the order is start 1, end 1, start 2, end 2, except at the
    twist gap, where it is start 1, start 2, end 2, end 1."""
    flag1, flag2, twist = legacy_pairs()[pair]
    out = []
    for gap in range(N_GAPS):
        if gap == twist:
            order = ((flag1[0], "1"), (flag2[0], "2"), (flag2[1], "2"), (flag1[1], "1"))
        else:
            order = ((flag1[0], "1"), (flag1[1], "1"), (flag2[0], "2"), (flag2[1], "2"))
        out.extend(label for event_gap, label in order if event_gap == gap)
        if gap < N_GAPS - 1:
            out.append("D")
    return "".join(out)
