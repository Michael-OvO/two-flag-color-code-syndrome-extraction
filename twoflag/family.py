"""Generator of the triangular 4.8.8 color-code family D3, D5, D7, D9, D11, ...

This module exists to *derive and check* the literal check tables of
``twoflag/codes.py``; nothing at run time uses it.  The tests
(``tests/twoflag/test_family.py``) assert that

* it reproduces the hand-written D3, D5, D7 and D9 tables of ``codes.py``
  exactly (same rows, same row order, same qubit order inside every row);
* the D11 table of ``codes.py`` (and the literal copy in
  ``certify/certcheck.cpp``) is ``rows(11)``;
* every weight-8 row lists its octagon's vertices in the same geometric order,
  vertex 0..7 of the coordinate description in ``experiments/beyond_d9``
  (octagon (i, j) has vertex k at 10 (i, j) + OFF[k]).  So "local index i" of a
  weight-8 check, which is what a schedule's pi refers to, means the same
  vertex of the octagon on every check of every member of the family.

Construction (a cleaned copy of ``experiments/d11/src/gen488.py``).  Squares
``sq(k, j)``, k >= 0, 0 <= j <= k, have vertices R, T, B, L.  Qubits are
numbered layer by layer:

* layer 0: R, T, B, L of sq(0, 0);
* layer 2k - 1 (k >= 1): R, T of sq(k, j) for j = 0..k;
* layer 2k (k >= 1): B, L of sq(k, j) for j = 0..k.

The code of distance d = 2t + 1 has layers 0 .. 2t - 2 complete and layer
2t - 1 without one corner qubit (R of sq(t, 0) if t is even, T of sq(t, t) if
t is odd).  Its faces are the squares sq(k, j), k <= t - 1; the octagons
oct(a, b), a + b <= t - 2; the half octagons of the right leg ("right", b even),
of the top leg ("top", a odd) and of the hypotenuse ("hyp", a, b), a + b = t - 1.
Every support is listed in increasing qubit order.

Coordinates: sq(k, j) is centred at 10 (-j, -(k - j)) + (5, 5), and its
vertices R, T, B, L are offset by (3, 0), (0, 3), (0, -3), (-3, 0); oct(a, b) is
the octagon centred at 10 (-a, -b).

Row order.  The order of the rows of D5, D7, D9 is historical (it comes from
the earlier C++ search) and is not monotone in any coordinate, so it is given
here as explicit lists of face names.  D7 lists the first 12 rows of D9 and
then its three hypotenuse half octagons; D9 turns those three into full
octagons in place and appends its new faces.  D11 does the same with D9:
its first 24 rows are the 24 faces of D9 in D9's order (the four hypotenuse
half octagons of D9 become full octagons in place), followed by the new faces
sq(4, 0..4), the right half octagon ("right", 4) and the hypotenuse halves
("hyp", a, 4 - a), a ascending.  Rows 0..11 of D11 are therefore rows 0..11 of
D7 and of D9.
"""
from __future__ import annotations

from dataclasses import dataclass

Face = tuple  # ("sq", k, j) | ("oct", a, b) | ("right", b) | ("top", a) | ("hyp", a, b)

VERTEX_OFFSET = {"R": (3, 0), "T": (0, 3), "B": (0, -3), "L": (-3, 0)}


@dataclass(frozen=True)
class Member:
    """One code of the family: qubit count, faces by name, and qubit coordinates."""

    d: int
    n: int
    faces: dict          # face name -> support (increasing qubit order)
    xy: tuple            # xy[q] = (x, y) coordinate of qubit q


