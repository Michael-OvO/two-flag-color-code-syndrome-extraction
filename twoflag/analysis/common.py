"""Vocabulary and shared helpers of the analysis layer.

Vocabulary (the first four items are the conventions of :mod:`twoflag`)
  local pattern ``E``
      An 8-bit mask over the local indices of a weight-8 check (local index
      i = ``support[i]`` in listed order).  ``E`` and its complement
      ``E ^ ALL_ONES`` differ by the check itself, so they are the same error.
  time pattern ``T``
      An 8-bit mask over the time slots of the data CNOTs.  Schedule
      ``(pi, P)`` touches local index ``pi[g]`` at slot ``g``, so the time
      pattern of ``E`` has ``T_g = E_{pi[g]}``.
  toll ``kappa_S(E)``
      The least number of faults in the gadget of schedule ``S`` that leave the
      data error ``E`` with all flags silent (:mod:`twoflag.tables`).
      ``kappa_{pi,P}(E) = kappa_{id,P}(T)``: the *base table* of a placement is
      indexed by time patterns.
  permutation rank
      Permutations of ``0..7`` are numbered by their Lehmer rank, which is the
      row index in :data:`PERMS`.
  relabelling ``sigma``
      A permutation of the local indices.  It moves bit ``i`` of a pattern to
      bit ``sigma[i]`` and maps the schedule ``(pi, P)`` to ``(sigma o pi, P)``.
  danger profile ``m_d^b(E)``
      The number of extra data errors that turn the local error ``E`` on block
      ``b`` into an undetectable logical operator: ``M_d(H e_b(E), 1 + |E|)``,
      the Hamming distance from ``E`` to the nearest nontrivial logical.  It is
      a plain coset weight because the weight-4 gadgets never beat data errors
      (:func:`fixed_table_is_pure_data`).  A block alone is safe iff
      ``kappa_S(E) + m_d^b(E) >= d`` for every ``E``.
  type profile ``mu``
      The danger profile with its distance dependence removed,
      ``m_d^b - (d - 5)``, read in a reference labelling.  Only two exist, one
      for boundary and one for interior octagons
      (:mod:`twoflag.analysis.structure`).  ``5 - mu(E)`` is the toll a block
      requires for ``E`` at every distance.
  closed toll table ``hat_kappa``
      ``hat_kappa(E) = min_{E'} kappa(E') + |E + E'|``, also minimised over the
      complement of ``E``.  The exact verdict at every distance depends on a
      schedule only through this table (:func:`closed_table`).
"""
from __future__ import annotations

import gzip
import itertools
from functools import lru_cache
from pathlib import Path

import numpy as np

from ..codes import ColorCode, get_code
from ..schedule import N_DATA, N_PERMS, Schedule, all_placements
from ..tables import (KAPPA_UNCAPPED, base_kappa, block_keys, fixed_cost_table, fixed_generators,
                      schedule_kappa)

RESULTS = Path(__file__).resolve().parents[1] / "results"
N_PLACEMENTS = len(all_placements())
N_PATTERNS = 1 << N_DATA
ALL_ONES = N_PATTERNS - 1
PATTERNS = np.arange(N_PATTERNS, dtype=np.int64)

#: All permutations of 0..7 in lexicographic order, so the row index is the Lehmer rank.
PERMS: np.ndarray = np.array(list(itertools.permutations(range(N_DATA))), dtype=np.int8)

#: The identity permutation: as a CNOT order, local index g at slot g; as a relabelling, no change.
IDENTITY: tuple[int, ...] = tuple(range(N_DATA))

#: Cyclic order of the local labels around the octagon (listed-support convention).
OCTAGON_CYCLE: tuple[int, ...] = (0, 1, 3, 5, 7, 6, 4, 2)

# KAPPA_UNCAPPED (from twoflag.tables) is the cap handed to the core when the true
# toll is wanted.  No toll reaches it: a time pattern is the XOR of one ancilla
# fault per membership change along the 8 slots (at most 8 faults), which leaves
# at most 2 flags to pay for, so kappa <= 10.  twoflag.tables.kappa_table asserts
# it for every table computed with this cap, and base_tables() once more.


# ------------------------------------------------------------- permutations
# A permutation read as an 8-digit number in base 8.  The codes of PERMS are
# increasing because PERMS is in lexicographic order, so a rank is a lookup.
_DIGIT_WEIGHTS = N_DATA ** np.arange(N_DATA - 1, -1, -1, dtype=np.int64)
_PERM_CODES = PERMS.astype(np.int64) @ _DIGIT_WEIGHTS


