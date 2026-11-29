"""Structure of the valid sets: per-block conditions, block types, danger profiles.

Main facts established here (all exhaustive over the 954 x 8! space)

1. **Validity is local.**  A schedule preserves distance d iff every
   weight-8 block passes its own condition

       kappa_S(E) + m_d^b(E) >= d   for every local pattern E,

   i.e. multi-block witnesses never decide validity (:func:`per_block_pass`,
   :func:`local_rule_is_exact`).  A single-block witness is always a real bad
   set, so the conjunction is necessary; sufficiency is the computational
   statement checked against the exact sweep.

2. **Two block types.**  Up to a relabelling of the local indices, every
   block's danger profile is ``m_d^b = (d - 5) + mu_type o sigma_b^{-1}`` with
   ``mu_boundary`` = the D5 octagon profile and ``mu_interior`` = the profile of
   an octagon surrounded by the bulk (:func:`block_types`).  Hence the toll
   a block demands, ``d - m_d^b(E) = 5 - mu_type(sigma_b^{-1} E)``, does not
   depend on d.  The valid set at distance d is the intersection of a few
   "oriented type conditions"; the nesting D9 c D7 c D5 follows from the
   inclusion of these lists of conditions.

3. **Boundary-kernel certificate.**  For a pattern E write ``q_pi(E)`` for its
   boundary cost: the number of membership changes of E along the CNOT order
   (the cheapest way to make E from flagless suffix faults, minimised over the
   complement).  Then ``kappa(E) - q_pi(E)`` is the extra toll paid because
   cheap realisations must expose flags (the kernel/flag toll).  A schedule is
   valid iff every dangerous pattern gets ``kappa(E) >= 5 - mu(E)``
   (:func:`certificate`).
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass

import numpy as np

from ..codes import get_code
from ..schedule import Schedule, all_placements, flag_gaps
from .common import (N_PERMS, OCTAGON_CYCLE, PATTERNS, PERMS, closed_base_tables, danger_profiles,
                     local_to_time_all, pattern_action, popcount8, valid_matrix)

TYPE_NAMES = ("boundary", "interior")


# ===================================================================== per-block conditions
def block_minimum(d: int, block: int) -> np.ndarray:
    """``(954, 40320)`` int8: ``min_E kappa_S(E) + m_d^b(E)`` (capped at d) for every schedule.

    Uses the data-closed tables: ``min_E hat_kappa(E) + m(E)`` equals
    ``min_E kappa(E) + m(E)`` because m is 1-Lipschitz in the Hamming metric
    (m is a distance to a set) and complement-invariant.
    """
    m = danger_profiles(d)[block]
    tabs = closed_base_tables()
    uniq, inv = np.unique(tabs, axis=0, return_inverse=True)
    inv = inv.ravel()
    l2t = local_to_time_all().astype(np.intp)
    out = np.empty((len(uniq), N_PERMS), dtype=np.int8)
    for i, t in enumerate(uniq):
        out[i] = np.minimum((t[l2t] + m[None, :]).min(axis=1), d)
    return out[inv]


def per_block_pass(d: int) -> list[np.ndarray]:
    """Per block, the boolean ``(954, 40320)`` matrix of schedules passing that block's condition."""
    return [block_minimum(d, b) >= d for b in range(len(get_code(d).weight8))]


def local_rule_is_exact(d: int) -> bool:
    """True iff the conjunction of per-block conditions equals the exact valid set."""
    ok = np.logical_and.reduce(per_block_pass(d))
    return bool(np.array_equal(ok, valid_matrix(d)))


# ===================================================================== block types
@dataclass(frozen=True)
class BlockType:
    d: int
    block: int
    row: int
    type: str
    sigma: tuple[int, ...]  # m_d^b(E) = (d - 5) + mu_type(sigma^{-1} E)


