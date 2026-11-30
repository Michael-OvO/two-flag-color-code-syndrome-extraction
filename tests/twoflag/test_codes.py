"""The four codes: CSS conditions, shapes, exact distance."""
import pytest

from twoflag.codes import DISTANCES, exact_distance, get_code, gf2_nullspace, validate_code
from twoflag.tables import fixed_cost_table


@pytest.mark.parametrize("d", DISTANCES)
def test_code_valid(d):
    rep = validate_code(get_code(d))
    assert rep.commute and rep.even_weights and rep.n_odd
    assert rep.rank == (rep.n - 1) // 2 and rep.k == 1
    assert rep.exact_distance == d
    assert rep.ok


def test_code_shapes():
    expect = {3: (7, 3, 0), 5: (17, 8, 1), 7: (31, 15, 3), 9: (49, 24, 6)}
    for d, (n, r, b) in expect.items():
        c = get_code(d)
        assert (c.n, c.r, len(c.weight8)) == (n, r, b)
        assert set(c.weight4) | set(c.weight8) == set(range(c.r))
    assert get_code(5).weight8 == (7,)
    assert get_code(7).weight8 == (2, 4, 6)
    assert get_code(9).weight8 == (2, 4, 6, 12, 13, 14)
    # local index order of the weight-8 checks is the listed (row-major) order
    assert get_code(5).checks[7] == (2, 3, 5, 6, 9, 10, 13, 14)


def test_d3_is_truncated_d5_patch():
    d3, d5 = get_code(3), get_code(5)
    assert d3.checks[:2] == d5.checks[:2]
    assert d3.checks[2] == d5.checks[7][:4]
    assert all(q < 7 for s in d3.checks for q in s)


@pytest.mark.parametrize("d", DISTANCES)
def test_all_ones_is_logical(d):
    c = get_code(d)
    ones = (1 << c.n) - 1
    assert c.syndrome(ones) == 0 and c.n % 2 == 1
    ker = gf2_nullspace(list(c.check_masks), c.n)
    assert len(ker) == c.n - c.r  # = rank + 1, full-rank checks
    assert all(c.syndrome(v) == 0 for v in ker)


@pytest.mark.parametrize("d", (3, 5, 7))
def test_distance_matches_data_only_bfs(d):
    # M with a large cap: M(0, parity 1) = min weight odd zero-syndrome error
    c = get_code(d)
    M = fixed_cost_table(c, cap=d + 3)
    assert int(M[1]) == exact_distance(c) == d
