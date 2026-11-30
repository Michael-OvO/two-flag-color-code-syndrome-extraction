"""Structure of the valid sets: per-block conditions, block types, certificates.

Three facts, each checked exhaustively over the 954 x 8! schedules (the
numbers are pinned in ``tests/analysis/test_structure.py``).  The vocabulary is
defined in :mod:`twoflag.analysis.common`.

1. **Validity is local.**  A schedule preserves distance d iff every weight-8
   block passes its own condition

       kappa_S(E) + m_d^b(E) >= d   for every local pattern E,

   i.e. bad sets that span several blocks never decide validity
   (:func:`per_block_pass`, :func:`local_rule_is_exact`).  A single-block
   witness is always a real bad set, so the conjunction is necessary;
   sufficiency is the computational statement checked against the exact sweep.

2. **Two block types.**  Every block's danger profile is
   ``m_d^b(E) = (d - 5) + mu_type(sigma_b^{-1} E)`` for a relabelling
   ``sigma_b`` and one of two type profiles: ``mu_boundary`` (the D5 octagon)
   or ``mu_interior`` (an octagon surrounded by the bulk); see
   :func:`block_types`.  Hence the toll a block requires,
   ``d - m_d^b(E) = 5 - mu_type(sigma_b^{-1} E)``, does not depend on d, and
   the valid set at distance d is the intersection of a few "oriented type
   conditions".  The nesting D9 c D7 c D5 follows from the inclusion of these
   lists of conditions.

3. **Boundary-kernel certificate.**  The boundary cost ``q_pi(E)`` of a
   pattern is the number of membership changes of E along the CNOT order,
   minimised over the complement: the cheapest way to make E from ancilla
   faults when flags are ignored.  ``kappa(E) - q_pi(E)`` is the extra toll
   paid because cheap realisations expose flags.  :func:`certificate` lists,
   for one block, every pattern with its required toll, its toll and the
   slack between them; the block passes iff no slack is negative.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from ..codes import get_code
from ..schedule import N_DATA, N_PERMS, Schedule, all_placements, flag_gaps
from ..tables import permute_table
from .common import (ALL_ONES, N_PATTERNS, OCTAGON_CYCLE, PATTERNS, PERMS, all_pattern_actions, closed_table_classes,
                     danger_profile, danger_profiles, local_to_time_all, pattern_action, popcount8,
                     schedule_toll_table, valid_matrix)

#: Type profiles are normalised to distance 5, the smallest code with an octagon.
REFERENCE_DISTANCE = 5


# ===================================================================== per-block conditions
@lru_cache(maxsize=None)
def _minimum_per_table_class(profile_bytes: bytes) -> np.ndarray:
    """``(n_classes, 40320)`` int8: ``min_E hat_kappa(E) + profile(E)`` per closed-table class and CNOT order.

    The profile arrives as the bytes of an int16 array, so that blocks with
    equal profiles share one cached result.
    """
    profile = np.frombuffer(profile_bytes, dtype=np.int16)
    distinct_tables, _ = closed_table_classes()
    local_to_time = local_to_time_all().astype(np.intp)
    minimum = np.empty((len(distinct_tables), N_PERMS), dtype=np.int8)
    for i, table in enumerate(distinct_tables):
        minimum[i] = (table[local_to_time] + profile[None, :]).min(axis=1)
    return minimum


def block_minimum(d: int, block: int) -> np.ndarray:
    """``(954, 40320)`` int8: ``min_E kappa_S(E) + m_d^b(E)`` (capped at d) for every schedule.

    Computed from the closed tables: ``min_E hat_kappa(E) + m(E)`` equals
    ``min_E kappa(E) + m(E)`` because m is a distance to a set (1-Lipschitz in
    the Hamming metric) and complement-invariant.  The constant ``d - 5`` is
    taken out of the minimum, so blocks at different distances whose profiles
    differ only by that constant are computed once.
    """
    shift = d - REFERENCE_DISTANCE
    per_class = _minimum_per_table_class(block_type_profile(d, block).tobytes())
    _, class_of_placement = closed_table_classes()
    return np.minimum(per_class + shift, d).astype(np.int8)[class_of_placement]


def per_block_pass(d: int) -> list[np.ndarray]:
    """Per block, the boolean ``(954, 40320)`` matrix of schedules passing that block's condition."""
    return [block_minimum(d, block) >= d for block in range(len(get_code(d).weight8))]


