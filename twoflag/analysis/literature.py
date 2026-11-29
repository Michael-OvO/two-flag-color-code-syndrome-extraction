"""Literature regression checks.

1. Pato-Tansuwannont-Brown, arXiv:2403.09978, Appendix B (single-flag no-go)
   With ONE flag qubit on the weight-8 check (flag CNOT pair at gaps
   ``0 <= s < e <= 8``, i.e. 36 windows) and the best single-flag circuit on
   the weight-4 checks, no CNOT order of the octagon preserves distance 5.
   Pato et al. exhibit two witness families:

   * **W2L**: one unflagged fault leaves a weight-2 piece on the octagon
     (weight taken modulo the octagon), completed by 3 data faults (4 faults);
   * **W4L**: two faults with cancelling flags leave a weight-3 or weight-4
     piece, completed by 2 or 1 data faults (4 or 3 faults).

   Here the D5 verdict of a single-flag schedule is exact:
   ``w* = min_E kappa(E) + m_5(E)`` (one weight-8 block, see
   :mod:`twoflag.verify`).  Each minimum witness ``E`` is classified by
   ``(kappa(E), min(|E|, 8 - |E|), m_5(E))``: W2L is ``(1, 2, 3)``, W4L is
   ``(2, 3, 2)`` or ``(2, 4, 1)``.

2. Chamberland-Beverland, arXiv:1708.02246, Def. 6 ("t-flag circuit")
   A circuit for a weight-w Pauli P is t-flag if every set of v <= t faults
   whose data error E has ``min(wt E, wt EP) > v`` raises a flag.  For the
   2970 labelled octagon gadgets with two flag qubits (each coupled twice,
   empty flag windows included) none is a 2-flag circuit, so the two-flag
   result lies outside the CB sufficient-condition framework.  The fault set
   is: every ancilla location (suffix column, including the zero column after
   the last CNOT), every single data-qubit error and every flag flip; faults
   combine by XOR.  This is a clean port of the literature agent's
   ``cb2flag.py``.  Census (:func:`cb_census`): 2358 gadgets fail with a
   single fault; the other 612 fail only at v = 2, 532 of them with a hook
   plus a flag-type fault and 80 only through two hooks whose flags cancel.
   (The literature review's 460 / 152 split of the 612 reflects the
   enumeration order of the first witness found, not a different count.)
   With three flag qubits 1056 of the 270,270 labelled gadgets are CB 2-flag
   circuits.

Results (reproduced by tests/analysis/test_literature.py)
   Pato no-go at d = 5: all 1,451,520 single-flag schedules fail, minimum
   bad-set weight 2 / 3 / 4 for 115,200 / 688,320 / 648,000 of them.  Every
   one has a W2L or a W4L witness of weight < 5 (W2L only 53,280, W4L only
   161,280, both 1,236,960, neither 0).  The per-block bound also fails at
   d = 7 (max 6) and d = 9 (max 8).
"""
from __future__ import annotations

import itertools
from collections import Counter
from dataclasses import dataclass, field

import numpy as np

from ..codes import get_code
from ..columns import gadget_location_columns
from .common import PATTERNS, danger_profile, local_to_time_all, popcount8

WINDOWS: tuple[tuple[int, int], ...] = tuple((s, e) for s in range(9) for e in range(s + 1, 9))


# ===================================================================== Pato App. B
def single_flag_events(s: int, e: int, pi=tuple(range(8))) -> tuple[tuple[str, int], ...]:
    """Events of an octagon gadget with one flag whose CNOTs sit in gaps ``s < e``."""
    if not 0 <= s < e <= 8:
        raise ValueError("need 0 <= s < e <= 8")
    ev: list[tuple[str, int]] = []
    for g in range(9):
        if g in (s, e):
            ev.append(("f", 0))
        if g < 8:
            ev.append(("d", int(pi[g])))
    return tuple(ev)


def toll_table_with_split(loc_columns) -> tuple[np.ndarray, np.ndarray]:
    """``(kappa, kappa_noflag)`` over 256 patterns.

    ``kappa(E)`` charges each residual flag as one flag-measurement fault;
    ``kappa_noflag(E)`` only allows subsets whose flags cancel by themselves
    (99 = impossible).  ``kappa < kappa_noflag`` means a flag-measurement
    fault is part of every cheapest realisation.
    """
    best = np.full(256, 99, dtype=np.int64)
    best0 = np.full(256, 99, dtype=np.int64)
    m = len(loc_columns)
    for mask in range(1 << m):
        data = flags = 0
        size = 0
        for i in range(m):
            if mask >> i & 1:
                dm, fm = loc_columns[i]
                data ^= dm
                flags ^= fm
                size += 1
        cost = size + flags.bit_count()
        if cost < best[data]:
            best[data] = cost
        if flags == 0 and size < best0[data]:
            best0[data] = size
    return best, best0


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


def _reduced_weight() -> np.ndarray:
    w = popcount8(PATTERNS)
    return np.minimum(w, 8 - w)