def reference_profiles() -> dict[str, np.ndarray]:
    """``mu_boundary`` (D5 octagon) and ``mu_interior`` (D7 block 0, shifted by 2)."""
    return {"boundary": danger_profiles(5)[0], "interior": danger_profiles(7)[0] - 2}


def find_relabelling(target: np.ndarray, ref: np.ndarray) -> tuple[int, ...] | None:
    """A sigma with ``target(E) = ref(sigma^{-1} E)``, i.e. ``target(sigma F) = ref(F)``; None if none."""
    for p in PERMS:
        if np.array_equal(target[pattern_action(p)], ref):
            return tuple(int(x) for x in p)
    return None


def block_types(distances=(5, 7, 9)) -> list[BlockType]:
    refs = reference_profiles()
    out = []
    for d in distances:
        code = get_code(d)
        for b, m in enumerate(danger_profiles(d)):
            for name, ref in refs.items():
                s = find_relabelling(m - (d - 5), ref)
                if s is not None:
                    out.append(BlockType(d, b, code.weight8[b], name, s))
                    break
            else:
                raise AssertionError(f"block {b} of d={d} matches no reference profile")
    return out


# ===================================================================== danger profile table
def reduced_weight(E) -> np.ndarray:
    w = popcount8(E)
    return np.minimum(w, 8 - w)


def octagon_picture(E: int, cycle=OCTAGON_CYCLE) -> str:
    """The pattern as an 8-character string read around the octagon ('#' = in E, '.' = not)."""
    return "".join("#" if E >> lab & 1 else "." for lab in cycle)


