"""Two-flag schedules and the gadget event lists they define.

A *schedule* is a pair ``(pi, placement)`` that is used on every weight-8
check.  The placement (:mod:`twoflag.placements`) fixes where the four flag
CNOTs sit among the eight data CNOTs.  The data order ``pi``
(:mod:`twoflag.permutations`) fixes which qubit each data CNOT touches: the
g-th data CNOT in time acts on local index ``pi[g]``, where local index i of
a check is ``support[i]`` in the listed order of its support.

A gadget is described by its time-ordered *events*: ``('d', local index)``
for a data CNOT and ``('f', flag index)`` for a flag CNOT.  Weight-4 checks
always use the fixed single-flag gadget ``W4_EVENTS``.

The names of :mod:`twoflag.placements`, :mod:`twoflag.permutations` and
:mod:`twoflag.legacy714` are importable from here as well.
"""
from __future__ import annotations

from dataclasses import dataclass

from .legacy714 import canonical_to_legacy, legacy_pairs, legacy_sequence, legacy_to_canonical
from .permutations import N_PERMS, compose, lehmer_rank, lehmer_unrank
from .placements import (N_DATA, N_EVENTS, all_placements, canonical, flag_gaps, is_admissible, placement_id,
                         placement_string, reverse_placement, swap_flags)

__all__ = [
    "Schedule", "W4_EVENTS", "block_events",
    # twoflag.placements
    "N_DATA", "N_EVENTS", "all_placements", "canonical", "flag_gaps", "is_admissible", "placement_id",
    "placement_string", "reverse_placement", "swap_flags",
    # twoflag.permutations
    "N_PERMS", "compose", "lehmer_rank", "lehmer_unrank",
    # twoflag.legacy714
    "canonical_to_legacy", "legacy_pairs", "legacy_sequence", "legacy_to_canonical",
]

Event = tuple[str, int]

# Weight-4 single-flag gadget on local indices 0..3: d0 F d1 d2 F d3.
W4_EVENTS: tuple[Event, ...] = (("d", 0), ("f", 0), ("d", 1), ("d", 2), ("f", 0), ("d", 3))


def block_events(pi, placement: str) -> tuple[Event, ...]:
    """Events of a weight-8 gadget; flag ``'1'`` / ``'2'`` of the string is flag index 0 / 1.

    The placement is used as written (it is not canonicalised).
    """
    events = []
    data_cnots_done = 0
    for ch in placement:
        if ch == "D":
            events.append(("d", pi[data_cnots_done]))
            data_cnots_done += 1
        else:
            events.append(("f", int(ch) - 1))
    return tuple(events)


@dataclass(frozen=True)
class Schedule:
    """A data order and a placement; the placement is stored in canonical form."""

    pi: tuple[int, ...]
    placement: str

    def __post_init__(self):
        if sorted(self.pi) != list(range(N_DATA)):
            raise ValueError(f"pi must be a permutation of 0..7, got {self.pi}")
        if not is_admissible(self.placement):
            raise ValueError(f"inadmissible placement {self.placement!r}")
        object.__setattr__(self, "pi", tuple(int(x) for x in self.pi))
        object.__setattr__(self, "placement", canonical(self.placement))

    @classmethod
    def from_ids(cls, placement_id: int, pi) -> "Schedule":
        return cls(tuple(pi), placement_string(placement_id))

    @classmethod
    def from_legacy714(cls, config_index: int) -> "Schedule":
        pair, rank = divmod(config_index, N_PERMS)
        return cls(lehmer_unrank(rank), legacy_sequence(pair))

    @property
    def placement_id(self) -> int:
        return placement_id(self.placement)

    @property
    def legacy714_index(self) -> int | None:
        """Config index in the legacy714 encoding, or None for the 240 placements it lacks."""
        pair = canonical_to_legacy().get(self.placement_id)
        return None if pair is None else pair * N_PERMS + lehmer_rank(self.pi)

    def events(self) -> tuple[Event, ...]:
        return block_events(self.pi, self.placement)

    def reversed(self) -> "Schedule":
        """The same gadget run backwards in time."""
        return Schedule(self.pi[::-1], reverse_placement(self.placement))
