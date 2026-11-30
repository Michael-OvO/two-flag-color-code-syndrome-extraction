"""w*(S) from the reduction theorem, by a min-plus DP over the weight-8 blocks.

Reduction theorem: with one local pattern E_b per block b,

    w*(S) = min over (E_b) of  sum_b kappa_S(E_b) + M_d(sum_b key_b(E_b) + LOGICAL_KEY).

The DP walks through the blocks and keeps, for every state key reachable by
the patterns chosen so far, the least total toll.  Only the *moves* of a
block matter: for every key the cheapest nonzero pattern with that key.
Everything is capped at d: tolls of d or more are never needed.
"""
from __future__ import annotations

import numpy as np

from .codes import LOGICAL_KEY, Code
from .tables import mu_table

# A (state, cost) pair is packed into one uint32, state in the high bits, so that one sort
# orders the pairs by state and then by cost.
COST_BITS = 5
COST_MASK = (1 << COST_BITS) - 1


def cheapest_per_state(states: np.ndarray, costs: np.ndarray):
    """Distinct states in increasing order, each with its least cost."""
    packed = np.sort((states << COST_BITS) | costs)
    states = packed >> COST_BITS
    first = np.ones(len(packed), dtype=bool)
    first[1:] = states[1:] != states[:-1]
    return states[first], packed[first] & COST_MASK


class BlockDP:
    """Evaluates w*(S), capped at ``d``, for schedules of one code.

    ``fixed_cost`` is the fixed-part table M_d (= mu_d by the weight-4
    neutrality lemma), capped at ``d`` or higher.  With ``prune`` the
    patterns with kappa(E) >= M_d(key_b(E)) are dropped (dominance lemma).

    The value depends on the toll table only through its block moves, so it
    is computed once per distinct set of moves."""

    def __init__(self, code: Code, d: int | None = None, fixed_cost: np.ndarray | None = None, prune: bool = True):
        self.d = code.d if d is None else d
        self.fixed_cost = mu_table(code.d, max(self.d, code.d)) if fixed_cost is None else fixed_cost
        self.prune = prune
        if self.d > COST_MASK + 1 or code.r + 1 + COST_BITS > 32:
            raise ValueError("a (state, cost) pair does not fit in 32 bits")
        self.block_keys = [code.block_keys(row).astype(np.uint32) for row in code.w8]
        self.fixed_cost_of_pattern = [self.fixed_cost[keys] for keys in self.block_keys]
        self._value_of_moves: dict[tuple, int] = {}

    def moves(self, table: np.ndarray, block: int):
        """(keys, tolls) of block number ``block``: the least toll below d of a
        nonzero pattern with each key."""
        usable = table < self.d
        usable[0] = False
        if self.prune:
            usable &= table < self.fixed_cost_of_pattern[block]
        return cheapest_per_state(self.block_keys[block][usable], table[usable])

    def min_bad_weight(self, table) -> int:
        """w*(S) capped at d, for the toll table (capped or not) used on every block."""
        no_pattern = min(self.d, int(self.fixed_cost[LOGICAL_KEY]))
        if not self.block_keys:
            return no_pattern
        table = np.asarray(table).astype(np.uint32)
        moves = [self.moves(table, block) for block in range(len(self.block_keys))]
        signature = tuple(part.tobytes() for move in moves for part in move)
        if signature not in self._value_of_moves:
            self._value_of_moves[signature] = self._evaluate(moves, no_pattern)
        return self._value_of_moves[signature]

    def _evaluate(self, moves, bound: int) -> int:
        states = np.zeros(1, dtype=np.uint32)
        costs = np.zeros(1, dtype=np.uint32)
        for move_keys, move_costs in moves[:-1]:
            states, costs = self._extend(states, costs, move_keys, move_costs)
        return self._cheapest_completion(states, costs, *moves[-1], bound)

    def _extend(self, states, costs, move_keys, move_costs):
        """The states after one more block: every state unchanged or moved once."""
        moved_costs = (costs[:, None] + move_costs[None, :]).ravel()
        affordable = moved_costs < self.d
        moved_states = (states[:, None] ^ move_keys[None, :]).ravel()[affordable]
        return cheapest_per_state(np.concatenate([states, moved_states]),
                                  np.concatenate([costs, moved_costs[affordable]]))

    def _cheapest_completion(self, states, costs, move_keys, move_costs, bound: int) -> int:
        """min(bound, least total cost) over a state, at most one move of the last
        block, and the fixed part that completes the key to LOGICAL_KEY.

        The last block needs no new state set, only this minimum."""
        best = bound
        last_moves = zip([0] + move_keys.tolist(), [0] + move_costs.tolist())     # (0, 0): no pattern on the block
        for key, cost in last_moves:
            open_ = costs + cost < best
            if open_.any():
                totals = costs[open_] + cost + self.fixed_cost[states[open_] ^ np.uint32(key ^ LOGICAL_KEY)]
                best = min(best, int(totals.min()))
        return best


def min_bad_weight(code: Code, table, d: int | None = None, prune: bool = True,
                   fixed_cost: np.ndarray | None = None) -> int:
    """w*(S) capped at d for one toll table; see :class:`BlockDP`."""
    return BlockDP(code, d, fixed_cost, prune).min_bad_weight(table)