def danger_table(profile: np.ndarray, group) -> list[dict]:
    """Patterns grouped into orbits of ``group``: representative, |E|, mu, size, required toll.

    Only patterns modulo complement are listed (E and its complement are the
    same local error up to the stabilizer).  ``required`` is ``5 - mu``: the
    toll a schedule must charge, at every distance, for a block of this type.
    """
    acts = [pattern_action(s) for s in group]
    seen = np.zeros(256, dtype=bool)
    rows = []
    for E in range(1, 255):
        if seen[E]:
            continue
        orb = {int(a[E]) for a in acts}
        orb |= {255 - x for x in orb}
        for x in orb:
            seen[x] = True
        rep = min((x for x in orb if bin(x).count("1") <= 4), key=lambda x: (bin(x).count("1"), x))
        rows.append({"rep": rep, "picture": octagon_picture(rep), "weight": bin(rep).count("1"),
                     "mu": int(profile[rep]), "n_patterns": len(orb) // 2, "required_toll": 5 - int(profile[rep])})
    rows.sort(key=lambda r: (r["mu"], r["weight"], r["rep"]))
    return rows


def danger_histogram(d: int) -> list[dict[int, int]]:
    """``m_d^b`` value histogram (over all 256 patterns) for every block."""
    return [dict(sorted(Counter(m.tolist()).items())) for m in danger_profiles(d)]


# ===================================================================== certificate
def boundary_cost(T) -> np.ndarray:
    """Number of membership changes of time pattern T (bit g = slot g), minimised over complement."""
    T = np.asarray(T, dtype=np.int64)
    shifted = (T << 1) & 0xFF  # bit g holds T_{g-1}, T_{-1} = 0
    q = popcount8(T ^ shifted)
    Tc = 255 - T
    qc = popcount8(Tc ^ ((Tc << 1) & 0xFF))
    return np.minimum(q, qc)


def certificate(schedule: Schedule, d: int, block: int = 0, max_required: int = 1) -> list[dict]:
    """The boundary-kernel certificate of one block: every pattern with required toll > max_required.

    Columns: pattern E, its octagon picture, mu = m_d - (d - 5), required toll
    5 - mu, kappa(E), boundary cost q_pi(E), kernel toll kappa - q and slack
    kappa - required (>= 0 for every pattern iff the block passes).
    """
    from ..tables import schedule_kappa

    m = danger_profiles(d)[block]
    kap = schedule_kappa(schedule, 13).astype(np.int64)
    T = np.zeros(256, dtype=np.int64)
    for g, loc in enumerate(schedule.pi):
        T |= ((PATTERNS >> loc) & 1) << g
    q = boundary_cost(T)
    rows = []
    for E in range(1, 256):
        if bin(E).count("1") > 4 or (bin(E).count("1") == 4 and E > 255 - E):
            continue
        k = int(min(kap[E], kap[255 - E]))
        req = d - int(m[E])
        if req <= max_required:
            continue
        rows.append({"E": E, "picture": octagon_picture(E), "mu": 5 - req, "required": req, "kappa": k,
                     "boundary_cost": int(q[E]), "kernel_toll": k - int(q[E]), "slack": k - req})
    rows.sort(key=lambda r: (r["slack"], -r["required"], r["E"]))
    return rows


# ===================================================================== description of a valid set
def covers_both_ends(placement: str) -> bool:
    """True iff some flag window starts in gap 0 or 1 and some flag window ends in gap 7 or 8.

    Every placement with a valid order at d = 5, 7 or 9 has this property
    (335 of the 954 placements do; 212 / 128 / 128 of them are used).
    """
    (s1, e1), (s2, e2) = flag_gaps(placement)
    return min(s1, s2) <= 1 and max(e1, e2) >= 7


def cyclic_shape(pi, cycle=OCTAGON_CYCLE) -> tuple[int, ...]:
    """The CNOT order as octagon positions, canonical under the dihedral group D8.

    Position of local label i is its index in ``cycle``.  The canonical form is
    the lexicographically smallest sequence over the 16 rotations/reflections.
    """
    pos = {lab: k for k, lab in enumerate(cycle)}
    seq = [pos[int(x)] for x in pi]
    forms = []
    for r in range(8):
        for sgn in (1, -1):
            forms.append(tuple((sgn * p + r) % 8 for p in seq))
    return min(forms)


def shape_string(shape) -> str:
    """Steps between consecutive octagon positions, e.g. '+1+1+2-3...' (mod 8, in -3..4)."""
    steps = []
    for a, b in zip(shape, shape[1:]):
        s = (b - a) % 8
        s = s - 8 if s > 4 else s
        steps.append(f"{s:+d}")
    return f"start {shape[0]}: " + " ".join(steps)


def describe_valid_set(d: int) -> dict:
    """Placement classes (identical valid-order sets) and cyclic CNOT-order shapes of the valid set."""
    V = valid_matrix(d)
    pl = all_placements()
    tabs = closed_base_tables()
    _, tclass = np.unique(tabs, axis=0, return_inverse=True)
    tclass = tclass.ravel()
    groups: dict[bytes, list[int]] = defaultdict(list)
    for p in np.flatnonzero(V.any(axis=1)):
        groups[V[p].tobytes()].append(int(p))
    classes = []
    for key, ps in groups.items():
        ranks = np.flatnonzero(V[ps[0]])
        shapes = Counter(cyclic_shape(PERMS[r]) for r in ranks)
        classes.append({
            "placements": [pl[p] for p in ps],
            "flag_gaps": sorted({flag_gaps(pl[p]) for p in ps}),
            "n_closed_tables": len({int(tclass[p]) for p in ps}),
            "n_orders": int(len(ranks)),
            "n_cyclic_shapes": len(shapes),
            "shape_multiplicity": dict(sorted(Counter(shapes.values()).items())),
        })
    classes.sort(key=lambda c: (-c["n_orders"], c["placements"][0]))
    all_ranks = np.flatnonzero(V.any(axis=0))
    shapes = Counter(cyclic_shape(PERMS[r]) for r in all_ranks)
    return {"d": d, "n_valid": int(V.sum()), "n_placements": int(V.any(axis=1).sum()),
            "n_orders": int(len(all_ranks)), "n_placement_classes": len(classes),
            "n_cyclic_shapes": len(shapes), "classes": classes,
            "shapes": [shape_string(s) for s in sorted(shapes)]}