def pato_no_go(d: int = 5, classify: bool = True) -> NoGoResult:
    """Sweep all 36 windows x 8! orders of the single-flag octagon gadget.

    At d = 5 (one weight-8 block) the minimum bad-set weight is exact.  At
    d = 7, 9 the per-block bound ``min_b min_E kappa(E) + m_d^b(E)`` is an
    upper bound on the exact minimum (a single-block witness is a genuine bad
    set), so ``max < d`` still proves the no-go.  Witness classification is
    only done at d = 5.
    """
    code = get_code(d)
    profiles = [danger_profile(d, b) for b in range(len(code.weight8))]
    L2T = local_to_time_all().astype(np.int64)
    red = _reduced_weight()
    hist: Counter = Counter()
    per_window: dict[tuple[int, int], int] = {}
    types: Counter = Counter()
    fam = Counter()
    for s, e in WINDOWS:
        kap, _ = toll_table_with_split(gadget_location_columns(single_flag_events(s, e)))
        kap = np.minimum(kap, d)
        local = kap[L2T]  # (40320, 256): kappa_pi(E) for every order
        w = np.full(L2T.shape[0], d, dtype=np.int64)
        for m in profiles:
            w = np.minimum(w, (local + m[None, :]).min(axis=1))
        w = np.minimum(w, d)
        per_window[(s, e)] = int(w.max())
        hist.update(w.tolist())
        if classify and d == 5:
            m = profiles[0]
            tot = local + m[None, :]
            hit = tot == w[:, None]
            hit[:, 0] = False
            code_ = local * 100 + red[None, :] * 10 + m[None, :]  # type code (kappa, reduced wt, m)
            rows, cols = np.nonzero(hit)
            pairs = np.unique(rows * 1000 + code_[rows, cols])
            for c, n in zip(*np.unique(pairs % 1000, return_counts=True)):
                types[(int(c) // 100, int(c) // 10 % 10, int(c) % 10)] += int(n)
            # Pato families among *all* witnesses of weight < d (not only the minimum ones)
            short = tot < d
            short[:, 0] = False
            w2l = (short & (local == 1) & (red[None, :] == 2)).any(axis=1)
            w4l = (short & (local == 2) & (red[None, :] >= 3)).any(axis=1)
            fam["W2L only"] += int((w2l & ~w4l).sum())
            fam["W4L only"] += int((w4l & ~w2l).sum())
            fam["W2L and W4L"] += int((w2l & w4l).sum())
            fam["neither"] += int((~w2l & ~w4l).sum())
    return NoGoResult(d=d, n_schedules=sum(hist.values()), max_min_weight=max(hist),
                      min_weight_hist=dict(sorted(hist.items())), per_window_max=per_window,
                      witness_types=types, family_counts=dict(fam))


# ===================================================================== CB Def. 6
def labelled_gadgets(n_flags: int, n_data: int = 8) -> list[tuple[tuple[str, int], ...]]:
    """All distinct event sequences: n_data data CNOTs plus two CNOTs per flag (empty windows allowed)."""
    total = n_data + 2 * n_flags
    labels = sorted(set(itertools.permutations([f for f in range(n_flags) for _ in range(2)])))
    out = []
    for pos in itertools.combinations(range(total), 2 * n_flags):
        for lab in labels:
            ev: list[tuple[str, int]] = []
            it = iter(lab)
            di = 0
            pset = set(pos)
            for i in range(total):
                if i in pset:
                    ev.append(("f", next(it)))
                else:
                    ev.append(("d", di))
                    di += 1
            out.append(tuple(ev))
    return out


CB_REASONS = ("single fault", "hook + flag-type fault", "two hooks", "hook + data fault")


def cb_fault_columns(events, n_flags: int, n_data: int = 8) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Distinct fault columns ``(data, flags, kind)`` of a gadget; kind 0 = ancilla location, 1 = data, 2 = flag flip."""
    cols = {}
    for dm, fm in gadget_location_columns(events) + [(0, 0)]:
        cols.setdefault((dm, fm), 0)
    for q in range(n_data):
        cols.setdefault((1 << q, 0), 1)
    for f in range(n_flags):
        cols.setdefault((0, 1 << f), 2)
    keys = list(cols)
    return (np.array([k[0] for k in keys], dtype=np.int64), np.array([k[1] for k in keys], dtype=np.int64),
            np.array([cols[k] for k in keys], dtype=np.int64))


def cb_t_flag_violation(events, n_flags: int, t: int = 2, n_data: int = 8) -> str | None:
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
    w = popcount8(data)
    red = np.minimum(w, n_data - w)
    if np.any((red > 1) & (flags == 0)):
        return CB_REASONS[0]
    if t == 1:
        return None
    dx = data[:, None] ^ data[None, :]
    fx = flags[:, None] ^ flags[None, :]
    wx = popcount8(dx)
    bad = (np.minimum(wx, n_data - wx) > 2) & (fx == 0)
    if not bad.any():
        return None
    i, j = np.nonzero(bad)
    loc = kind == 0
    zero = data == 0
    hook = loc & (w > 1)
    pairs = list(zip(i.tolist(), j.tolist()))
    if any((hook[a] and zero[b]) or (hook[b] and zero[a]) for a, b in pairs):
        return CB_REASONS[1]
    if any(loc[a] and loc[b] for a, b in pairs):
        return CB_REASONS[2]
    return CB_REASONS[3]


def cb_census(n_flags: int = 2, t: int = 2) -> dict:
    """Census of CB Def. 6 over all labelled octagon gadgets with ``n_flags`` flag qubits."""
    gad = labelled_gadgets(n_flags)
    reasons = Counter(cb_t_flag_violation(g, n_flags, t) for g in gad)
    good = reasons.pop(None, 0)
    return {"n_flags": n_flags, "t": t, "n_gadgets": len(gad), "n_t_flag": good,
            "failures": {r: reasons.get(r, 0) for r in CB_REASONS}}