def perm_rank(perms) -> np.ndarray:
    """Lehmer rank of one permutation, or of every permutation along the last axis of an array."""
    return np.searchsorted(_PERM_CODES, np.asarray(perms, dtype=np.int64) @ _DIGIT_WEIGHTS)


def pattern_action(sigma) -> np.ndarray:
    """Index array ``a`` with ``a[E] = sigma E`` (bit i of E moved to bit sigma[i])."""
    out = np.zeros(N_PATTERNS, dtype=np.int64)
    for i, target in enumerate(sigma):
        out |= ((PATTERNS >> i) & 1) << int(target)
    return out


@lru_cache(maxsize=1)
def all_pattern_actions() -> np.ndarray:
    """``(40320, 256)`` uint8: row r is ``pattern_action(PERMS[r])``."""
    out = np.zeros((N_PERMS, N_PATTERNS), dtype=np.uint8)
    for i in range(N_DATA):
        out |= (((PATTERNS[None, :] >> i) & 1) << PERMS[:, i:i + 1].astype(np.int64)).astype(np.uint8)
    return out


@lru_cache(maxsize=1)
def local_to_time_all() -> np.ndarray:
    """``(40320, 256)`` uint8: row r maps a local pattern E to its time pattern under ``PERMS[r]``.

    Row r equals ``twoflag.tables.permute_table(PATTERNS, PERMS[r])``.
    """
    out = np.zeros((N_PERMS, N_PATTERNS), dtype=np.uint8)
    for slot in range(N_DATA):
        out |= (((PATTERNS[None, :] >> PERMS[:, slot:slot + 1].astype(np.int64)) & 1) << slot).astype(np.uint8)
    return out


def popcount8(patterns) -> np.ndarray:
    return np.bitwise_count(np.asarray(patterns, dtype=np.uint64)).astype(np.int64)


def reduced_weight(patterns) -> np.ndarray:
    """Weight modulo the octagon: ``min(|E|, 8 - |E|)``."""
    weight = popcount8(patterns)
    return np.minimum(weight, N_DATA - weight)


# ------------------------------------------------------------- valid sets
@lru_cache(maxsize=None)
def load_valid(d: int) -> tuple[np.ndarray, np.ndarray]:
    """``(placement_ids, perm_ranks)`` of every valid schedule in ``results/d{d}_valid.csv.gz``."""
    lines = gzip.decompress((RESULTS / f"d{d}_valid.csv.gz").read_bytes()).decode().split("\n")
    rows = [line.split(",") for line in lines[1:] if line]  # columns: placement_id, legacy_config_index, pi
    placement_ids = np.array([int(row[0]) for row in rows], dtype=np.int64)
    digits = np.frombuffer("".join(row[2] for row in rows).encode(), dtype=np.uint8)
    return placement_ids, perm_rank(digits.reshape(-1, N_DATA) - ord("0"))


def valid_matrix(d: int) -> np.ndarray:
    """Boolean ``(954, 40320)`` matrix: entry ``[P, rank(pi)]`` is True iff valid at distance d."""
    valid = np.zeros((N_PLACEMENTS, N_PERMS), dtype=bool)
    placement_ids, ranks = load_valid(d)
    valid[placement_ids, ranks] = True
    return valid


# ------------------------------------------------------------- toll tables
@lru_cache(maxsize=1)
def base_tables() -> np.ndarray:
    """``(954, 256)`` int16: the uncapped base toll table ``kappa_{id,P}`` of every placement."""
    tables = np.array([base_kappa(placement, KAPPA_UNCAPPED) for placement in all_placements()], dtype=np.int16)
    assert tables.max() < KAPPA_UNCAPPED, "a toll reached KAPPA_UNCAPPED"
    return tables


def schedule_toll_table(schedule: Schedule) -> np.ndarray:
    """Uncapped ``kappa_S`` over local patterns."""
    return schedule_kappa(schedule, KAPPA_UNCAPPED)


def closed_table(table: np.ndarray) -> np.ndarray:
    """Closed toll table(s) ``hat_kappa`` (last axis = 256 patterns).

    ``hat_kappa(E) = min(min_{E'} kappa(E') + |E + E'|, same for the complement of E)``.
    The exact verdict depends on kappa only through ``hat_kappa``: a block
    move ``E'`` followed by the data errors ``E + E'`` is never cheaper in the
    global minimisation (data columns are generators of ``M_d``), and ``E``
    and its complement have the same (syndrome, parity) key.
    """
    closed = np.minimum(table, table[..., ALL_ONES - PATTERNS]).astype(np.int16)
    while True:
        previous = closed
        for bit in range(N_DATA):
            closed = np.minimum(closed, closed[..., PATTERNS ^ (1 << bit)] + 1)
        if np.array_equal(closed, previous):
            return closed


