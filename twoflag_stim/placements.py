"""Flag placements of the two-flag weight-8 gadget, their ids and the legacy-714 encoding.

Derived here from the problem statement (no import of ``twoflag``), so that the id
convention used by the result files of the canonical verifier is checked, not assumed.

Token form
    A placement is a sequence of 12 tokens over {'d', 'f1s', 'f1e', 'f2s', 'f2e'}:
    8 data CNOTs and the two CNOTs of each flag (start, end), every flag window
    enclosing at least one data CNOT.  The two flags are interchangeable, so placements
    are taken modulo swapping the labels 1 <-> 2.  There are 954 of them.

Placement string (the id convention of ``twoflag/results/d*_valid.csv.gz``)
    The 12-character string with 'd' -> 'D', 'f1s'/'f1e' -> '1', 'f2s'/'f2e' -> '2'
    (start and end follow from the order).  The canonical string is the labelling whose
    first flag character is '1'; the placement id is the index of the canonical string
    in the ASCII-sorted list of all 954 canonical strings (ASCII: '1' < '2' < 'D').

Legacy-714 encoding
    The legacy verifier enumerates 714 (flag-1 gaps, flag-2 gaps, twist) triples and
    numbers schedules as ``config_index = triple_index * 8! + lehmer_rank(pi)``.  Gap g
    means "just before data CNOT g" (g = 8: after the last one).  Inside one gap the
    order is f1s, f1e, f2s, f2e, except at the twist gap of an intersecting pair, where
    it is f1s, f2s, f2e, f1e.
"""
from __future__ import annotations

import itertools
import math
from functools import lru_cache
from typing import Sequence

TOKENS = ("d", "f1s", "f1e", "f2s", "f2e")
N_DATA_CNOTS = 8
N_GAPS = N_DATA_CNOTS + 1          # positions between, before and after the data CNOTs
N_EVENTS = N_DATA_CNOTS + 4        # data CNOTs plus two CNOTs per flag
N_PERMUTATIONS = math.factorial(N_DATA_CNOTS)


# ------------------------------------------------------------------ tokens and strings
def parse_schedule(schedule: str | Sequence[str]) -> list[str]:
    """Split a gadget schedule into validated, lower-case tokens."""
    raw = schedule.split() if isinstance(schedule, str) else list(schedule)
    tokens = [t.strip().lower() for t in raw]
    for token in tokens:
        if token not in TOKENS:
            raise ValueError(f"bad token {token!r}")
    return tokens


def tokens_to_string(tokens: Sequence[str]) -> str:
    """Token list -> placement string over D, 1, 2 (flag labels kept as given)."""
    return "".join("D" if t == "d" else t[1] for t in tokens)


def string_to_tokens(string: str) -> list[str]:
    """Placement string over D, 1, 2 -> token list (first occurrence of a flag = start)."""
    tokens, started = [], set()
    for char in string:
        if char == "D":
            tokens.append("d")
        elif char in "12":
            tokens.append(f"f{char}{'e' if char in started else 's'}")
            started.add(char)
        else:
            raise ValueError(f"bad placement character {char!r}")
    return tokens


def canonical_string(string: str) -> str:
    """Relabel the flags so that the first flag character is '1'."""
    first_flag = next(c for c in string if c in "12")
    if first_flag == "1":
        return string
    return string.translate(str.maketrans("12", "21"))


# ------------------------------------------------------------------ the 954 placements
@lru_cache(maxsize=None)
def placement_strings() -> tuple[str, ...]:
    """ASCII-sorted canonical strings of all 954 admissible placements (index = id)."""
    strings = set()
    for flag_positions in itertools.combinations(range(N_EVENTS), 4):
        for labels in set(itertools.permutations("1122")):
            chars = ["D"] * N_EVENTS
            for position, label in zip(flag_positions, labels):
                chars[position] = label
            string = "".join(chars)
            if all("D" in string[string.index(flag): string.rindex(flag)] for flag in "12"):
                strings.add(canonical_string(string))
    return tuple(sorted(strings))


placement_codes = placement_strings  # alias, so that importers of the former name keep working


@lru_cache(maxsize=None)
def _id_of_string() -> dict[str, int]:
    return {string: i for i, string in enumerate(placement_strings())}


