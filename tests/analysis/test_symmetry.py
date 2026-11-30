"""Symmetries of the valid sets, toll classes and code automorphisms."""
import numpy as np
import pytest

from twoflag.analysis import symmetry as S
from twoflag.analysis.common import PERMS, closed_base_tables, load_valid, valid_matrix
from twoflag.codes import get_code


def test_dihedral_group():
    D8 = S.dihedral_group()
    assert len(D8) == 16 and tuple(range(8)) in D8
    assert len(S.generate_group(S.generators(D8))) == 16


@pytest.mark.parametrize("d,order,orbits", [
    (7, 8, [[0, 1], [2, 4], [3, 5], [6], [7]]),
    (9, 32, [[0, 1], [2, 3, 4, 5], [6, 7]]),
])
def test_validity_stabilizer(d, order, orbits):
    L = S.validity_stabilizer(d)
    assert len(L) == order and S.label_orbits(L) == orbits
    assert sorted(S.generate_group(S.generators(L))) == L


@pytest.mark.parametrize("d", (7, 9))
def test_validity_stabilizer_matches_exhaustive_test_of_every_candidate(d):
    # the definition, without the probe and the group closure: every pi_1 o pi_0^{-1} tried on the whole valid set
    valid = valid_matrix(d)
    placement_ids, ranks = load_valid(d)
    orders = PERMS[np.flatnonzero(valid[placement_ids[0]])]
    candidates = [tuple(int(x) for x in order[np.argsort(orders[0])]) for order in orders]
    direct = sorted(sigma for sigma in candidates if valid[placement_ids, S.rank_map(sigma)[ranks]].all())
    assert direct == S.validity_stabilizer(d)


def test_validity_stabilizer_d5_is_s5_x_s3():
    L = S.validity_stabilizer(5)
    assert len(L) == 720 and S.label_orbits(L) == [[0, 1, 2, 4, 6], [3, 5, 7]]
    assert set(L) == set(S.profile_permuting_group(5))


def test_profile_groups():
    assert set(S.profile_permuting_group(7)) == set(S.validity_stabilizer(7))
    # at d = 9 the danger-profile family has only 8 symmetries; the other 24 come from
    # redundancy of block conditions (see test_structure.test_irredundant_conditions)
    assert len(S.profile_permuting_group(9)) == 8
    assert [len(g) for g in S.profile_automorphism_groups(9)] == [96, 96, 96, 720, 720, 720]


def test_d8_intersections():
    D8 = set(S.dihedral_group())
    assert D8 & set(S.validity_stabilizer(7)) == {tuple(range(8))}
    assert D8 & set(S.validity_stabilizer(9)) == {tuple(range(8)), (1, 0, 3, 2, 5, 4, 7, 6)}


@pytest.mark.parametrize("d,expected", [
    (7, {"n_orbits": 1104, "orbit_size_hist": {16: 1104}}),
    (9, {"n_orbits": 232, "orbit_size_hist": {32: 8, 64: 224}}),
])
def test_orbits(d, expected):
    assert S.orbits(d, S.validity_stabilizer(d)) == expected


@pytest.mark.parametrize("d,raw,classes,mult,orbits", [
    (7, 12336, 224, {48: 208, 96: 8, 864: 8}, {8: 28}),
    (9, 10048, 160, {48: 144, 96: 8, 864: 8}, {8: 4, 16: 2, 32: 3}),
])
def test_toll_classes_and_factorisation(d, raw, classes, mult, orbits):
    tc = S.toll_classes(d)
    assert (tc.n_raw_tables, tc.n_classes, tc.multiplicity_hist, tc.orbit_size_hist) == (raw, classes, mult, orbits)
    assert tc.gcd_multiplicity == 48
    assert sum(m * n for m, n in mult.items()) == tc.n_valid and tc.n_valid % 256 == 0


def test_verdict_depends_only_on_closed_table():
    C = closed_base_tables()
    _, cls = np.unique(C, axis=0, return_inverse=True)
    cls = cls.ravel()
    assert cls.max() + 1 == 125
    for d in (7, 9):
        V = valid_matrix(d)
        for c in np.unique(cls[V.any(axis=1)]):
            rows = V[cls == c]
            assert (rows == rows[0]).all()


def test_steane_automorphism_group_is_gl32():
    assert S.AutomorphismSearch(get_code(3)).order() == 168


def test_aut_search_extends_identity():
    code = get_code(5)
    A = S.AutomorphismSearch.preserving_blocks(code)
    assert A.extend({q: q for q in code.checks[code.weight8[0]]}) is not None
    assert A.realizes_uniform(tuple(range(8)))


def test_extend_returns_a_code_automorphism():
    code = get_code(7)
    stabilizers = set(S.rowspace(code).tolist())
    automorphism = S.AutomorphismSearch(code).extend({0: 1})
    assert automorphism[0] == 1 and sorted(automorphism) == list(range(code.n))
    for check in code.checks:
        assert sum(1 << automorphism[q] for q in check) in stabilizers
    assert S.AutomorphismSearch(code).extend({0: 1, 1: 1}) is None  # not injective


@pytest.mark.parametrize("d,blocks_only", [(3, False), (5, False), (5, True)])
def test_group_order_matches_exhaustive_orbit_count(d, blocks_only):
    # orbit-stabilizer with every candidate image searched on its own, without reusing found automorphisms
    code = get_code(d)
    search = S.AutomorphismSearch.preserving_blocks(code) if blocks_only else S.AutomorphismSearch(code)
    direct = 1
    for b in range(code.n):
        fixed = {q: q for q in range(b)}
        direct *= sum(search.extend({**fixed, b: x}) is not None for x in range(b, code.n))
    assert search.order() == direct


def test_code_automorphisms():
    code5, code7 = get_code(5), get_code(7)
    assert S.AutomorphismSearch(code5).order() == 322560
    assert S.AutomorphismSearch.preserving_blocks(code5).order() == 2880
    A7 = S.AutomorphismSearch.preserving_blocks(code7)
    # none of the 7 nontrivial validity symmetries at d = 7 is a code automorphism
    assert [A7.realizes_uniform(s) for s in S.validity_stabilizer(7)].count(True) == 1
