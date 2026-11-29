"""The block toll decomposition against the independent brute-force checker."""
import random

import pytest

from twoflag import bruteforce
from twoflag.codes import get_code
from twoflag.schedule import N_PERMS, Schedule, all_placements, legacy_to_canonical
from twoflag.verify import Verifier


@pytest.fixture(scope="module")
def V5():
    return Verifier.for_distance(5)


@pytest.fixture(scope="module")
def V7():
    return Verifier.for_distance(7)


def random_schedule(rng):
    return Schedule(tuple(rng.sample(range(8), 8)), rng.choice(all_placements()))


def _compare(V, schedules):
    hist = {}
    for s in schedules:
        a = V.min_bad_weight(s)
        b = bruteforce.min_bad_weight(V.code, s.pi, s.placement)
        assert a == b, (s, a, b)
        assert V.min_bad_weight(s, prune_dominated=False) == a
        assert (V.min_bad_weight(s, early_exit=True) >= V.d) == (a >= V.d) == V.preserves(s)
        hist[a] = hist.get(a, 0) + 1
    return hist


def test_d3_preserves():
    V = Verifier.for_distance(3)
    assert V.min_bad_weight(None) == 3 and V.preserves(None)
    assert bruteforce.min_bad_weight(get_code(3)) == 3


def test_decomposition_equals_bruteforce_d5(V5, legacy_d5_valid):
    rng = random.Random(5)
    sched = [random_schedule(rng) for _ in range(1600)]
    sched += [Schedule.from_legacy(int(i)) for i in rng.sample(list(legacy_d5_valid), 300)]
    # near-valid: valid placements with random pi, and placements outside the legacy 714
    outside = sorted(set(range(954)) - set(legacy_to_canonical()))
    sched += [Schedule.from_ids(rng.choice(outside), rng.sample(range(8), 8)) for _ in range(200)]
    hist = _compare(V5, sched)
    assert len(sched) >= 2000
    assert set(hist) >= {2, 3, 4, 5}


def test_decomposition_equals_bruteforce_d7(V7, legacy_d7_valid):
    rng = random.Random(7)
    sched = [random_schedule(rng) for _ in range(200)]
    sched += [Schedule.from_legacy(int(i)) for i in rng.sample(list(legacy_d7_valid), 60)]
    # D5-valid schedules are the interesting near-misses for D7
    V5 = Verifier.for_distance(5)
    while len(sched) < 320:
        s = random_schedule(rng)
        if V5.preserves(s):
            sched.append(s)
    hist = _compare(V7, sched)
    assert 7 in hist and len(hist) >= 3


@pytest.mark.slow
def test_decomposition_equals_bruteforce_d7_extended(V7):
    rng = random.Random(77)
    V5 = Verifier.for_distance(5)
    sched = []
    while len(sched) < 1500:
        s = random_schedule(rng)
        if rng.random() < 0.3 or V5.preserves(s):
            sched.append(s)
    _compare(V7, sched)


def test_legacy_valid_rows_pass_d5(V5, legacy_d5_valid):
    rng = random.Random(50)
    for i in rng.sample(list(legacy_d5_valid), 4000):
        assert V5.preserves(Schedule.from_legacy(int(i)))


def test_legacy_invalid_rows_fail_d5(V5, legacy_d5_valid):
    valid = set(int(i) for i in legacy_d5_valid)
    rng = random.Random(55)
    pairs = sorted({i // N_PERMS for i in valid})  # bias towards pairs that have valid rows
    n = 0
    while n < 4000:
        idx = rng.choice(pairs) * N_PERMS + rng.randrange(N_PERMS) if n % 2 else rng.randrange(714 * N_PERMS)
        if idx in valid:
            continue
        assert not V5.preserves(Schedule.from_legacy(idx))
        n += 1


def test_legacy_d7_rows(V7, legacy_d7_valid):
    valid = set(int(i) for i in legacy_d7_valid)
    assert all(V7.preserves(Schedule.from_legacy(i)) for i in valid)
    rng = random.Random(71)
    pairs = sorted({i // N_PERMS for i in valid})
    n = 0
    while n < 3000:
        idx = rng.choice(pairs) * N_PERMS + rng.randrange(N_PERMS)
        if idx in valid:
            continue
        assert not V7.preserves(Schedule.from_legacy(idx))
        n += 1
