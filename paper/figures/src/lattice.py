"""The 4.8.8 patches as drawings: coordinates, faces, colours, boundaries, and their checks.

The coordinates come from :func:`twoflag.analysis.geometry.patch_layout`, which
embeds the check supports of :mod:`twoflag.codes` into the regular 4.8.8
tiling (regular octagons centred on the integer lattice, squares on the
half-integer points).  That embedding is unique up to the position of the
qubits that lie in a single check (the three corners of the triangle): such a
qubit can sit at either end of its half octagon.  Among these choices
:func:`patch` takes the one with the smallest convex hull, which makes the
hypotenuse a straight line.

:func:`patch` returns a :class:`Patch` and :func:`verify` checks it:

  * every polygon drawn is a check of the code, with the same qubits, and every
    check and every qubit is drawn;
  * every polygon is a regular octagon, a square, or four consecutive vertices
    of a regular octagon of the tiling (a half octagon);
  * the face colouring is a proper 3-colouring (two checks that share a qubit
    never have the same colour), squares red, octagons green and blue;
  * the boundary splits at the three corner qubits into three sides, and the
    checks along each side have exactly two colours (the side has the third);
  * the local labels 0..7 of every weight-8 check sit at the same eight
    directions around the octagon, for every octagon of every distance.
"""
from __future__ import annotations

import itertools
import math
from dataclasses import dataclass
from functools import lru_cache

import pubstyle  # noqa: F401  (puts the repository root on sys.path)
from twoflag.analysis import geometry
from twoflag.analysis.common import OCTAGON_CYCLE
from twoflag.codes import ColorCode, get_code

H = geometry.H
RADIUS = math.hypot(0.5, H)  # circumradius of the octagons
SIDE = 2 * H  # edge length of the tiling
EPS = 2e-4  # coordinates are rounded to 1e-4 by the geometry module

#: Direction (degrees) of local label i seen from the centre of its octagon; filled in by verify().
LABEL_ANGLE: dict[int, float] = {}


@dataclass(frozen=True)
class Patch:
    d: int
    code: ColorCode
    xy: tuple[tuple[float, float], ...]  # qubit -> (x, y)
    cycles: tuple[tuple[int, ...], ...]  # per check: its qubits in cyclic order around the face
    kinds: tuple[str, ...]  # per check: "octagon", "square" or "half"
    centres: tuple[tuple[float, float], ...]  # per check: centre of its tiling face
    colours: tuple[str, ...]  # per check: "r", "g" or "b"
    corners: tuple[int, ...]  # qubits in exactly one check
    sides: tuple[tuple[str, tuple[tuple[int, int], ...]], ...]  # (colour, boundary edges) per side


def _hull_area(points) -> float:
    points = sorted(set(points))

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    def half(sequence):
        chain = []
        for p in sequence:
            while len(chain) >= 2 and cross(chain[-2], chain[-1], p) <= 0:
                chain.pop()
            chain.append(p)
        return chain[:-1]

    hull = half(points) + half(reversed(points))
    return 0.5 * abs(sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(hull, hull[1:] + hull[:1])))


def _corner_alternatives(code: ColorCode, xy, q: int) -> list[tuple[float, float]]:
    """Positions that qubit ``q`` (in a single weight-4 check) can take: its check stays a face of the tiling."""
    (check,) = [c for c, support in enumerate(code.checks) if q in support]
    others = [geometry._key(*xy[p]) for p in code.checks[check] if p != q]
    occupied = {geometry._key(*xy[p]) for p in range(code.n) if p != q}
    options = set()
    for face in geometry._faces_near(others[0], 4):
        if all(vertex in face for vertex in others):
            (free,) = [vertex for vertex in face if vertex not in others]
            if free not in occupied:
                options.add(geometry._coordinates(free))
    return sorted(options)


