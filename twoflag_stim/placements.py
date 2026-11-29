"""Flag placements of the two-flag weight-8 gadget, their ids and the legacy encoding.

Re-derived here from the problem statement (no import of ``twoflag``), so that the
id convention used by the result files of the canonical verifier is checked, not
assumed.

Token form
    A placement is a sequence of 12 tokens over {'d', 'f1s', 'f1e', 'f2s', 'f2e'}:
    8 data CNOTs and the two CNOTs of each flag, every flag window enclosing at least
    one data CNOT.  The two flags are interchangeable, so placements are taken modulo
    swapping the labels 1 <-> 2.  There are 954 of them.

12-character code (the id convention of ``twoflag/results/d*_valid.csv.gz``)
    'd' -> 'D', 'f1s'/'f1e' -> '1', 'f2s'/'f2e' -> '2' (start/end follow from the
    order).  The canonical code is the labelling whose first flag character is '1';
    the placement id is the index of the canonical code in the ASCII-sorted list of
    all 954 canonical codes (ASCII: '1' < '2' < 'D').

Legacy encoding
    The legacy verifier enumerates 714 (flag-1 gaps, flag-2 gaps, twist) triples and
    numbers schedules as ``config_index = pair_index * 8! + lehmer_rank(pi)``.  Gap g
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
_ALIAS = {"fs": "f1s", "fe": "f1e"}


def parse_schedule(s: str | Sequence[str]) -> list[str]:
    """Split a schedule string into validated, lower-case tokens."""
    toks = s.split() if isinstance(s, str) else list(s)
    out = []
    for t in toks:
        t = _ALIAS.get(t.strip().lower(), t.strip().lower())
        if t not in TOKENS:
            raise ValueError(f"bad token {t!r}")
        out.append(t)
    return out


def tokens_to_code(toks: Sequence[str]) -> str:
    """Token list -> 12-character string over D,1,2 (labels kept as given)."""
    return "".join("D" if t == "d" else t[1] for t in toks)


def code_to_tokens(code: str) -> list[str]:
    """12-character string over D,1,2 -> token list (first occurrence = start)."""
    out, seen = [], set()
    for c in code:
        if c == "D":
            out.append("d")
        elif c in "12":
            out.append(f"f{c}{'e' if c in seen else 's'}")
            seen.add(c)
        else:
            raise ValueError(f"bad placement character {c!r}")
    return out


def canonical_code(code: str) -> str:
    """Relabel flags so that the first flag character is '1'."""
    first = next(c for c in code if c in "12")
    if first == "1":
        return code
    return code.translate(str.maketrans("12", "21"))


@lru_cache(maxsize=None)
def placement_codes() -> tuple[str, ...]:
    """ASCII-sorted canonical codes of all 954 admissible placements (index = id)."""
    out = set()
    for pos in itertools.combinations(range(12), 4):
        for labels in set(itertools.permutations("1122")):
            s = ["D"] * 12
            for p, l in zip(pos, labels):
                s[p] = l
            code = "".join(s)
            if all("D" in code[code.index(f): code.rindex(f)] for f in "12"):
                out.add(canonical_code(code))
    return tuple(sorted(out))


@lru_cache(maxsize=None)
def _code_index() -> dict[str, int]:
    return {c: i for i, c in enumerate(placement_codes())}


def placement_by_id(pid: int) -> str:
    """Placement id -> space-separated token string."""
    return " ".join(code_to_tokens(placement_codes()[pid]))


def placement_id(placement: str | Sequence[str]) -> int:
    """Token string (either flag labelling) -> placement id."""
    return _code_index()[canonical_code(tokens_to_code(parse_schedule(placement)))]


def all_placements() -> list[str]:
    """All 954 placements as token strings, ordered by id."""
    return [placement_by_id(i) for i in range(len(placement_codes()))]


def canonical_placement(s: str | Sequence[str]) -> str:
    """Canonical token string (first flag token belongs to flag 1)."""
    return " ".join(code_to_tokens(canonical_code(tokens_to_code(parse_schedule(s)))))


# ------------------------------------------------------------------ legacy encoding
def legacy_placement(f1: Sequence[int], f2: Sequence[int], twist: int) -> str:
    """Legacy (gap) encoding -> token string (see module docstring)."""
    out = []
    for g in range(9):
        if g == twist:
            seq = [(f1[0], "f1s"), (f2[0], "f2s"), (f2[1], "f2e"), (f1[1], "f1e")]
        else:
            seq = [(f1[0], "f1s"), (f1[1], "f1e"), (f2[0], "f2s"), (f2[1], "f2e")]
        out += [tok for gg, tok in seq if gg == g]
        if g < 8:
            out.append("d")
    return " ".join(out)


@lru_cache(maxsize=None)
def legacy_pairs() -> tuple[tuple[tuple[int, int], tuple[int, int], int], ...]:
    """The 714 legacy (f1 gaps, f2 gaps, twist) triples in legacy order."""
    singles = [(a, b) for a in range(9) for b in range(a + 1, 9)]
    std = [(singles[i], singles[j], -1) for i in range(36) for j in range(i + 1, 36)]
    inter = [((a, b), (b, c), b) for a in range(9) for b in range(a + 1, 9) for c in range(b + 1, 9)]
    return tuple(std + inter)


def lehmer_unrank(r: int, n: int = 8) -> list[int]:
    """Lexicographic rank -> permutation of range(n)."""
    el, out = list(range(n)), []
    for i in range(n - 1, -1, -1):
        k, r = divmod(r, math.factorial(i))
        out.append(el.pop(k))
    return out


def lehmer_rank(pi: Sequence[int]) -> int:
    el, r = sorted(pi), 0
    for i, x in enumerate(pi):
        k = el.index(x)
        r += k * math.factorial(len(pi) - 1 - i)
        el.pop(k)
    return r


def legacy_config(idx: int) -> tuple[list[int], str]:
    """Legacy config index -> (pi, token string)."""
    f1, f2, tw = legacy_pairs()[idx // 40320]
    return lehmer_unrank(idx % 40320), legacy_placement(f1, f2, tw)


@lru_cache(maxsize=None)
def legacy_pair_to_id() -> tuple[int, ...]:
    """Placement id of each legacy pair index (injective onto 714 of the 954 ids)."""
    return tuple(placement_id(legacy_placement(*p)) for p in legacy_pairs())


def pi_from_string(s: str) -> list[int]:
    """'03152476' -> [0, 3, 1, 5, 2, 4, 7, 6] (the i-th data CNOT hits support[pi[i]])."""
    pi = [int(c) for c in s]
    if sorted(pi) != list(range(len(pi))):
        raise ValueError(f"not a permutation: {s!r}")
    return pi
