"""Two results from the literature, reproduced as regression checks.

1. Pato-Tansuwannont-Brown, arXiv:2403.09978, Appendix B (single-flag no-go)
   With ONE flag qubit on the weight-8 check (flag CNOT pair at gaps
   ``0 <= s < e <= 8``, i.e. 36 windows) and the best single-flag circuit on
   the weight-4 checks, no CNOT order of the octagon preserves distance 5.
   Pato et al. exhibit two witness families:

   * **W2L**: one unflagged fault leaves a weight-2 piece on the octagon
     (weight taken modulo the octagon), completed by 3 data faults (4 faults);
   * **W4L**: two faults with cancelling flags leave a weight-3 or weight-4
     piece, completed by 2 or 1 data faults (4 or 3 faults).

   :func:`pato_no_go` sweeps every window and CNOT order.  At d = 5 the
   minimum bad-set weight ``w* = min_E kappa(E) + m_5(E)`` is exact (one
   weight-8 block, see :mod:`twoflag.verify`), and each witness ``E`` is
   classified by ``(kappa(E), min(|E|, 8 - |E|), m_5(E))``: W2L is
   ``(1, 2, 3)``, W4L is ``(2, 3, 2)`` or ``(2, 4, 1)``.  Every single-flag
   schedule has a W2L or a W4L witness of weight below 5.

2. Chamberland-Beverland, arXiv:1708.02246, Def. 6 ("t-flag circuit")
   A circuit for a weight-w Pauli P is t-flag if every set of v <= t faults
   whose data error E has ``min(wt E, wt EP) > v`` raises a flag.  None of the
   2970 labelled octagon gadgets with two flag qubits (each coupled twice,
   empty flag windows included) is a 2-flag circuit, so the two-flag result
   lies outside the CB sufficient-condition framework (:func:`cb_census`).
   The fault set is: every ancilla location (suffix column, including the
   zero column after the last CNOT), every single data-qubit error and every
   flag flip; faults combine by XOR.

The counts are pinned in ``tests/analysis/test_literature.py``.
"""
from __future__ import annotations

import itertools
from collections import Counter
from dataclasses import dataclass, field

import numpy as np

from ..columns import gadget_location_columns
from ..schedule import N_DATA
from ..tables import kappa_table
from .common import PATTERNS, danger_profiles, local_to_time_all, popcount8, reduced_weight

IDENTITY_ORDER = tuple(range(N_DATA))

#: The flag windows ``(start gap, end gap)`` of a single flag; gap g lies before data CNOT g.
WINDOWS: tuple[tuple[int, int], ...] = tuple((s, e) for s in range(N_DATA + 1) for e in range(s + 1, N_DATA + 1))


# ===================================================================== Pato App. B
def single_flag_events(s: int, e: int, pi=IDENTITY_ORDER) -> tuple[tuple[str, int], ...]:
    """Events of an octagon gadget with one flag whose CNOTs sit in gaps ``s < e``."""
    if not 0 <= s < e <= N_DATA:
        raise ValueError(f"need 0 <= s < e <= {N_DATA}")
    events: list[tuple[str, int]] = []
    for gap in range(N_DATA + 1):
        if gap in (s, e):
            events.append(("f", 0))
        if gap < N_DATA:
            events.append(("d", int(pi[gap])))
    return tuple(events)


@dataclass
class NoGoResult:
    """Outcome of the single-flag sweep at one distance."""

    d: int
    n_schedules: int
    max_min_weight: int
    min_weight_hist: dict[int, int]
    per_window_max: dict[tuple[int, int], int]
    #: (kappa, reduced weight, m) of *minimum* witnesses -> number of schedules having one
    witness_types: Counter = field(default_factory=Counter)
    #: Pato families among all witnesses of weight < d -> number of schedules
    family_counts: dict[str, int] = field(default_factory=dict)

    @property
    def no_go_holds(self) -> bool:
        return self.max_min_weight < self.d