def _face_kind(points) -> tuple[str, tuple[float, float]]:
    """Kind and tiling-face centre of a polygon given by its vertices in cyclic order; raises if it is no face."""
    n = len(points)
    cx = sum(p[0] for p in points) / n
    cy = sum(p[1] for p in points) / n
    edges = [math.dist(points[k], points[(k + 1) % n]) for k in range(n)]
    if n == 8:
        centre = (round(cx), round(cy))
        assert all(abs(math.dist(p, centre) - RADIUS) < EPS for p in points), "not a regular octagon"
        assert all(abs(e - SIDE) < EPS for e in edges), "octagon edges"
        return "octagon", (float(centre[0]), float(centre[1]))
    assert n == 4
    if all(abs(e - SIDE) < EPS for e in edges):
        centre = (round(cx - 0.5) + 0.5, round(cy - 0.5) + 0.5)
        assert all(abs(math.dist(p, centre) - (0.5 - H)) < EPS for p in points), "not a square of the tiling"
        return "square", centre
    # half octagon: three tiling edges and one chord, all four vertices on one octagon of the tiling
    assert sorted(abs(e - SIDE) < EPS for e in edges) == [False, True, True, True], "not a half octagon"
    for i in range(math.floor(cx) - 1, math.floor(cx) + 3):
        for j in range(math.floor(cy) - 1, math.floor(cy) + 3):
            if all(abs(math.dist(p, (i, j)) - RADIUS) < EPS for p in points):
                return "half", (float(i), float(j))
    raise AssertionError("four points that are not on one octagon of the tiling")


@lru_cache(maxsize=None)
def patch(d: int) -> Patch:
    layout = geometry.patch_layout(d)
    code = layout.code
    xy = list(layout.xy)
    degree = [sum(q in support for support in code.checks) for q in range(code.n)]
    corners = tuple(q for q in range(code.n) if degree[q] == 1)
    # corner qubits: the choice with the smallest convex hull
    options = [_corner_alternatives(code, xy, q) for q in corners]
    best = None
    for choice in itertools.product(*options):
        trial = list(xy)
        for q, position in zip(corners, choice):
            trial[q] = position
        if len(set(trial)) != code.n:
            continue
        area = _hull_area(trial)
        if best is None or area < best[0] - 1e-9:
            best = (area, trial)
    xy = best[1]
    cycles = tuple(geometry._cycle_around_centroid(support, xy) for support in code.checks)
    kinds, centres, colours = [], [], []
    for cycle in cycles:
        kind, centre = _face_kind([xy[q] for q in cycle])
        kinds.append(kind)
        centres.append(centre)
        colours.append("r" if kind == "square" else "gb"[int(round(centre[0] + centre[1])) % 2])
    # boundary: edges that lie in exactly one face
    edge_faces: dict[frozenset, list[int]] = {}
    for check, cycle in enumerate(cycles):
        for a, b in zip(cycle, cycle[1:] + cycle[:1]):
            edge_faces.setdefault(frozenset((a, b)), []).append(check)
    boundary = {edge: faces[0] for edge, faces in edge_faces.items() if len(faces) == 1}
    neighbours: dict[int, list[int]] = {}
    for edge in boundary:
        a, b = tuple(edge)
        neighbours.setdefault(a, []).append(b)
        neighbours.setdefault(b, []).append(a)
    assert all(len(v) == 2 for v in neighbours.values()), "the boundary is not a simple cycle"
    walk = [corners[0], neighbours[corners[0]][0]]
    while walk[-1] != walk[0]:
        a, b = neighbours[walk[-1]]
        walk.append(a if a != walk[-2] else b)
    assert len(walk) - 1 == len(boundary), "the boundary is not one cycle"
    sides = []
    current: list[tuple[int, int]] = []
    for a, b in zip(walk, walk[1:]):
        current.append((a, b))
        if b in corners:
            face_colours = {colours[boundary[frozenset(edge)]] for edge in current}
            (missing,) = set("rgb") - face_colours if len(face_colours) == 2 else (None,)
            sides.append((missing, tuple(current)))
            current = []
    return Patch(d, code, tuple(xy), cycles, tuple(kinds), tuple(centres), tuple(colours), corners, tuple(sides))