def local_rule_is_exact(d: int) -> bool:
    """True iff the conjunction of the per-block conditions equals the exact valid set."""
    passes_every_block = np.logical_and.reduce(per_block_pass(d))
    return bool(np.array_equal(passes_every_block, valid_matrix(d)))


# ===================================================================== block types
@dataclass(frozen=True)
class BlockType:
    d: int
    block: int  # index among the weight-8 checks
    row: int  # check row in the code
    type: str  # "boundary" or "interior"
    sigma: tuple[int, ...]  # m_d^b(E) = (d - 5) + mu_type(sigma^{-1} E)


def block_type_profile(d: int, block: int) -> np.ndarray:
    """``m_d^b - (d - 5)``: the type profile of a block, in the block's own labelling."""
    return danger_profile(d, block) - (d - REFERENCE_DISTANCE)


def type_profiles() -> dict[str, np.ndarray]:
    """The two type profiles: ``mu_boundary`` (the D5 octagon) and ``mu_interior`` (D7 block 0)."""
    return {"boundary": block_type_profile(5, 0), "interior": block_type_profile(7, 0)}


def find_relabelling(target: np.ndarray, reference: np.ndarray) -> tuple[int, ...] | None:
    """The first sigma (in rank order) with ``target(sigma E) = reference(E)`` for all E; None if there is none."""
    matches = np.flatnonzero((target[all_pattern_actions()] == reference).all(axis=1))
    return tuple(int(x) for x in PERMS[matches[0]]) if len(matches) else None


def block_types(distances=(5, 7, 9)) -> list[BlockType]:
    """The type and relabelling of every weight-8 block of the given codes."""
    references = type_profiles()
    out = []
    for d in distances:
        code = get_code(d)
        for block, row in enumerate(code.weight8):
            profile = block_type_profile(d, block)
            for name, reference in references.items():
                sigma = find_relabelling(profile, reference)
                if sigma is not None:
                    out.append(BlockType(d, block, row, name, sigma))
                    break
            else:
                raise AssertionError(f"block {block} of d={d} matches no type profile")
    return out


# ===================================================================== danger profile tables
def octagon_picture(pattern: int, cycle=OCTAGON_CYCLE) -> str:
    """The pattern as an 8-character string read around the octagon ('#' = in E, '.' = not)."""
    return "".join("#" if pattern >> label & 1 else "." for label in cycle)