def build(d: int) -> Member:
    """The faces of D_d with their supports, before any row ordering."""
    if d % 2 != 1 or d < 3:
        raise ValueError("d must be odd and >= 3")
    t = (d - 1) // 2
    index: dict[tuple[int, int, str], int] = {}
    xy: list[tuple[int, int]] = []

    def add(k: int, j: int, v: str) -> None:
        index[(k, j, v)] = len(xy)
        dx, dy = VERTEX_OFFSET[v]
        xy.append((-10 * j + 5 + dx, -10 * (k - j) + 5 + dy))

    for v in "RTBL":
        add(0, 0, v)
    for k in range(1, t):
        for j in range(k + 1):
            add(k, j, "R"); add(k, j, "T")
        for j in range(k + 1):
            add(k, j, "B"); add(k, j, "L")
    removed = (t, 0, "R") if t % 2 == 0 else (t, t, "T")
    for j in range(t + 1):
        for v in "RT":
            if (t, j, v) != removed:
                add(t, j, v)

    def q(k: int, j: int, v: str) -> int:
        return index[(k, j, v)]

    def octagon_vertices(a: int, b: int) -> list[tuple[int, int, str]]:
        s = a + b
        return [(s, a, "B"), (s, a, "L"), (s + 1, a, "T"), (s + 1, a + 1, "R"),
                (s + 1, a, "L"), (s + 1, a + 1, "B"), (s + 2, a + 1, "R"), (s + 2, a + 1, "T")]

    faces: dict[Face, tuple[int, ...]] = {}
    for k in range(t):
        for j in range(k + 1):
            faces[("sq", k, j)] = tuple(q(k, j, v) for v in "RTBL")
    for s in range(t - 1):
        for a in range(s + 1):
            faces[("oct", a, s - a)] = tuple(q(*v) for v in octagon_vertices(a, s - a))
    for b in range(0, t, 2):
        faces[("right", b)] = (q(b, 0, "R"), q(b, 0, "B"), q(b + 1, 0, "T"), q(b + 1, 0, "R"))
    for a in range(1, t, 2):
        faces[("top", a)] = (q(a, a, "T"), q(a, a, "L"), q(a + 1, a + 1, "R"), q(a + 1, a + 1, "T"))
    for a in range(t):
        faces[("hyp", a, t - 1 - a)] = tuple(q(*v) for v in octagon_vertices(a, t - 1 - a)[:4])
    for name, support in faces.items():
        if name[0] in ("oct", "hyp") and list(support) != sorted(support):
            raise AssertionError(f"{name}: the vertex order is not the qubit order")
        faces[name] = tuple(sorted(support))
    return Member(d=d, n=len(xy), faces=faces, xy=tuple(xy))


# Historical row orders (see the module docstring).
_D3_ORDER = [("sq", 0, 0), ("right", 0), ("hyp", 0, 0)]
_D5_ORDER = [("sq", 0, 0), ("right", 0), ("sq", 1, 0), ("hyp", 0, 1), ("top", 1), ("sq", 1, 1), ("hyp", 1, 0),
             ("oct", 0, 0)]
_D9_ORDER = [("sq", 0, 0), ("right", 0), ("oct", 0, 0), ("sq", 1, 0), ("oct", 0, 1), ("sq", 1, 1), ("oct", 1, 0),
             ("top", 1), ("sq", 2, 1), ("sq", 2, 0), ("right", 2), ("sq", 2, 2), ("oct", 0, 2), ("oct", 1, 1),
             ("oct", 2, 0), ("sq", 3, 0), ("sq", 3, 2), ("sq", 3, 1), ("sq", 3, 3), ("hyp", 0, 3), ("hyp", 2, 1),
             ("hyp", 1, 2), ("hyp", 3, 0), ("top", 3)]
_D7_ORDER = _D9_ORDER[:12] + [("hyp", 0, 2), ("hyp", 1, 1), ("hyp", 2, 0)]
_D11_ORDER = ([("oct",) + name[1:] if name[0] == "hyp" else name for name in _D9_ORDER]
              + [("sq", 4, j) for j in range(5)] + [("right", 4)] + [("hyp", a, 4 - a) for a in range(5)])

ROW_ORDER = {3: _D3_ORDER, 5: _D5_ORDER, 7: _D7_ORDER, 9: _D9_ORDER, 11: _D11_ORDER}


def rows(d: int) -> tuple[int, tuple[tuple[int, ...], ...]]:
    """(n, check supports in the family's row order) for d in ROW_ORDER."""
    member = build(d)
    order = ROW_ORDER[d]
    if sorted(order) != sorted(member.faces):
        raise AssertionError(f"the row order of D{d} does not list every face exactly once")
    return member.n, tuple(member.faces[name] for name in order)