def _single_flag_tolls(window: tuple[int, int], d: int) -> np.ndarray:
    """``(40320, 256)`` int64: ``kappa_pi(E)``, capped at d, of the single-flag gadget for every CNOT order."""
    base = kappa_table(gadget_location_columns(single_flag_events(*window)), N_DATA, d)
    return base.astype(np.int64)[local_to_time_all()]


def _minimum_witness_types(toll: np.ndarray, danger: np.ndarray, min_weight: np.ndarray) -> Counter:
    """``(kappa, reduced weight, m)`` of the minimum witnesses -> number of CNOT orders that have one."""
    is_minimum = toll + danger[None, :] == min_weight[:, None]
    is_minimum[:, 0] = False  # the empty pattern is not a witness
    # One decimal digit per component: each of the three is below 10.
    type_code = toll * 100 + reduced_weight(PATTERNS)[None, :] * 10 + danger[None, :]
    orders, patterns = np.nonzero(is_minimum)
    order_type_pairs = np.unique(orders * 1000 + type_code[orders, patterns])
    codes, n_orders = np.unique(order_type_pairs % 1000, return_counts=True)
    return Counter({(int(c) // 100, int(c) // 10 % 10, int(c) % 10): int(n) for c, n in zip(codes, n_orders)})


def _pato_family_counts(toll: np.ndarray, danger: np.ndarray, d: int) -> dict[str, int]:
    """Number of CNOT orders with a W2L and/or W4L witness among all witnesses of weight below d."""
    is_witness = toll + danger[None, :] < d
    is_witness[:, 0] = False
    reduced = reduced_weight(PATTERNS)[None, :]
    w2l = (is_witness & (toll == 1) & (reduced == 2)).any(axis=1)
    w4l = (is_witness & (toll == 2) & (reduced >= 3)).any(axis=1)
    return {"W2L only": int((w2l & ~w4l).sum()), "W4L only": int((w4l & ~w2l).sum()),
            "W2L and W4L": int((w2l & w4l).sum()), "neither": int((~w2l & ~w4l).sum())}


def pato_no_go(d: int = 5, classify: bool = True) -> NoGoResult:
    """Sweep all 36 windows x 8! orders of the single-flag octagon gadget.

    At d = 5 (one weight-8 block) the minimum bad-set weight is exact.  At
    d = 7, 9 the per-block bound ``min_b min_E kappa(E) + m_d^b(E)`` is an
    upper bound on the exact minimum (a single-block witness is a genuine bad
    set), so ``max < d`` still proves the no-go.  Witnesses are classified
    only at d = 5.
    """
    profiles = danger_profiles(d)
    weight_hist: Counter = Counter()
    per_window_max: dict[tuple[int, int], int] = {}
    witness_types: Counter = Counter()
    family_counts: Counter = Counter()
    for window in WINDOWS:
        toll = _single_flag_tolls(window, d)
        min_weight = np.full(len(toll), d, dtype=np.int64)
        for danger in profiles:
            min_weight = np.minimum(min_weight, (toll + danger[None, :]).min(axis=1))
        per_window_max[window] = int(min_weight.max())
        weight_hist.update(min_weight.tolist())
        if classify and d == 5:
            witness_types.update(_minimum_witness_types(toll, profiles[0], min_weight))
            family_counts.update(_pato_family_counts(toll, profiles[0], d))
    return NoGoResult(d=d, n_schedules=sum(weight_hist.values()), max_min_weight=max(weight_hist),
                      min_weight_hist=dict(sorted(weight_hist.items())), per_window_max=per_window_max,
                      witness_types=witness_types, family_counts=dict(family_counts))


# ===================================================================== CB Def. 6
def labelled_gadgets(n_flags: int, n_data: int = N_DATA) -> list[tuple[tuple[str, int], ...]]:
    """All distinct event sequences: n_data data CNOTs plus two CNOTs per flag (empty windows allowed)."""
    n_events = n_data + 2 * n_flags
    flag_orders = sorted(set(itertools.permutations([flag for flag in range(n_flags) for _ in range(2)])))
    gadgets = []
    for flag_positions in itertools.combinations(range(n_events), 2 * n_flags):
        for flag_order in flag_orders:
            flags = iter(flag_order)
            data = itertools.count()
            gadgets.append(tuple(("f", next(flags)) if i in flag_positions else ("d", next(data))
                                 for i in range(n_events)))
    return gadgets


ANCILLA_FAULT, DATA_FAULT, FLAG_FLIP = 0, 1, 2

CB_REASONS = ("single fault", "hook + flag-type fault", "two hooks", "hook + data fault")


def cb_fault_columns(events, n_flags: int, n_data: int = N_DATA) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Distinct fault columns ``(data, flags, kind)`` of a gadget.

    ``kind`` is ANCILLA_FAULT, DATA_FAULT or FLAG_FLIP; a column that arises in
    several ways keeps the first kind in that order.
    """
    kind_of: dict[tuple[int, int], int] = {}
    for column in gadget_location_columns(events) + [(0, 0)]:
        kind_of.setdefault(column, ANCILLA_FAULT)
    for q in range(n_data):
        kind_of.setdefault((1 << q, 0), DATA_FAULT)
    for flag in range(n_flags):
        kind_of.setdefault((0, 1 << flag), FLAG_FLIP)
    data, flags = zip(*kind_of)
    return (np.array(data, dtype=np.int64), np.array(flags, dtype=np.int64),
            np.array(list(kind_of.values()), dtype=np.int64))


def cb_t_flag_violation(events, n_flags: int, t: int = 2, n_data: int = N_DATA) -> str | None:
    """None if the gadget is a CB Def. 6 t-flag circuit (t <= 2), else the reason it fails.

    Reasons, in order of precedence: a single unflagged fault of reduced weight
    >= 2; a pair made of a hook (location with data of weight >= 2) and a
    flag-type fault (a column with zero data, i.e. a flag flip or a flag-only
    location); two location faults whose flags cancel; a hook plus a data
    fault.  ``min(wt E, wt EP)`` is the reduced weight modulo the octagon.
    """
    if t not in (1, 2):
        raise ValueError("only t = 1, 2 are implemented")
    data, flags, kind = cb_fault_columns(events, n_flags, n_data)
    weight = popcount8(data)
    if np.any((np.minimum(weight, n_data - weight) > 1) & (flags == 0)):
        return CB_REASONS[0]
    if t == 1:
        return None
    pair_weight = popcount8(data[:, None] ^ data[None, :])
    pair_flags = flags[:, None] ^ flags[None, :]
    unflagged_heavy = (np.minimum(pair_weight, n_data - pair_weight) > 2) & (pair_flags == 0)
    if not unflagged_heavy.any():
        return None
    pairs = list(zip(*(index.tolist() for index in np.nonzero(unflagged_heavy))))
    is_location = kind == ANCILLA_FAULT
    is_flag_type = data == 0
    is_hook = is_location & (weight > 1)
    if any((is_hook[a] and is_flag_type[b]) or (is_hook[b] and is_flag_type[a]) for a, b in pairs):
        return CB_REASONS[1]
    if any(is_location[a] and is_location[b] for a, b in pairs):
        return CB_REASONS[2]
    return CB_REASONS[3]


def cb_census(n_flags: int = 2, t: int = 2) -> dict:
    """Census of CB Def. 6 over all labelled octagon gadgets with ``n_flags`` flag qubits."""
    gadgets = labelled_gadgets(n_flags)
    reasons = Counter(cb_t_flag_violation(gadget, n_flags, t) for gadget in gadgets)
    n_t_flag = reasons.pop(None, 0)
    return {"n_flags": n_flags, "t": t, "n_gadgets": len(gadgets), "n_t_flag": n_t_flag,
            "failures": {reason: reasons.get(reason, 0) for reason in CB_REASONS}}
