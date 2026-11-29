"""Per-block structure of validity, block types, danger profiles and certificates."""
import numpy as np
import pytest

from twoflag.analysis import structure as T
from twoflag.analysis.common import (PERMS, danger_profiles, fixed_table_is_pure_data, load_valid,
                                     pattern_action, valid_matrix)
from twoflag.codes import get_code
from twoflag.schedule import Schedule, all_placements


@pytest.mark.parametrize("d", (5, 7, 9))
def test_fixed_part_is_plain_coset_weight(d):
    assert fixed_table_is_pure_data(get_code(d), d)


@pytest.mark.parametrize("d", (5, 7, 9))
def test_validity_is_the_conjunction_of_block_conditions(d):
    assert T.local_rule_is_exact(d)


def test_irredundant_conditions():
    V7, V9 = valid_matrix(7), valid_matrix(9)
    p7, p9 = T.per_block_pass(7), T.per_block_pass(9)
    assert [int(x.sum()) for x in p9] == [96768] * 3 + [794880] * 3
    assert np.array_equal(p7[0] & p7[1], V7)  # interior + one boundary block
    assert np.array_equal(p9[0] & p9[1], V9)  # two interior orientations suffice
    assert np.array_equal(p9[3], valid_matrix(5))  # D9 boundary blocks = the D5 condition
    assert np.array_equal(p9[0], p7[0])


def test_block_types():
    got = [(b.d, b.block, b.type, b.sigma) for b in T.block_types()]
    ident, s7, s9 = tuple(range(8)), (0, 1, 3, 2, 5, 4, 7, 6), (0, 1, 3, 2, 5, 4, 6, 7)
    assert got == [(5, 0, "boundary", ident), (7, 0, "interior", ident), (7, 1, "boundary", s7),
                   (7, 2, "boundary", s7), (9, 0, "interior", ident), (9, 1, "interior", s9),
                   (9, 2, "interior", s9), (9, 3, "boundary", ident), (9, 4, "boundary", ident),
                   (9, 5, "boundary", ident)]
    for b in T.block_types():  # m_d = (d - 5) + mu o sigma^{-1}
        ref = T.reference_profiles()[b.type]
        m = danger_profiles(b.d)[b.block]
        assert np.array_equal(m[pattern_action(b.sigma)], ref + (b.d - 5))


def test_danger_profiles_depend_only_on_orbit_counts():
    refs = T.reference_profiles()
    for name, parts in (("boundary", [(3, 5, 7), (0, 1, 2, 4, 6)]), ("interior", [(0, 1, 2, 4), (3, 5), (6, 7)])):
        seen = {}
        for E in range(256):
            key = tuple(sum(E >> i & 1 for i in p) for p in parts)
            assert seen.setdefault(key, int(refs[name][E])) == int(refs[name][E])
    rows = T.danger_table(refs["boundary"], [tuple(int(x) for x in p) for p in PERMS
                                             if np.array_equal(refs["boundary"][pattern_action(p)], refs["boundary"])])
    assert sum(r["n_patterns"] for r in rows) == 127


def test_boundary_cost():
    assert T.boundary_cost(np.array([0b11110000]))[0] == 1
    assert T.boundary_cost(np.array([0b01010101]))[0] == 7
    assert T.boundary_cost(np.array([0]))[0] == 0


def test_certificates():
    p9, r9 = load_valid(9)
    good = Schedule(tuple(int(x) for x in PERMS[r9[0]]), all_placements()[p9[0]])
    for b in range(6):
        assert min(r["slack"] for r in T.certificate(good, 9, b, max_required=0)) >= 0
    bad = Schedule((2, 0, 6, 7, 3, 4, 1, 5), "1D2DDD1DDD2D")  # D7-valid, D9-invalid
    assert min(r["slack"] for r in T.certificate(bad, 7, 0, max_required=0)) >= 0
    assert min(r["slack"] for r in T.certificate(bad, 9, 1, max_required=0)) == -1


def test_describe_d9():
    desc = T.describe_valid_set(9)
    assert (desc["n_valid"], desc["n_placements"], desc["n_orders"], desc["n_placement_classes"]) == (14592, 128, 1376, 20)
    for c in desc["classes"]:
        assert all(T.covers_both_ends(p) for p in c["placements"])
    assert sum(T.covers_both_ends(p) for p in all_placements()) == 335
