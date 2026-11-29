"""Exact distance verdicts through the block toll decomposition.

Setting and scope
-----------------
The model is the X sector of one noisy round of X-check gadgets followed by a
perfect syndrome readout (``twoflag.columns``); the Z sector is its exact dual
for these self-dual codes with mirrored gadgets.  The counts produced with this
module assume: the same schedule (pi, P) on every weight-8 check, with local
index i = the i-th listed support qubit (``twoflag.codes``, a labelling
convention); the fixed weight-4 gadget d0 F d1 d2 F d3; single-location Pauli
faults (one column each, no crosstalk or leakage); fresh flags and ancillas in
every round; and a decoder that sees the full flag pattern.  Schedules (pi, P)
are counted as distinct circuits even when they are fault-equivalent (the 954
placements have only 547 distinct base tables).

A *bad set* is a set of fault columns whose XOR has zero syndrome, zero flags
and odd data parity (a nontrivial logical, since k = 1, n is odd and every check
has even weight).  S preserves distance d iff no bad set of fewer than d
columns exists.

Theorem (block toll decomposition).  Let blocks b = 1..B be the weight-8
checks, all running schedule S, with local toll table ``kappa_S`` and let
``M_d`` be the fixed-part table of :mod:`twoflag.tables`.  The minimum size
of a bad set is

    w*(S) = min over (E_1..E_B) in (F_2^8)^B of
            sum_b kappa_S(E_b) + M_d( sum_b H e_b(E_b), 1 + sum_b |E_b| mod 2 ),

and S preserves distance d iff ``w*(S) >= d`` (all quantities capped at d).

Proof.  Split a set C of columns into the location columns C_b of block b,
the flag-measurement columns F_b of block b's two flags, and the remaining
*fixed* columns C_0 (data columns, weight-4 location columns, weight-4
flag-measurement columns).  The two flag rows of block b are touched only by
C_b and F_b, so "zero flags" forces F_b to be exactly the residual flags of
C_b, i.e. ``|C_b| + |F_b| = |C_b| + wt(flags(C_b))``; likewise the weight-4
flag rows are touched only by C_0.  The data part of C_b is a local pattern
E_b of block b, contributing syndrome ``H e_b`` and parity ``|E_b|``
(syndrome and parity are F_2-linear, so qubits shared between blocks are
harmless).  Zero total syndrome and odd total parity are then conditions on
C_0 alone: syndrome ``sum_b H e_b`` and parity ``1 + sum_b |E_b|``.
Minimising independently over C_b given E_b gives kappa_S(E_b) and over C_0
gives M_d.

(>=) Every bad set decomposes as above, so its size is at least the formula.
(<=) Every choice of (E_b) together with optimal realisations of each piece
is a bad set of exactly that size: the pieces are chosen from pairwise
disjoint sets of fault *locations*.  This holds even when two columns are
equal as vectors (for example a location column that coincides with a data
column, or columns of different blocks): they are still distinct fault
locations, each counted once, so the union is a genuine set and no cost is
double counted or lost.  Using a location twice is never needed, since
columns are added mod 2.

Three details of the tables used in the formula:
  * kappa ranges over the gadget's *location* columns only (with flag
    measurements counted through the residual flags), so kappa(0) = 0 via
    Y = {} and kappa(E) may exceed |E| (up to 8 here); such patterns are
    harmless, being removed by the dominance pruning below or by the cap;
  * location 0 (an X fault on the ancilla before its first CNOT) propagates to
    the whole check with every flag hit twice: its data part is the full
    support 1_8 (a stabiliser), so it is zero in key space and never helps;
  * M_d is the Cayley-graph distance with the data columns and the weight-4
    gadget moves as generators; this equals the literal minimum over fixed
    columns with explicit weight-4 flag bits because each weight-4 flag is
    private to its gadget and kappa is subadditive.  The argument does not
    depend on the code; the tests compare M_d with the literal BFS for D3 and
    D5 and with an explicit meet-in-the-middle over fixed columns on sampled
    states for D7 and D9.

Capping at d is harmless for the threshold test: a capped summand of d
implies a true value of at least d.

Realisability (needed only for the "invalid" direction).  The model counts a
column witness as a physical fault configuration of the same size.  Each data
column must therefore be realisable as a single X fault on that qubit placed
so that no Z-check measurement of the noisy round separates it from the
gadget hooks it combines with (round-start data noise, a post-CNOT data fault,
or a final-readout flip); and each location column as one fault on the
syndrome ancilla (X_anc X_target after event k equals location k, X_anc alone
after event k equals location k + 1).  The lower bound ("valid") needs no such
assumption.  The circuits of ``twoflag_stim`` (Exp A and Exp B) satisfy it and
agree with this model on 1,689 schedule/distance cases with 0 mismatches.

Consequences used here:
  * kappa_{pi,P}(E) = kappa_{id,P}(pi^{-1} E), so the 954 base tables suffice,
    and the verdict depends on S only through the capped table kappa_S;
  * a pattern E with kappa_S(E) >= M_d(H e_E, |E|) can be replaced by E = 0
    plus a cheapest fixed realisation of (H e_E, |E|) without increasing the
    total (M_d is subadditive), so such *dominated* patterns are dropped;
  * the minimum over tuples is a min-plus DP over blocks on states
    (syndrome, parity), keeping only states with cost <= d - 1.

Independent certification.  ``certify/`` re-checks the counts without this
module: for every schedule the C++ generator emits an explicit bad set or a
"valid" claim, and ``certify/certcheck`` verifies each bad set by XOR and
re-proves each valid claim by its own exhaustive search.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .codes import ColorCode, get_code
from .schedule import Schedule
from .tables import block_keys, fixed_cost_table, schedule_kappa


@dataclass
class Verifier:
    code: ColorCode
    d: int | None = None
    _memo: dict = field(default_factory=dict, repr=False)

    def __post_init__(self):
        if self.d is None:
            self.d = self.code.distance
        self.M = fixed_cost_table(self.code, self.d)
        self.keys = [block_keys(self.code, row) for row in self.code.weight8]

    @classmethod
    def for_distance(cls, d: int) -> "Verifier":
        return cls(get_code(d))

    # ---------------------------------------------------------------- tables
    def kappa(self, schedule: Schedule) -> np.ndarray:
        return schedule_kappa(schedule, self.d)

    def moves(self, table: np.ndarray, prune_dominated: bool = True) -> list[list[tuple[int, int]]]:
        """Per block: the (state key, kappa) moves with E != 0 and kappa < d."""
        d, M = self.d, self.M
        out = []
        for keys in self.keys:
            mv = {}
            for E in range(1, 256):
                c = int(table[E])
                if c >= d:
                    continue
                k = int(keys[E])
                if prune_dominated and c >= M[k]:
                    continue
                if c < mv.get(k, d):
                    mv[k] = c
            out.append(sorted(mv.items()))
        return out

    # ---------------------------------------------------------------- core
    def min_bad_weight_table(self, table: np.ndarray, *, early_exit: bool = False,
                             prune_dominated: bool = True) -> int:
        """w*(S) capped at d for the capped toll table ``table``.

        With ``early_exit`` the result is only guaranteed to be ``< d`` or
        ``== d`` (it stops at the first violation).
        """
        d, M = self.d, self.M
        best = int(M[1])  # all E_b = 0: the bare code distance (state (0, parity 1))
        if early_exit and best < d:
            return best
        states = {0: 0}
        for mv in self.moves(table, prune_dominated):
            new = dict(states)
            for s, c in states.items():
                for g, w in mv:
                    nc = c + w
                    if nc >= d:
                        continue
                    t = s ^ g
                    if nc < new.get(t, d):
                        new[t] = nc
            for t, nc in new.items():
                if nc != states.get(t):
                    tot = nc + int(M[t ^ 1])
                    if tot < best:
                        best = tot
                        if early_exit and best < d:
                            return best
            states = new
        return min(best, d)

    def min_bad_weight(self, schedule: Schedule | None, **kw) -> int:
        if not self.code.weight8:
            return min(int(self.M[1]), self.d)
        return self.min_bad_weight_table(self.kappa(schedule), **kw)

    def preserves(self, schedule: Schedule | None) -> bool:
        """True iff no bad set of fewer than d columns exists (memoised per table)."""
        if not self.code.weight8:
            return self.min_bad_weight(None) >= self.d
        table = self.kappa(schedule)
        key = table.tobytes()
        v = self._memo.get(key)
        if v is None:
            v = self.min_bad_weight_table(table, early_exit=True) >= self.d
            self._memo[key] = v
        return v
