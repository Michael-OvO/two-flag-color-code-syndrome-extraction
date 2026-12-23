"""The family generator and the D11 table: one source of truth for the check supports.

* twoflag.family reproduces the hand-written D3, D5, D7, D9 tables exactly
  (rows, row order, qubit order inside each row), and the D11 table is its
  output;
* every octagon is listed in the same geometric vertex order, checked against
  an independent transcription of the coordinate description of
  experiments/beyond_d9/README.md ("vertex k of octagon (i, j) is
  10 (i, j) + o_k"), so local index i means the same vertex on every weight-8
  check of every member;
* D11 is a self-dual CSS [[71, 1, 11]] code with 35 checks, 10 of weight 8;
* certify/certcheck.cpp holds the same tables (certcheck --print-code d).
"""
from __future__ import annotations

import json
import subprocess

import pytest

from twoflag import family
from twoflag.codes import ALL_DISTANCES, SUPPORTS, get_code, validate_code

# experiments/beyond_d9/README.md, "Family": the offsets o_0 .. o_7 of the octagon vertices.
OFFSETS = ((5, 2), (2, 5), (5, -2), (-2, 5), (2, -5), (-5, 2), (-2, -5), (-5, -2))


def vertex(i: int, j: int, k: int) -> tuple[int, int]:
    return 10 * i + OFFSETS[k][0], 10 * j + OFFSETS[k][1]


def readme_faces(d: int) -> dict:
    """The faces of D_d by the README's description, as listed coordinate tuples.

    oct(i, j), i, j <= 0, i + j >= -(L - 1): vertices 0..7 in order; hyp(i, j), i + j = -L:
    vertices 0..3; sq(i, j), i + j >= -L: the square centred at 10 (i, j) + (5, 5); rgt(1, j),
    j even, -L <= j <= 0: vertices 3, 5, 7, 6 of oct(1, j); top(i, 1), i odd, -L <= i < 0:
    vertices 2, 4, 6, 7 of oct(i, 1).  L = (d - 3) / 2.
    """
    L = (d - 3) // 2
    faces = {}
    for i in range(0, -L - 1, -1):
        for j in range(0, -L - 1, -1):
            if i + j >= -(L - 1):
                faces[("oct", i, j)] = tuple(vertex(i, j, k) for k in range(8))
            elif i + j == -L:
                faces[("hyp", i, j)] = tuple(vertex(i, j, k) for k in range(4))
            if i + j >= -L:
                cx, cy = 10 * i + 5, 10 * j + 5
                faces[("sq", i, j)] = ((cx + 3, cy), (cx, cy + 3), (cx, cy - 3), (cx - 3, cy))
    for j in range(0, -L - 1, -2):
        faces[("rgt", 1, j)] = tuple(vertex(1, j, k) for k in (3, 5, 7, 6))
    for i in range(-1, -L - 1, -2):
        faces[("top", i, 1)] = tuple(vertex(i, 1, k) for k in (2, 4, 6, 7))
    return faces


def readme_name(name: tuple) -> tuple:
    """The README's name of a face of twoflag.family."""
    kind = name[0]
    if kind == "sq":
        _, k, j = name
        return ("sq", -j, -(k - j))
    if kind in ("oct", "hyp"):
        return (kind, -name[1], -name[2])
    if kind == "right":
        return ("rgt", 1, -name[1])
    return ("top", -name[1], 1)


@pytest.mark.parametrize("d", (3, 5, 7, 9))
def test_generator_reproduces_the_hand_written_tables(d):
    assert family.rows(d) == SUPPORTS[d]


def test_d11_table_is_the_generator_output():
    assert family.rows(11) == SUPPORTS[11]


@pytest.mark.parametrize("d", (5, 7, 9, 11, 13))
def test_faces_agree_with_the_coordinate_description(d):
    member = family.build(d)
    expected = readme_faces(d)
    assert len(member.faces) == len(expected)
    for name, support in member.faces.items():
        listed = tuple(member.xy[q] for q in support)
        reference = expected[readme_name(name)]
        if name[0] in ("oct", "hyp"):
            assert listed == reference, name      # same vertices in the same order: local index = vertex k
        else:
            assert set(listed) == set(reference), name
    assert len(set(member.xy)) == member.n


def test_octagon_order_is_geometric_in_every_listed_code():
    """Every weight-8 row of every table in codes.py lists vertex 0..7 of its octagon in order."""
    for d in ALL_DISTANCES:
        member = family.build(d)
        n, rows = SUPPORTS[d]
        by_support = {support: name for name, support in member.faces.items()}
        for row in rows:
            if len(row) == 8:
                i, j = -by_support[row][1], -by_support[row][2]
                assert tuple(member.xy[q] for q in row) == tuple(vertex(i, j, k) for k in range(8))


def test_d11_shape():
    code = get_code(11)
    assert (code.n, code.r, len(code.weight8), len(code.weight4)) == (71, 35, 10, 25)
    assert code.weight8 == (2, 4, 6, 12, 13, 14, 19, 20, 21, 22)
    assert code.checks[:12] == get_code(9).checks[:12] == get_code(7).checks[:12]


@pytest.mark.parametrize("d", ALL_DISTANCES)
def test_last_layer_is_a_logical_of_weight_d(d):
    """The d qubits of the last (partial) layer form a logical: zero syndrome, odd weight d."""
    code = get_code(d)
    last_layer = sum(1 << q for q in range(code.n - d, code.n))
    assert code.syndrome(last_layer) == 0 and d % 2 == 1


@pytest.mark.slow
def test_d11_is_a_self_dual_css_code_with_k1_and_distance_11():
    report = validate_code(get_code(11))
    assert report.commute and report.even_weights and report.n_odd
    assert report.rank == 35 and report.k == 1
    assert report.exact_distance == 11
    assert report.ok


@pytest.mark.parametrize("d", (5, 7, 9, 11))
def test_certcheck_has_the_same_tables(d):
    from certify import run_certification as rc
    rc.ensure_built()
    out = subprocess.run([str(rc.CERTCHECK_BIN), "--print-code", str(d)], capture_output=True, text=True, check=True)
    code = json.loads(out.stdout)
    n, rows = SUPPORTS[d]
    assert code["distance"] == d and code["n"] == n
    assert [tuple(row) for row in code["supports"]] == list(rows)
