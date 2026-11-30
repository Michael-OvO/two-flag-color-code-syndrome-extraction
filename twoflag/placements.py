"""Flag placements of the weight-8 two-flag gadget.

A *placement* is the time order of the gadget's 12 CNOTs, written as a
12-character string over ``'D'`` (a data CNOT) and ``'1'`` / ``'2'`` (a CNOT
of flag 1 / flag 2; the first occurrence opens the flag's window, the second
closes it).  A placement is *admissible* if each flag window encloses at
least one data CNOT.

Swapping the labels ``'1'`` and ``'2'`` only renames the two flag qubits, so
placements are counted modulo that swap.  The *canonical* string of a
placement is the one whose first flag character is ``'1'``.  There are 954
canonical admissible placements.

The *placement id* is the index of the canonical string in the sorted list of
all 954 (ASCII order, ``'1' < '2' < 'D'``).  It depends only on the set of
placements, not on how they are enumerated.
"""
from __future__ import annotations

import itertools
from functools import lru_cache

N_DATA = 8  # data CNOTs of a weight-8 gadget
N_EVENTS = 12  # all its CNOTs: the data CNOTs plus two per flag

_SWAP_FLAG_LABELS = str.maketrans("12", "21")


def swap_flags(placement: str) -> str:
    """The same gadget with the two flag qubits renamed."""
    return placement.translate(_SWAP_FLAG_LABELS)


def canonical(placement: str) -> str:
    """The labelling of ``placement`` whose first flag character is ``'1'``."""
    for ch in placement:
        if ch in "12":
            return placement if ch == "1" else swap_flags(placement)
    raise ValueError(f"no flag events in {placement!r}")


def _flag_windows(placement: str) -> tuple[tuple[int, int], tuple[int, int]]:
    """String positions (first CNOT, second CNOT) of flag 1 and of flag 2."""
    windows = []
    for flag in "12":
        first = placement.index(flag)
        windows.append((first, placement.index(flag, first + 1)))
    return windows[0], windows[1]


def is_admissible(placement: str) -> bool:
    """Eight data CNOTs, two CNOTs per flag, and a data CNOT inside each flag window."""
    counts = (len(placement), placement.count("D"), placement.count("1"), placement.count("2"))
    if counts != (N_EVENTS, N_DATA, 2, 2):
        return False
    return all("D" in placement[first:second] for first, second in _flag_windows(placement))


@lru_cache(maxsize=None)
def all_placements() -> tuple[str, ...]:
    """The 954 canonical admissible placements, sorted; the index is the placement id."""
    found = set()
    for flag_positions in itertools.combinations(range(N_EVENTS), 4):
        for labels in set(itertools.permutations("1122")):
            events = ["D"] * N_EVENTS
            for position, label in zip(flag_positions, labels):
                events[position] = label
            placement = "".join(events)
            if is_admissible(placement):
                found.add(canonical(placement))
    return tuple(sorted(found))


@lru_cache(maxsize=None)
def _placement_ids() -> dict[str, int]:
    return {placement: i for i, placement in enumerate(all_placements())}


def placement_id(placement: str) -> int:
    """Id of a placement; either flag labelling is accepted."""
    return _placement_ids()[canonical(placement)]


def placement_string(placement_id: int) -> str:
    """Canonical string of a placement id."""
    return all_placements()[placement_id]


def reverse_placement(placement: str) -> str:
    """The gadget run backwards in time (each flag's two CNOTs exchange roles), canonical."""
    return canonical(placement[::-1])


def flag_gaps(placement: str) -> tuple[tuple[int, int], tuple[int, int]]:
    """``(gap of the first CNOT, gap of the second CNOT)`` of flag 1 and of flag 2.

    Gap g is the slot after g data CNOTs: gap 0 lies before the first data
    CNOT, gap 8 after the last.
    """
    gaps = [(placement[:first].count("D"), placement[:second].count("D"))
            for first, second in _flag_windows(placement)]
    return gaps[0], gaps[1]
