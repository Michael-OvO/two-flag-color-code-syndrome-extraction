"""Exact distance verdicts through the reduction to local toll tables.

A *bad set* is a set of fault columns (:mod:`twoflag.columns`) whose XOR has
zero syndrome, zero flags and odd data parity, i.e. an undetected logical
error.  A schedule S preserves distance d iff no bad set of fewer than d
columns exists.

Let the blocks b = 1..B be the weight-8 checks, all running S, with local
toll table ``kappa_S`` and fixed-part table ``M_d`` (:mod:`twoflag.tables`).
The minimum size of a bad set is

    w*(S) = min over (E_1..E_B) in (F_2^8)^B of
            sum_b kappa_S(E_b) + M_d( sum_b H e_b(E_b), 1 + sum_b |E_b| mod 2 ),

because the flags of each gadget are private to it: a bad set splits into the
location and flag columns of each block, which realise a local pattern E_b at
cost kappa_S(E_b), and the fixed columns, which must supply the remaining
syndrome and parity at cost M_d.

The minimum is evaluated as a min-plus dynamic programme over the blocks.  A
state is the key of ``sum_b (H e_b(E_b), |E_b|)`` over the blocks processed so
far, with the cheapest sum of tolls that reaches it.  Three facts keep it
small:

* all costs may be capped at d, since only ``w*(S) >= d`` is asked;
* a pattern with ``kappa_S(E) >= M_d(key of E)`` is *dominated*: replacing
  it by E = 0 and a cheapest fixed realisation never costs more;
* the verdict depends on S only through its capped table ``kappa_S``.

Statements and proofs: ``report/proof/03_reduction.tex`` (Theorem T1 and the
capping, dominance and per-key evaluation lemmas).  ``certify/`` re-checks
the resulting counts without this module.
"""
from __future__ import annotations

import numpy as np

from .codes import ColorCode, get_code
from .schedule import Schedule
from .tables import N_PATTERNS, block_keys, fixed_cost_table, schedule_kappa

# State key of the logical class: zero syndrome, odd parity.
LOGICAL_KEY = 1


class Verifier:
    """Minimum bad-set weights for one code, capped at ``d`` (default: the code distance)."""

    def __init__(self, code: ColorCode, d: int | None = None):
        self.code = code
        self.d = code.distance if d is None else d
        self.fixed_cost = fixed_cost_table(code, self.d)  # M_d
        self.block_keys = [block_keys(code, row) for row in code.weight8]
        self._preserves_by_table: dict[bytes, bool] = {}

    @classmethod
    def for_distance(cls, d: int) -> "Verifier":
        return cls(get_code(d))

    def kappa(self, schedule: Schedule) -> np.ndarray:
        return schedule_kappa(schedule, self.d)

    def block_moves(self, kappa: np.ndarray, prune_dominated: bool = True) -> list[list[tuple[int, int]]]:
        """Per block: the cheapest toll for each state key, over patterns E != 0 with toll below d."""
        moves_per_block = []
        for keys in self.block_keys:
            cheapest: dict[int, int] = {}
            for pattern in range(1, N_PATTERNS):
                toll = int(kappa[pattern])
                if toll >= self.d:
                    continue
                key = int(keys[pattern])
                if prune_dominated and toll >= self.fixed_cost[key]:
                    continue
                if toll < cheapest.get(key, self.d):
                    cheapest[key] = toll
            moves_per_block.append(sorted(cheapest.items()))
        return moves_per_block

    def min_bad_weight_table(self, kappa: np.ndarray, *, early_exit: bool = False,
                             prune_dominated: bool = True) -> int:
        """w*(S) capped at d, for the capped toll table ``kappa`` of S.

        With ``early_exit`` the search stops at the first bad set of fewer
        than d columns, so the result is only guaranteed to be ``< d`` or
        ``== d``.
        """
        d = self.d
        best = int(self.fixed_cost[LOGICAL_KEY])  # every E_b = 0: the bare code distance
        if early_exit and best < d:
            return best
        reached = {0: 0}  # state key -> cheapest sum of tolls over the blocks so far
        for moves in self.block_moves(kappa, prune_dominated):
            extended = dict(reached)
            for state, cost in reached.items():
                for move_key, toll in moves:
                    new_cost = cost + toll
                    if new_cost >= d:
                        continue
                    target = state ^ move_key
                    if new_cost < extended.get(target, d):
                        extended[target] = new_cost
            for state, cost in extended.items():
                if cost == reached.get(state):
                    continue  # neither new nor improved by this block
                total = cost + int(self.fixed_cost[state ^ LOGICAL_KEY])
                if total < best:
                    best = total
                    if early_exit and best < d:
                        return best
            reached = extended
        return min(best, d)

    def min_bad_weight(self, schedule: Schedule | None, *, early_exit: bool = False,
                       prune_dominated: bool = True) -> int:
        """w*(S) capped at d; ``schedule`` is ignored for a code without weight-8 checks."""
        if not self.code.weight8:
            return min(int(self.fixed_cost[LOGICAL_KEY]), self.d)
        return self.min_bad_weight_table(self.kappa(schedule), early_exit=early_exit,
                                         prune_dominated=prune_dominated)

    def preserves(self, schedule: Schedule | None) -> bool:
        """True iff no bad set of fewer than d columns exists (memoised per toll table)."""
        if not self.code.weight8:
            return self.min_bad_weight(None) >= self.d
        kappa = self.kappa(schedule)
        table_bytes = kappa.tobytes()
        if table_bytes not in self._preserves_by_table:
            self._preserves_by_table[table_bytes] = self.min_bad_weight_table(kappa, early_exit=True) >= self.d
        return self._preserves_by_table[table_bytes]