def verify(distances=(5, 7, 9)) -> dict:
    """Run every check of the module docstring; return the facts found (raises AssertionError otherwise)."""
    facts: dict = {}
    label_angles = None
    for d in distances:
        p = patch(d)
        code = p.code
        assert code is get_code(d) or code == get_code(d)
        # polygons == checks, all qubits drawn at distinct points
        assert len(p.cycles) == code.r
        for check, cycle in enumerate(p.cycles):
            assert sorted(cycle) == sorted(code.checks[check]), f"polygon {check} is not the check support"
        assert set(itertools.chain.from_iterable(p.cycles)) == set(range(code.n)), "a qubit is not drawn"
        assert len(set(p.xy)) == code.n
        min_distance = min(math.dist(a, b) for a, b in itertools.combinations(p.xy, 2))
        assert abs(min_distance - SIDE) < EPS, "two qubits closer than a tiling edge"
        # face shapes are checked in _face_kind; here: counts, and no two checks on the same tiling face
        assert len(set(zip(p.kinds, p.centres))) == code.r, "two checks drawn on the same face"
        assert [k == "octagon" for k in p.kinds] == [len(s) == 8 for s in code.checks]
        # proper 3-colouring: checks sharing a qubit have different colours
        for a, b in itertools.combinations(range(code.r), 2):
            if set(code.checks[a]) & set(code.checks[b]):
                assert p.colours[a] != p.colours[b], f"checks {a} and {b} share a qubit and a colour"
        assert all(p.colours[c] == "r" for c in range(code.r) if p.kinds[c] == "square")
        assert all(p.colours[c] in "gb" for c in range(code.r) if p.kinds[c] != "square")
        # every qubit sees each colour at most once; interior qubits see all three
        for q in range(code.n):
            seen = [p.colours[c] for c in range(code.r) if q in code.checks[c]]
            assert len(seen) == len(set(seen)) and 1 <= len(seen) <= 3
        # three corners, three sides of three different colours
        assert len(p.corners) == 3
        assert sorted(colour for colour, _ in p.sides) == ["b", "g", "r"], f"sides {[c for c, _ in p.sides]}"
        # local labels: same direction on every octagon
        for row in code.weight8:
            cx, cy = p.centres[row]
            angles = tuple(round(math.degrees(math.atan2(p.xy[q][1] - cy, p.xy[q][0] - cx)) % 360, 1)
                           for q in code.checks[row])
            if label_angles is None:
                label_angles = angles
            assert angles == label_angles, f"d={d} row {row}: local labels are oriented differently"
            around = sorted(range(8), key=lambda i: angles[i])
            start = around.index(OCTAGON_CYCLE[0])
            assert tuple(around[start:] + around[:start]) in (OCTAGON_CYCLE, (OCTAGON_CYCLE[0],) + OCTAGON_CYCLE[:0:-1])
        side_colour_of = {}
        for colour, edges in p.sides:
            xs = [p.xy[q][0] for edge in edges for q in edge]
            ys = [p.xy[q][1] for edge in edges for q in edge]
            sums = [x + y for x, y in zip(xs, ys)]
            spread = {"vertical": max(xs) - min(xs), "horizontal": max(ys) - min(ys), "diagonal": max(sums) - min(sums)}
            side_colour_of[min(spread, key=spread.get)] = (colour, round(min(spread.values()), 4))
        facts[d] = {
            "n": code.n, "checks": code.r, "octagons": len(code.weight8),
            "squares": p.kinds.count("square"), "half_octagons": p.kinds.count("half"),
            "colour_counts": {c: p.colours.count(c) for c in "rgb"},
            "corner_qubits": list(p.corners),
            "boundary_edges": sum(len(edges) for _, edges in p.sides),
            "sides": {name: {"colour": colour, "deviation_from_straight_line": spread}
                      for name, (colour, spread) in side_colour_of.items()},
        }
    LABEL_ANGLE.update({i: angle for i, angle in enumerate(label_angles)})
    facts["local_label_angle_deg"] = dict(LABEL_ANGLE)
    return facts


if __name__ == "__main__":
    import json

    print(json.dumps(verify(), indent=1))