@lru_cache(maxsize=1)
def closed_base_tables() -> np.ndarray:
    """``hat_kappa`` of every placement's base table, ``(954, 256)``."""
    return closed_table(base_tables())


@lru_cache(maxsize=1)
def closed_table_classes() -> tuple[np.ndarray, np.ndarray]:
    """``(distinct rows of closed_base_tables(), index of each placement's row among them)``."""
    distinct, class_of_placement = np.unique(closed_base_tables(), axis=0, return_inverse=True)
    return distinct, class_of_placement.ravel()


def local_tables(base: np.ndarray, placement_ids: np.ndarray, ranks: np.ndarray) -> np.ndarray:
    """Local-pattern tables (uint8) of the schedules ``(placement_ids[i], PERMS[ranks[i]])``.

    ``base`` holds one table over time patterns per placement.
    """
    local_to_time = local_to_time_all()
    out = np.empty((len(placement_ids), N_PATTERNS), dtype=np.uint8)
    chunk = 1 << 16  # keeps the temporary index array at 128 MiB
    for start in range(0, len(placement_ids), chunk):
        rows = slice(start, start + chunk)
        out[rows] = base[placement_ids[rows, None], local_to_time[ranks[rows]].astype(np.intp)]
    return out


# ------------------------------------------------------------- danger profiles
def coset_weight_table(code: ColorCode, cap: int) -> np.ndarray:
    """Least number of data errors per state ``(syndrome << 1) | parity``, capped at ``cap``.

    A breadth-first search with the single-qubit errors as the only moves.  It
    is the data-only counterpart of :func:`twoflag.tables.fixed_cost_table`,
    whose moves also include the weight-4 gadget faults.
    """
    weight = np.full(1 << (code.r + 1), cap, dtype=np.uint8)
    weight[0] = 0
    single_qubit_states = [(code.syndrome(1 << q) << 1) | 1 for q in range(code.n)]
    for level in range(cap - 1):
        frontier = np.flatnonzero(weight == level)
        for state in single_qubit_states:
            reached = frontier ^ state
            weight[reached[weight[reached] > level + 1]] = level + 1
    return weight


def fixed_table_is_pure_data(code: ColorCode, cap: int) -> bool:
    """True iff the weight-4 gadget moves never beat plain data errors in ``M`` (so ``M`` = coset weight)."""
    coset_weight = coset_weight_table(code, cap)
    no_move_is_cheaper = all(int(coset_weight[state]) <= cost for state, cost in fixed_generators(code, cap).items())
    return no_move_is_cheaper and np.array_equal(coset_weight, fixed_cost_table(code, cap))


@lru_cache(maxsize=None)
def _fixed_cost_table(d: int) -> np.ndarray:
    return fixed_cost_table(get_code(d), d)


def danger_profile(d: int, block: int) -> np.ndarray:
    """``m_d^b(E)`` for every local pattern of weight-8 block ``block`` (row order of ``code.weight8``)."""
    code = get_code(d)
    # The completing data error has the syndrome of E and the opposite parity: together they are an odd,
    # undetectable error, i.e. a logical.  The parity is the lowest bit of the state key.
    completing_states = block_keys(code, code.weight8[block]) ^ 1
    return _fixed_cost_table(d)[completing_states].astype(np.int16)


def danger_profiles(d: int) -> list[np.ndarray]:
    """The danger profile of every weight-8 block of the distance-d code."""
    return [danger_profile(d, block) for block in range(len(get_code(d).weight8))]


def min_weight_data_error(d: int, syndrome: int, parity: int, max_weight: int) -> tuple[int, ...] | None:
    """A smallest set of data qubits with the given syndrome and parity (brute force up to ``max_weight``)."""
    code = get_code(d)
    qubit_syndromes = [code.syndrome(1 << q) for q in range(code.n)]
    for weight in range(max_weight + 1):
        if weight % 2 != parity:
            continue
        for qubits in itertools.combinations(range(code.n), weight):
            total = 0
            for q in qubits:
                total ^= qubit_syndromes[q]
            if total == syndrome:
                return qubits
    return None
