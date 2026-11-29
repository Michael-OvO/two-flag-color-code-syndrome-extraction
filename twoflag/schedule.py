"""Two-flag schedules for weight-8 checks, and the fixed weight-4 gadget.

Placement
    The time order of the 12 CNOTs of a weight-8 two-flag gadget, written as a
    12-character string over ``'D'`` (a data CNOT) and ``'1'``/``'2'`` (the two
    CNOTs of flag 1 / flag 2; the first occurrence is the flag's start CNOT,
    the second its end CNOT).  A placement is *admissible* if each flag window
    encloses at least one data CNOT.  Swapping the flag labels gives the same
    circuit up to renaming the flag qubits, so placements are taken modulo
    that swap: the *canonical* representative is the one whose first flag
    character is ``'1'``.  There are 954 canonical admissible placements.

    The canonical placement id is the index of the canonical string in the
    sorted (ASCII: ``'1' < '2' < 'D'``) list of all 954.  This id is stable:
    it depends only on the set, never on enumeration order.

Schedule
    A pair ``(pi, placement)`` where ``pi`` is a permutation of ``0..7``:
    the g-th data CNOT (in time) touches local index ``pi[g]`` of the block
    (local index i = ``support[i]`` in the listed order of the check).
    The same schedule is used on every weight-8 check.

Legacy 714 encoding
    The legacy C++ only searched 714 placements: a pair of gap intervals
    ``(s1,e1) < (s2,e2)`` (gap g = before data CNOT g, gap 8 = after the
    last) with in-gap order ``f1s, f1e, f2s, f2e`` (630 pairs) plus the 84
    "twisted" pairs ``((a,b),(b,c))`` with in-gap order ``f1s, f2s, f2e, f1e``
    at gap b.  ``config_index = pair * 40320 + lehmer_rank(pi)``.
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass
from functools import lru_cache
from math import factorial

N_DATA = 8
N_EVENTS = 12
N_PERMS = factorial(N_DATA)  # 40320

# Weight-4 single-flag gadget, in listed support order: d0 F d1 d2 F d3.
W4_EVENTS: tuple[tuple[str, int], ...] = (("d", 0), ("f", 0), ("d", 1), ("d", 2), ("f", 0), ("d", 3))


# ------------------------------------------------------------- placements
def swap_flags(seq: str) -> str:
    return seq.translate(str.maketrans("12", "21"))


def canonical(seq: str) -> str:
    """Canonical representative modulo flag-label swap (first flag is '1')."""
    for ch in seq:
        if ch in "12":
            return seq if ch == "1" else swap_flags(seq)
    raise ValueError(f"no flag events in {seq!r}")


def is_admissible(seq: str) -> bool:
    if len(seq) != N_EVENTS or seq.count("D") != N_DATA or seq.count("1") != 2 or seq.count("2") != 2:
        return False
    for f in "12":
        a = seq.index(f)
        b = seq.index(f, a + 1)
        if "D" not in seq[a:b]:
            return False
    return True


@lru_cache(maxsize=None)
def all_placements() -> tuple[str, ...]:
    """All 954 canonical admissible placements, sorted (index = canonical id)."""
    out = set()
    for pos in itertools.combinations(range(N_EVENTS), 4):
        for labels in set(itertools.permutations("1122")):
            s = ["D"] * N_EVENTS
            for p, lab in zip(pos, labels):
                s[p] = lab
            seq = "".join(s)
            if is_admissible(seq):
                out.add(canonical(seq))
    return tuple(sorted(out))


@lru_cache(maxsize=None)
def _placement_index() -> dict[str, int]:
    return {s: i for i, s in enumerate(all_placements())}


def placement_id(seq: str) -> int:
    """Canonical id of a placement (any flag labelling accepted)."""
    return _placement_index()[canonical(seq)]


def placement(pid: int) -> str:
    return all_placements()[pid]


def reverse_placement(seq: str) -> str:
    """Time reversal of the gadget (start and end CNOTs exchange roles)."""
    return canonical(seq[::-1])


def flag_gaps(seq: str) -> tuple[tuple[int, int], tuple[int, int]]:
    """(start gap, end gap) of flag 1 and flag 2; gap g = #data CNOTs before."""
    out = []
    for f in "12":
        a = seq.index(f)
        b = seq.index(f, a + 1)
        out.append((seq[:a].count("D"), seq[:b].count("D")))
    return out[0], out[1]