def danger_table(type_profile: np.ndarray, group) -> list[dict]:
    """Patterns grouped into orbits of ``group``: representative, |E|, mu, size, required toll.

    Only patterns modulo complement are listed.  ``required_toll`` is
    ``5 - mu``: the toll a schedule must charge, at every distance, for a
    block of this type.
    """
    actions = [pattern_action(sigma) for sigma in group]
    listed = np.zeros(N_PATTERNS, dtype=bool)
    rows = []
    for pattern in range(1, ALL_ONES):
        if listed[pattern]:
            continue
        orbit = {int(action[pattern]) for action in actions}
        orbit |= {ALL_ONES - x for x in orbit}
        listed[list(orbit)] = True
        rep = min((x for x in orbit if x.bit_count() <= N_DATA // 2), key=lambda x: (x.bit_count(), x))
        mu = int(type_profile[rep])
        rows.append({"rep": rep, "picture": octagon_picture(rep), "weight": rep.bit_count(), "mu": mu,
                     "n_patterns": len(orbit) // 2, "required_toll": REFERENCE_DISTANCE - mu})
    rows.sort(key=lambda row: (row["mu"], row["weight"], row["rep"]))
    return rows


def danger_histogram(d: int) -> list[dict[int, int]]:
    """``m_d^b`` value histogram (over all 256 patterns) for every block."""
    return [dict(sorted(Counter(profile.tolist()).items())) for profile in danger_profiles(d)]


# ===================================================================== certificate
def boundary_cost(time_patterns) -> np.ndarray:
    """Number of membership changes along the time slots (bit g = slot g), minimised over the complement."""

    def changes(t):  # bit g of t << 1 holds T_{g-1}, with T_{-1} = 0
        return popcount8(t ^ ((t << 1) & ALL_ONES))

    t = np.asarray(time_patterns, dtype=np.int64)
    return np.minimum(changes(t), changes(ALL_ONES - t))


def _complement_representatives() -> list[int]:
    """One nonzero pattern of each pair {E, complement of E}: the lighter one, or the smaller of two weight-4 ones."""
    half = N_DATA // 2
    return [E for E in range(1, N_PATTERNS)
            if E.bit_count() < half or (E.bit_count() == half and E < ALL_ONES - E)]


def certificate(schedule: Schedule, d: int, block: int = 0, max_required: int = 1) -> list[dict]:
    """The boundary-kernel certificate of one block: every pattern with required toll > ``max_required``.

    Columns: pattern E, its octagon picture, mu = m_d - (d - 5), required toll
    5 - mu, kappa(E), boundary cost q_pi(E), kernel toll kappa - q and slack
    kappa - required (>= 0 for every pattern iff the block passes).
    """
    danger = danger_profile(d, block)
    toll = schedule_toll_table(schedule).astype(np.int64)
    boundary = boundary_cost(permute_table(PATTERNS, schedule.pi))  # the permuted identity is the time pattern
    rows = []
    for E in _complement_representatives():
        kappa = int(min(toll[E], toll[ALL_ONES - E]))
        required = d - int(danger[E])
        if required <= max_required:
            continue
        rows.append({"E": E, "picture": octagon_picture(E), "mu": REFERENCE_DISTANCE - required,
                     "required": required, "kappa": kappa, "boundary_cost": int(boundary[E]),
                     "kernel_toll": kappa - int(boundary[E]), "slack": kappa - required})
    rows.sort(key=lambda row: (row["slack"], -row["required"], row["E"]))
    return rows


# ===================================================================== description of a valid set
def covers_both_ends(placement: str) -> bool:
    """True iff some flag window starts in gap 0 or 1 and some flag window ends in gap 7 or 8.

    Every placement with a valid order at d = 5, 7 or 9 has this property.
    """
    (start1, end1), (start2, end2) = flag_gaps(placement)
    return min(start1, start2) <= 1 and max(end1, end2) >= N_DATA - 1


def cyclic_shape(pi, cycle=OCTAGON_CYCLE) -> tuple[int, ...]:
    """The CNOT order as octagon positions, canonical under the dihedral group D8.

    The position of local label i is its index in ``cycle``.  The canonical
    form is the lexicographically smallest sequence over the 16 rotations and
    reflections.
    """
    position = {label: k for k, label in enumerate(cycle)}
    sequence = [position[int(label)] for label in pi]
    return min(tuple((sign * p + rotation) % N_DATA for p in sequence)
               for rotation in range(N_DATA) for sign in (1, -1))


def shape_string(shape) -> str:
    """Steps between consecutive octagon positions, e.g. '+1 +1 +2 -3 ...' (mod 8, in -3..4)."""
    steps = []
    for a, b in zip(shape, shape[1:]):
        step = (b - a) % N_DATA
        steps.append(f"{step - N_DATA if step > N_DATA // 2 else step:+d}")
    return f"start {shape[0]}: " + " ".join(steps)


def describe_valid_set(d: int) -> dict:
    """Placement classes (placements with identical valid-order sets) and cyclic CNOT-order shapes."""
    valid = valid_matrix(d)
    placements = all_placements()
    _, table_class = closed_table_classes()
    members_by_order_set: dict[bytes, list[int]] = defaultdict(list)
    for p in np.flatnonzero(valid.any(axis=1)):
        members_by_order_set[valid[p].tobytes()].append(int(p))
    classes = []
    for members in members_by_order_set.values():
        ranks = np.flatnonzero(valid[members[0]])
        shape_counts = Counter(cyclic_shape(PERMS[r]) for r in ranks)
        classes.append({
            "placements": [placements[p] for p in members],
            "flag_gaps": sorted({flag_gaps(placements[p]) for p in members}),
            "n_closed_tables": len({int(table_class[p]) for p in members}),
            "n_orders": int(len(ranks)),
            "n_cyclic_shapes": len(shape_counts),
            "shape_multiplicity": dict(sorted(Counter(shape_counts.values()).items())),
        })
    classes.sort(key=lambda c: (-c["n_orders"], c["placements"][0]))
    used_ranks = np.flatnonzero(valid.any(axis=0))
    shapes = sorted({cyclic_shape(PERMS[r]) for r in used_ranks})
    return {"d": d, "n_valid": int(valid.sum()), "n_placements": int(valid.any(axis=1).sum()),
            "n_orders": int(len(used_ranks)), "n_placement_classes": len(classes),
            "n_cyclic_shapes": len(shapes), "classes": classes,
            "shapes": [shape_string(shape) for shape in shapes]}
