"""The codes and the X-sector circuits (twoflag_stim.circuits): known distances."""
import itertools

import pytest
from stim_helpers import D5_VALID, D5_VALID_NOT_LEGACY, D7_VALID, capped_distance

from twoflag_stim.circuits import (CODES, UNFLAGGED_W8_SCHEDULE, build_circuit, experiment_a,
                                   experiment_b)
from twoflag_stim.distance import exact_distance, milp_distance, stim_search


# ---------------------------------------------------------------- codes
@pytest.mark.parametrize("d", [3, 5, 7, 9])
def test_code_is_valid_selfdual(d):
    n, supports = CODES[d]
    for a, b in itertools.combinations(supports, 2):
        assert len(set(a) & set(b)) % 2 == 0
    assert n % 2 == 1 and all(len(support) % 2 == 0 for support in supports)
    # rank (n-1)/2 over GF(2)
    basis = []
    for row in (sum(1 << q for q in support) for support in supports):
        for b in basis:
            row = min(row, row ^ b)
        if row:
            basis.append(row)
    assert len(basis) == (n - 1) // 2


def test_code_supports_match_twoflag_package():
    """The supports written out in circuits.py equal those of the canonical verifier."""
    tf = pytest.importorskip("twoflag.codes")
    # twoflag.codes also has D11 (certcheck 2.1); twoflag_stim has no d = 11 circuits (Stim at
    # d = 11 is outside its scope), so D11 is the one table it may lack.
    assert set(CODES) == set(tf.SUPPORTS) - {11}
    for d, (n, supports) in CODES.items():
        tf_n, tf_supports = tf.SUPPORTS[d]
        assert n == tf_n and [tuple(support) for support in supports] == list(tf_supports)


@pytest.mark.parametrize("d", [3, 5, 7, 9])
def test_code_capacity_distance(d):
    assert capped_distance(build_circuit(d, code_capacity=True), d + 1) == d


# ---------------------------------------------------------------- gadgets
def test_d3_steane_single_flag_distance_3():
    for circuit in (experiment_a(3), experiment_b(3, R=2), experiment_b(3, R=3),
                    experiment_a(3, noise_kind="depolarize")):
        assert capped_distance(circuit, 3) == 3
    assert stim_search(experiment_a(3)).distance == 3


def test_d3_bare_weight4_gadget_drops_distance():
    assert capped_distance(experiment_a(3, w4_schedule="d d d d"), 3) == 2


@pytest.mark.parametrize("d", [5, 7])
def test_bare_weight8_gadget_drops_distance(d):
    circuit = experiment_a(d, list(range(8)), UNFLAGGED_W8_SCHEDULE)
    result = exact_distance(circuit, d - 1)
    assert result.distance < d and len(result.witness) == result.distance


# ---------------------------------------------------------------- known schedules
def test_known_d5_valid_row():
    pi, placement = D5_VALID
    for circuit in (experiment_a(5, pi, placement), experiment_b(5, pi, placement, R=2),
                    experiment_b(5, pi, placement, R=3)):
        assert capped_distance(circuit, 5) == 5
    assert stim_search(experiment_a(5, pi, placement)).distance == 5
    assert milp_distance(experiment_a(5, pi, placement), want_witness=False).distance == 5
    assert capped_distance(experiment_a(5, pi, placement, noise_kind="depolarize"), 5) == 5


def test_known_d7_valid_row():
    pi, placement = D7_VALID
    for circuit in (experiment_a(7, pi, placement), experiment_b(7, pi, placement, R=2)):
        assert capped_distance(circuit, 7) == 7


def test_a6_unencoded_placement_is_d5_valid():
    pi, placement = D5_VALID_NOT_LEGACY
    assert capped_distance(experiment_a(5, pi, placement), 5) == 5
    assert capped_distance(experiment_b(5, pi, placement, R=2), 5) == 5


def test_d9_examples():
    # two D7-valid schedules: one is also D9-valid, the other has distance 8 at d = 9
    assert capped_distance(experiment_a(9, [5, 1, 4, 3, 6, 7, 2, 0], "f1s d d d d f2s d d f1e d d f2e"), 9) == 9
    result = exact_distance(experiment_a(9, [3, 1, 2, 5, 4, 0, 6, 7], "f1s d d d f2s d d f1e d d f2e d"), 8)
    assert result.distance == 8 and len(result.witness) == 8
