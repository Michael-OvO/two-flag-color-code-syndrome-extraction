"""Data-CNOT orders: permutations of the 8 local indices of a weight-8 check.

A data order ``pi`` is a tuple: the g-th data CNOT (in time) touches local
index ``pi[g]``.  Its *rank* is its position in the lexicographic list of all
8! orders.  The C++ generator and the legacy714 config index use the same
rank.
"""
from __future__ import annotations

from math import factorial

from .placements import N_DATA

N_PERMS = factorial(N_DATA)  # 40320
IDENTITY = tuple(range(N_DATA))


def lehmer_rank(pi) -> int:
    """Lexicographic rank of a permutation of ``0..len(pi)-1``."""
    pi = list(pi)
    m = len(pi)
    rank = 0
    for i in range(m):
        smaller_later = sum(1 for j in range(i + 1, m) if pi[j] < pi[i])
        rank += smaller_later * factorial(m - 1 - i)
    return rank


def lehmer_unrank(rank: int, m: int = N_DATA) -> tuple[int, ...]:
    """The permutation of ``0..m-1`` with the given lexicographic rank."""
    unused = list(range(m))
    pi = []
    for i in range(m - 1, -1, -1):
        digit, rank = divmod(rank, factorial(i))
        pi.append(unused.pop(digit))
    return tuple(pi)


def compose(a, b) -> tuple[int, ...]:
    """``(a o b)[g] = a[b[g]]``."""
    return tuple(a[x] for x in b)
