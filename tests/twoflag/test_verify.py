"""The block toll decomposition against the independent brute-force checker."""
import random

import pytest
from schedule_sampling import random_schedule

from twoflag import bruteforce
from twoflag.codes import get_code
from twoflag.schedule import N_PERMS, Schedule, legacy_to_canonical
from twoflag.verify import Verifier


@pytest.fixture(scope="module")
def verifier_d5():
    return Verifier.for_distance(5)


@pytest.fixture(scope="module")
def verifier_d7():
    return Verifier.for_distance(7)


def weight_histogram(verifier, schedules) -> dict[int, int]:
    """Check every schedule against the brute force, and each option of the verifier against
    its default; return {minimum bad-set weight: number of schedules}."""
    histogram = {}
    for schedule in schedules:
        weight = verifier.min_bad_weight(schedule)
        by_brute_force = bruteforce.min_bad_weight(verifier.code, schedule.pi, schedule.placement)
        assert weight == by_brute_force, (schedule, weight, by_brute_force)
        assert verifier.min_bad_weight(schedule, prune_dominated=False) == weight
        preserves = weight >= verifier.d
        assert (verifier.min_bad_weight(schedule, early_exit=True) >= verifier.d) == preserves
        assert verifier.preserves(schedule) == preserves
        histogram[weight] = histogram.get(weight, 0) + 1
    return histogram


def test_d3_preserves():
    verifier = Verifier.for_distance(3)
    assert verifier.min_bad_weight(None) == 3 and verifier.preserves(None)
    assert bruteforce.min_bad_weight(get_code(3)) == 3


def test_decomposition_equals_bruteforce_d5(verifier_d5, legacy_d5_valid):
    rng = random.Random(5)
    schedules = [random_schedule(rng) for _ in range(1600)]
    schedules += [Schedule.from_legacy714(int(i)) for i in rng.sample(list(legacy_d5_valid), 300)]
    # near-valid: valid placements with random pi, and placements outside the legacy 714
    outside_legacy = sorted(set(range(954)) - set(legacy_to_canonical()))
    schedules += [Schedule.from_ids(rng.choice(outside_legacy), rng.sample(range(8), 8)) for _ in range(200)]
    histogram = weight_histogram(verifier_d5, schedules)
    assert len(schedules) >= 2000
    assert set(histogram) >= {2, 3, 4, 5}


def test_decomposition_equals_bruteforce_d7(verifier_d5, verifier_d7, legacy_d7_valid):
    rng = random.Random(7)
    schedules = [random_schedule(rng) for _ in range(200)]
    schedules += [Schedule.from_legacy714(int(i)) for i in rng.sample(list(legacy_d7_valid), 60)]
    # D5-valid schedules are the interesting near-misses for D7
    while len(schedules) < 320:
        schedule = random_schedule(rng)
        if verifier_d5.preserves(schedule):
            schedules.append(schedule)
    histogram = weight_histogram(verifier_d7, schedules)
    assert 7 in histogram and len(histogram) >= 3


@pytest.mark.slow
def test_decomposition_equals_bruteforce_d7_extended(verifier_d5, verifier_d7):
    rng = random.Random(77)
    schedules = []
    while len(schedules) < 1500:
        schedule = random_schedule(rng)
        if rng.random() < 0.3 or verifier_d5.preserves(schedule):
            schedules.append(schedule)
    weight_histogram(verifier_d7, schedules)


def test_legacy_valid_rows_pass_d5(verifier_d5, legacy_d5_valid):
    rng = random.Random(50)
    for config_index in rng.sample(list(legacy_d5_valid), 4000):
        assert verifier_d5.preserves(Schedule.from_legacy714(int(config_index)))


def test_legacy_invalid_rows_fail_d5(verifier_d5, legacy_d5_valid):
    valid = set(int(i) for i in legacy_d5_valid)
    rng = random.Random(55)
    pairs_with_valid_rows = sorted({i // N_PERMS for i in valid})
    n_checked = 0
    while n_checked < 4000:
        if n_checked % 2:  # bias towards pairs that have valid rows
            config_index = rng.choice(pairs_with_valid_rows) * N_PERMS + rng.randrange(N_PERMS)
        else:
            config_index = rng.randrange(714 * N_PERMS)
        if config_index in valid:
            continue
        assert not verifier_d5.preserves(Schedule.from_legacy714(config_index))
        n_checked += 1


def test_legacy_d7_rows(verifier_d7, legacy_d7_valid):
    valid = set(int(i) for i in legacy_d7_valid)
    assert all(verifier_d7.preserves(Schedule.from_legacy714(i)) for i in valid)
    rng = random.Random(71)
    pairs_with_valid_rows = sorted({i // N_PERMS for i in valid})
    n_checked = 0
    while n_checked < 3000:
        config_index = rng.choice(pairs_with_valid_rows) * N_PERMS + rng.randrange(N_PERMS)
        if config_index in valid:
            continue
        assert not verifier_d7.preserves(Schedule.from_legacy714(config_index))
        n_checked += 1
