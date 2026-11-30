"""The Z sector (X-basis memory) and the combined two-observable circuit."""
import random

import pytest
from stim_helpers import D5_VALID, capped_distance, random_schedule

from twoflag_stim.circuits import build_circuit, experiment_a, experiment_b, experiment_both
from twoflag_stim.distance import exact_distances
from twoflag_stim.placements import all_placements


@pytest.mark.parametrize("d", [3, 5, 7])
def test_x_basis_code_capacity_distance(d):
    assert capped_distance(build_circuit(d, code_capacity=True, basis="X"), d + 1) == d


def test_z_sector_needs_flags_on_z_checks():
    pi, placement = D5_VALID
    assert capped_distance(experiment_a(5, pi, placement, basis="X"), 5) == 5
    # same circuit with unflagged Z-check gadgets: Z hooks are invisible
    assert capped_distance(experiment_a(5, pi, placement, basis="X", flagged=""), 5) < 5
    # X-basis memory with flags only on X checks is the same failure
    assert capped_distance(experiment_a(5, pi, placement, basis="X", flagged="X"), 5) < 5


def test_z_sector_equals_x_sector_random_d5():
    """Duality: the X-basis memory (flagged Z-check gadgets, same event order) has the
    same exact distance as the Z-basis memory, in either sub-round order."""
    rng = random.Random(21)
    placements = all_placements()
    for _ in range(12):
        pi, placement = random_schedule(rng, placements)
        a = capped_distance(experiment_a(5, pi, placement), 5)
        assert capped_distance(experiment_a(5, pi, placement, basis="X"), 5) == a
        assert capped_distance(experiment_a(5, pi, placement, basis="X", order="ZX"), 5) == a
        assert (capped_distance(experiment_b(5, pi, placement, R=2, basis="X"), 5)
                == capped_distance(experiment_b(5, pi, placement, R=2), 5))


def test_combined_circuit_both_observables():
    circuit = experiment_both(3)
    assert circuit.num_observables == 2
    assert exact_distances(circuit, 2) == [3, 3]
    pi, placement = D5_VALID
    assert exact_distances(experiment_both(5, pi, placement), 4) == [5, 5]
    # dropping the Z-check flags hurts only the X^n observable (Z hooks)
    z_distance, x_distance = exact_distances(experiment_both(5, pi, placement, flagged="X"), 4)
    assert z_distance == 5 and x_distance < 5
    with pytest.raises(ValueError):
        build_circuit(5, pi, placement, rounds=(True,), basis="both")


def test_combined_matches_sectors_random_d5():
    rng = random.Random(4)
    placements = all_placements()
    for _ in range(4):
        pi, placement = random_schedule(rng, placements)
        a = capped_distance(experiment_a(5, pi, placement), 5)
        assert exact_distances(experiment_both(5, pi, placement), 4) == [a, a]