# ------------------------------------------------------------- permutations
def lehmer_rank(pi) -> int:
    """Lexicographic rank of a permutation of 0..len-1 (legacy perm index)."""
    pi = list(pi)
    m = len(pi)
    r = 0
    for i in range(m):
        smaller = sum(1 for j in range(i + 1, m) if pi[j] < pi[i])
        r += smaller * factorial(m - 1 - i)
    return r


def lehmer_unrank(idx: int, m: int = N_DATA) -> tuple[int, ...]:
    el = list(range(m))
    out = []
    for i in range(m - 1, -1, -1):
        k, idx = divmod(idx, factorial(i))
        out.append(el.pop(k))
    return tuple(out)


def compose(a, b) -> tuple[int, ...]:
    """(a o b)[g] = a[b[g]]."""
    return tuple(a[x] for x in b)


def inverse(a) -> tuple[int, ...]:
    out = [0] * len(a)
    for i, x in enumerate(a):
        out[x] = i
    return tuple(out)


# ------------------------------------------------------------- legacy 714
@lru_cache(maxsize=None)
def legacy_pairs() -> tuple[tuple[tuple[int, int], tuple[int, int], int], ...]:
    """The 714 legacy (flag1 gaps, flag2 gaps, twist) triples; twist = -1 if none."""
    singles = [(a, b) for a in range(9) for b in range(a + 1, 9)]
    std = [(singles[i], singles[j], -1) for i in range(36) for j in range(i + 1, 36)]
    inter = [((a, b), (b, c), b) for a in range(9) for b in range(a + 1, 9) for c in range(b + 1, 9)]
    return tuple(std + inter)


def legacy_sequence(pair: int) -> str:
    """Raw (non-canonicalised) event string of a legacy pair index."""
    f1, f2, twist = legacy_pairs()[pair]
    out = []
    for g in range(N_DATA + 1):
        if g == twist:
            order = ((f1[0], "1"), (f2[0], "2"), (f2[1], "2"), (f1[1], "1"))
        else:
            order = ((f1[0], "1"), (f1[1], "1"), (f2[0], "2"), (f2[1], "2"))
        out.extend(lab for gap, lab in order if gap == g)
        if g < N_DATA:
            out.append("D")
    return "".join(out)


@lru_cache(maxsize=None)
def legacy_to_canonical() -> tuple[int, ...]:
    """Map legacy pair index (0..713) -> canonical placement id."""
    return tuple(placement_id(legacy_sequence(p)) for p in range(len(legacy_pairs())))


@lru_cache(maxsize=None)
def canonical_to_legacy() -> dict[int, int]:
    m = {}
    for p, pid in enumerate(legacy_to_canonical()):
        if pid in m:
            raise AssertionError("legacy map is not injective")
        m[pid] = p
    return m


# ------------------------------------------------------------- schedules
@dataclass(frozen=True)
class Schedule:
    pi: tuple[int, ...]
    placement: str  # canonical placement string

    def __post_init__(self):
        if sorted(self.pi) != list(range(N_DATA)):
            raise ValueError(f"pi must be a permutation of 0..7, got {self.pi}")
        if not is_admissible(self.placement):
            raise ValueError(f"inadmissible placement {self.placement!r}")
        object.__setattr__(self, "pi", tuple(int(x) for x in self.pi))
        object.__setattr__(self, "placement", canonical(self.placement))

    @property
    def placement_id(self) -> int:
        return placement_id(self.placement)

    @property
    def legacy_index(self) -> int | None:
        pair = canonical_to_legacy().get(self.placement_id)
        return None if pair is None else pair * N_PERMS + lehmer_rank(self.pi)

    def events(self) -> tuple[tuple[str, int], ...]:
        """Time-ordered events: ('d', local index) or ('f', 0|1)."""
        return block_events(self.pi, self.placement)

    def reversed(self) -> "Schedule":
        return Schedule(self.pi[::-1], reverse_placement(self.placement))

    @classmethod
    def from_ids(cls, pid: int, pi) -> "Schedule":
        return cls(tuple(pi), placement(pid))

    @classmethod
    def from_legacy(cls, config_index: int) -> "Schedule":
        pair, perm = divmod(config_index, N_PERMS)
        return cls(lehmer_unrank(perm), legacy_sequence(pair))


def block_events(pi, seq: str) -> tuple[tuple[str, int], ...]:
    """Event list of a weight-8 gadget; ``seq`` may be any flag labelling."""
    ev = []
    g = 0
    for ch in seq:
        if ch == "D":
            ev.append(("d", pi[g]))
            g += 1
        else:
            ev.append(("f", int(ch) - 1))
    return tuple(ev)
