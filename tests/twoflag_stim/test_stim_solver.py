"""The exact DEM search on real circuits (twoflag_stim.distance): agreement with Stim's
search, independence of the hash, and which DEM instructions count as mechanisms."""
import random

import stim
from stim_helpers import D5_VALID, random_schedule, solver_text

from twoflag_stim.circuits import experiment_a, experiment_b
from twoflag_stim.distance import (compile_solver, dem_mechanisms, dem_of, exact_distance, milp_distance,
                                   run_solver, stim_search)
from twoflag_stim.placements import all_placements


def test_exact_solver_matches_stim_search_d5():
    rng = random.Random(11)
    placements = all_placements()
    for _ in range(15):
        pi, placement = random_schedule(rng, placements)
        circuit = experiment_a(5, pi, placement)
        assert exact_distance(circuit, 4, want_witness=False).distance == stim_search(circuit).distance


def test_dem_search_independent_of_hash(tmp_path):
    """A build whose hash has only 4096 values (so the 32-bit slot tags are all zero and
    every table hit is decided by full symptom-word comparison) gives the same answers."""
    weak_hash_solver = tmp_path / "dem_mindist_weak_hash"
    compile_solver(weak_hash_solver, ["-DDEM_MINDIST_WEAK_HASH"])
    rng = random.Random(5)
    placements = all_placements()
    cases = [(experiment_a(3), 2), (experiment_a(3, basis="X"), 2)]
    for _ in range(4):
        pi, placement = random_schedule(rng, placements)
        cases += [(experiment_a(5, pi, placement), 4), (experiment_b(5, pi, placement, R=2, basis="X"), 4)]
    cases.append((experiment_a(5, *D5_VALID), 4))
    for circuit, max_weight in cases:
        weak_distance, _ = run_solver(solver_text(circuit, max_weight), binary=weak_hash_solver)
        if weak_distance is None:
            weak_distance = max_weight + 1
        assert weak_distance == exact_distance(circuit, max_weight, want_witness=False).distance


def test_zero_probability_errors_are_not_mechanisms():
    """An error(0) instruction cannot occur, so it must not shorten a logical error:
    with it, {D0 L0, D0} would be a logical of weight 2; without it the minimum is 3."""
    dem = stim.DetectorErrorModel("error(0) D0 L0\nerror(0.1) D0\nerror(0.1) D1 L0\nerror(0.1) D1 D0")
    assert dem_mechanisms(dem) == [(frozenset({0}), frozenset()),
                                   (frozenset({0, 1}), frozenset()),
                                   (frozenset({1}), frozenset({0}))]
    assert exact_distance(dem, 5).distance == 3
    assert milp_distance(dem).distance == 3
    assert len(dem.shortest_graphlike_error()) == 3  # Stim skips the error(0) mechanism too
    # Stim does not emit a mechanism for zero-probability circuit noise in the first place
    circuit = stim.Circuit("R 0 1\nX_ERROR(0) 0\nX_ERROR(0.1) 1\nM 0 1\nDETECTOR rec[-1]\nDETECTOR rec[-2]")
    assert dem_mechanisms(dem_of(circuit)) == [(frozenset({0}), frozenset())]


def test_dem_mechanisms_xor_merge():
    """Parts separated by ^ are XOR-ed, repeated targets cancel, and identical or empty
    mechanisms are dropped."""
    dem = stim.DetectorErrorModel("""
        error(0.1) D0 D1 ^ D1 D2 L0
        error(0.2) D0 D2 L0
        error(0.1) D3 D3
        error(0.1) D0 D2
    """)
    assert dem_mechanisms(dem) == [(frozenset({0, 2}), frozenset()), (frozenset({0, 2}), frozenset({0}))]
    assert exact_distance(dem, 5).distance == 2
