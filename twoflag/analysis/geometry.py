"""Planar coordinates of the 4.8.8 patches, derived from the check supports.

The truncated square (4.8.8) tiling has regular octagons centred on the
integer lattice and squares centred on the half-integer points.  The patch
coordinates are found by embedding the code into this tiling:

  * every weight-8 check goes to a whole octagon, its local labels in the
    cyclic order :data:`OCTAGON_CYCLE` (either orientation);
  * every weight-4 check goes either to a square or to four consecutive
    vertices of an octagon (a boundary "half octagon");
  * distinct qubits go to distinct vertices.

A depth-first search places the first octagon, then repeatedly the check with
the most already-placed qubits, trying every lattice face consistent with
them.  The search succeeds for d = 3, 5, 7, 9, which also confirms that the
listed local order of every weight-8 check runs around its octagon.  Boundary
weight-4 checks are drawn as true half octagons of the tiling, so the
hypotenuse of the triangle appears as a staircase rather than the straight
line of the usual stylised drawing.
"""
from __future__ import annotations

import itertools
import math
from dataclasses import dataclass
from functools import lru_cache

from ..codes import ColorCode, get_code
from .common import OCTAGON_CYCLE

H = 1.0 / (2.0 * (1.0 + math.sqrt(2.0)))  # half side of the regular octagon of width 1

#: A lattice vertex is identified by its coordinates times this factor, rounded to integers.
KEY_SCALE = 10_000

Vertex = tuple[int, int]


def _key(x: float, y: float) -> Vertex:
    return (round(x * KEY_SCALE), round(y * KEY_SCALE))


def _coordinates(vertex: Vertex) -> tuple[float, float]:
    return (vertex[0] / KEY_SCALE, vertex[1] / KEY_SCALE)


def octagon_vertices(i: int, j: int) -> list[Vertex]:
    """Vertices of the octagon centred at (i, j), counter-clockwise from angle 22.5 deg."""
    radius = math.hypot(0.5, H)
    angles = [math.radians(22.5 + 45 * k) for k in range(8)]
    return [_key(i + radius * math.cos(angle), j + radius * math.sin(angle)) for angle in angles]


def square_vertices(i: int, j: int) -> list[Vertex]:
    """Vertices of the square centred at (i + 1/2, j + 1/2), counter-clockwise."""
    cx, cy = i + 0.5, j + 0.5
    return [_key(cx + 0.5 - H, cy), _key(cx, cy + 0.5 - H), _key(cx - 0.5 + H, cy), _key(cx, cy - 0.5 + H)]


@dataclass(frozen=True)
class PatchLayout:
    code: ColorCode
    xy: tuple[tuple[float, float], ...]  # qubit -> (x, y)
    face_cycles: tuple[tuple[int, ...], ...]  # per check, qubits in cyclic order around the face


def _faces_near(vertex: Vertex, size: int) -> list[list[Vertex]]:
    """Lattice faces with ``size`` vertices (as ordered vertex lists) that contain ``vertex``.

    For size 4 these are the squares and the half octagons.
    """
    x, y = _coordinates(vertex)
    faces = []
    for i in range(math.floor(x) - 1, math.floor(x) + 3):
        for j in range(math.floor(y) - 1, math.floor(y) + 3):
            octagon = octagon_vertices(i, j)
            if size == 8:
                candidates = [octagon]
            else:
                half_octagons = [[octagon[(k + t) % 8] for t in range(4)] for k in range(8)]
                candidates = [square_vertices(i, j)] + half_octagons
            faces += [face for face in candidates if vertex in face]
    return faces


def _assignments(face: list[Vertex], labels: list[int], around_cycle: bool):
    """Bijections labels -> face vertices.

    With ``around_cycle`` the labels follow the face cycle from any start in
    either direction (16 options for an octagon); otherwise every bijection.
    """
    n = len(face)
    if around_cycle:
        for start in range(n):
            for direction in (1, -1):
                yield {label: face[(start + direction * t) % n] for t, label in enumerate(labels)}
    else:
        for arrangement in itertools.permutations(face):
            yield dict(zip(labels, arrangement))


def _qubits_in_placing_order(support: tuple[int, ...]) -> list[int]:
    """An octagon's qubits in cyclic order around it; a weight-4 check's qubits as listed."""
    return [support[i] for i in OCTAGON_CYCLE] if len(support) == 8 else list(support)


def _first_check_placements(code: ColorCode, first: int) -> list[dict[int, Vertex]]:
    """The placements of the first check to try: one for an octagon, every one for a weight-4 check (Steane)."""
    qubits = _qubits_in_placing_order(code.checks[first])
    octagon = octagon_vertices(0, 0)
    if code.weight8:
        return [dict(zip(qubits, octagon))]
    faces = [square_vertices(0, 0), octagon[:4]]
    return [dict(zip(qubits, arrangement)) for face in faces for arrangement in itertools.permutations(face)]


def _place_remaining(checks, position: dict[int, Vertex], placed: set[int]) -> bool:
    """Extend the partial embedding to all checks (depth first); False, leaving it unchanged, if impossible."""
    if len(placed) == len(checks):
        return True
    check = max((c for c in range(len(checks)) if c not in placed),
                key=lambda c: sum(q in position for q in checks[c]))
    anchors = [q for q in checks[check] if q in position]
    if not anchors:
        return False
    size = len(checks[check])
    occupied = set(position.values())
    for face in _faces_near(position[anchors[0]], size):
        if not all(position[q] in face for q in anchors):
            continue
        for assignment in _assignments(face, _qubits_in_placing_order(checks[check]), around_cycle=size == 8):
            if any(q in position and position[q] != vertex for q, vertex in assignment.items()):
                continue
            new = {q: vertex for q, vertex in assignment.items() if q not in position}
            if set(new.values()) & occupied or len(set(new.values())) != len(new):
                continue
            position.update(new)
            placed.add(check)
            if _place_remaining(checks, position, placed):
                return True
            placed.discard(check)
            for q in new:
                del position[q]
    return False


def _cycle_around_centroid(support, xy) -> tuple[int, ...]:
    """The qubits of a check sorted by angle around the centroid of the check."""
    cx = sum(xy[q][0] for q in support) / len(support)
    cy = sum(xy[q][1] for q in support) / len(support)
    return tuple(sorted(support, key=lambda q: math.atan2(xy[q][1] - cy, xy[q][0] - cx)))


@lru_cache(maxsize=None)
def patch_layout(d: int) -> PatchLayout:
    """Embed the distance-d code into the 4.8.8 tiling (see the module docstring)."""
    code = get_code(d)
    first = code.weight8[0] if code.weight8 else 0
    for position in _first_check_placements(code, first):
        if _place_remaining(code.checks, position, {first}):
            break
    else:
        raise RuntimeError(f"could not embed the d={d} patch into the 4.8.8 tiling")
    xy = tuple(_coordinates(position[q]) for q in range(code.n))
    return PatchLayout(code, xy, tuple(_cycle_around_centroid(support, xy) for support in code.checks))
