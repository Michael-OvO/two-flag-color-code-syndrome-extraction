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


def _key(x: float, y: float) -> tuple[int, int]:
    return (round(x * 10000), round(y * 10000))


def octagon_vertices(i: int, j: int) -> list[tuple[int, int]]:
    """Vertex keys of the octagon centred at (i, j), counter-clockwise from angle 22.5 deg."""
    r = math.hypot(0.5, H)
    return [_key(i + r * math.cos(math.radians(22.5 + 45 * k)), j + r * math.sin(math.radians(22.5 + 45 * k)))
            for k in range(8)]


def square_vertices(i: int, j: int) -> list[tuple[int, int]]:
    """Vertex keys of the square centred at (i + 1/2, j + 1/2), counter-clockwise."""
    cx, cy = i + 0.5, j + 0.5
    return [_key(cx + 0.5 - H, cy), _key(cx, cy + 0.5 - H), _key(cx - 0.5 + H, cy), _key(cx, cy - 0.5 + H)]


@dataclass(frozen=True)
class PatchLayout:
    code: ColorCode
    xy: tuple[tuple[float, float], ...]  # qubit -> (x, y)
    face_cycles: tuple[tuple[int, ...], ...]  # per check, qubits in cyclic order around the face


def _faces_near(vertex: tuple[int, int], size: int) -> list[list[tuple[int, int]]]:
    """Lattice faces (as ordered vertex lists) of the given size containing ``vertex``."""
    x, y = vertex[0] / 10000, vertex[1] / 10000
    out = []
    for i in range(math.floor(x) - 1, math.floor(x) + 3):
        for j in range(math.floor(y) - 1, math.floor(y) + 3):
            if size == 8:
                v = octagon_vertices(i, j)
                if vertex in v:
                    out.append(v)
            else:
                s = square_vertices(i, j)
                if vertex in s:
                    out.append(s)
                v = octagon_vertices(i, j)
                for k in range(8):
                    half = [v[(k + t) % 8] for t in range(4)]
                    if vertex in half:
                        out.append(half)
    return out


def _cyclic_assignments(face: list, labels: list[int], cyclic: bool):
    """Bijections labels -> face vertices; octagon labels follow the face cycle (16 options)."""
    n = len(face)
    if cyclic:
        for start in range(n):
            for sgn in (1, -1):
                yield {lab: face[(start + sgn * t) % n] for t, lab in enumerate(labels)}
    else:
        for perm in itertools.permutations(face):
            yield dict(zip(labels, perm))


@lru_cache(maxsize=None)
def patch_layout(d: int) -> PatchLayout:
    """Embed the distance-d code into the 4.8.8 tiling (see module docstring)."""
    code = get_code(d)
    checks = code.checks
    first = code.weight8[0] if code.weight8 else 0
    pos: dict[int, tuple[int, int]] = {}

    def ordered(c):
        sup = checks[c]
        return [sup[i] for i in OCTAGON_CYCLE] if len(sup) == 8 else list(sup)

    if code.weight8:
        starts = [dict(zip(ordered(first), octagon_vertices(0, 0)))]
    else:  # Steane: the first check is a square or a half octagon, in any order
        v = octagon_vertices(0, 0)
        templates = [square_vertices(0, 0), [v[t] for t in range(4)]]
        starts = [dict(zip(ordered(first), perm)) for t in templates for perm in itertools.permutations(t)]
    done = {first}

    def rec() -> bool:
        if len(done) == len(checks):
            return True
        c = max((c for c in range(len(checks)) if c not in done),
                key=lambda c: sum(q in pos for q in checks[c]))
        placed = [q for q in checks[c] if q in pos]
        if not placed:
            return False
        size = len(checks[c])
        used = set(pos.values())
        for face in _faces_near(pos[placed[0]], size):
            if not all(pos[q] in face for q in placed):
                continue
            for amap in _cyclic_assignments(face, ordered(c), size == 8):
                if any(q in pos and pos[q] != v for q, v in amap.items()):
                    continue
                new = {q: v for q, v in amap.items() if q not in pos}
                if set(new.values()) & used or len(set(new.values())) != len(new):
                    continue
                pos.update(new)
                done.add(c)
                if rec():
                    return True
                done.discard(c)
                for q in new:
                    del pos[q]
        return False

    for start in starts:
        pos.clear()
        pos.update(start)
        if rec():
            break
    if len(pos) != code.n or len(done) != len(checks):
        raise RuntimeError(f"could not embed the d={d} patch into the 4.8.8 tiling")
    xy = tuple((pos[q][0] / 10000, pos[q][1] / 10000) for q in range(code.n))
    cycles = []
    for sup in checks:
        cx = sum(xy[q][0] for q in sup) / len(sup)
        cy = sum(xy[q][1] for q in sup) / len(sup)
        cycles.append(tuple(sorted(sup, key=lambda q: math.atan2(xy[q][1] - cy, xy[q][0] - cx))))
    return PatchLayout(code, xy, tuple(cycles))