def placement_by_id(placement_id: int) -> str:
    """Placement id -> space-separated token string."""
    return " ".join(string_to_tokens(placement_strings()[placement_id]))


def placement_id(placement: str | Sequence[str]) -> int:
    """Token string (either flag labelling) -> placement id."""
    return _id_of_string()[canonical_string(tokens_to_string(parse_schedule(placement)))]


def all_placements() -> list[str]:
    """All 954 placements as token strings, ordered by id."""
    return [placement_by_id(i) for i in range(len(placement_strings()))]


def canonical_placement(placement: str | Sequence[str]) -> str:
    """Canonical token string (the first flag token belongs to flag 1)."""
    return " ".join(string_to_tokens(canonical_string(tokens_to_string(parse_schedule(placement)))))


# ------------------------------------------------------------------ permutations
def lehmer_unrank(rank: int, n: int = N_DATA_CNOTS) -> list[int]:
    """Lexicographic rank -> permutation of range(n)."""
    remaining, permutation = list(range(n)), []
    for i in range(n - 1, -1, -1):
        k, rank = divmod(rank, math.factorial(i))
        permutation.append(remaining.pop(k))
    return permutation


def lehmer_rank(permutation: Sequence[int]) -> int:
    """Permutation -> lexicographic rank among the permutations of its elements."""
    remaining, rank = sorted(permutation), 0
    for i, x in enumerate(permutation):
        k = remaining.index(x)
        rank += k * math.factorial(len(permutation) - 1 - i)
        remaining.pop(k)
    return rank


def pi_from_string(digits: str) -> list[int]:
    """'03152476' -> [0, 3, 1, 5, 2, 4, 7, 6] (the i-th data CNOT hits support[pi[i]])."""
    pi = [int(c) for c in digits]
    if sorted(pi) != list(range(len(pi))):
        raise ValueError(f"not a permutation: {digits!r}")
    return pi


# ------------------------------------------------------------------ legacy-714 encoding
def legacy714_placement(flag1_gaps: Sequence[int], flag2_gaps: Sequence[int], twist: int) -> str:
    """Legacy (gaps, twist) triple -> token string (see the module docstring)."""
    (start1, end1), (start2, end2) = flag1_gaps, flag2_gaps
    tokens = []
    for gap in range(N_GAPS):
        if gap == twist:
            in_gap_order = [(start1, "f1s"), (start2, "f2s"), (end2, "f2e"), (end1, "f1e")]
        else:
            in_gap_order = [(start1, "f1s"), (end1, "f1e"), (start2, "f2s"), (end2, "f2e")]
        tokens += [token for token_gap, token in in_gap_order if token_gap == gap]
        if gap < N_DATA_CNOTS:
            tokens.append("d")
    return " ".join(tokens)


@lru_cache(maxsize=None)
def legacy714_triples() -> tuple[tuple[tuple[int, int], tuple[int, int], int], ...]:
    """The 714 legacy (flag-1 gaps, flag-2 gaps, twist) triples in legacy order.

    First the 630 unordered pairs of distinct gap pairs with no twist (twist = -1), then
    the 84 intersecting pairs (a, b), (b, c) twisted at the shared gap b.
    """
    gap_pairs = [(a, b) for a in range(N_GAPS) for b in range(a + 1, N_GAPS)]
    untwisted = [(first, second, -1) for first, second in itertools.combinations(gap_pairs, 2)]
    twisted = [((a, b), (b, c), b)
               for a in range(N_GAPS) for b in range(a + 1, N_GAPS) for c in range(b + 1, N_GAPS)]
    return tuple(untwisted + twisted)


def legacy714_config(config_index: int) -> tuple[list[int], str]:
    """Legacy config index -> (pi, token string)."""
    triple_index, pi_rank = divmod(config_index, N_PERMUTATIONS)
    return lehmer_unrank(pi_rank), legacy714_placement(*legacy714_triples()[triple_index])


@lru_cache(maxsize=None)
def legacy714_placement_ids() -> tuple[int, ...]:
    """Placement id of each legacy triple (injective onto 714 of the 954 ids)."""
    return tuple(placement_id(legacy714_placement(*triple)) for triple in legacy714_triples())
