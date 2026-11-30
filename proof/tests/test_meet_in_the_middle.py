"""The two meet-in-the-middle searches of the checks against direct enumeration and each other.

An exhaustive "no bad set below d" statement goes through ``mitm_min_bad``
(proof/checks/lib/bruteforce.py) on the column model and the Pauli-frame
circuits, and through ``stimlib.min_weight`` on Stim detector error models.
The two are separate routines with the same contract: the least number of
distinct nonzero keys whose XOR is 1 if it is at most ``bound``, else
``bound + 1``."""
import itertools

import numpy as np
import pytest

import stimlib
from common import Code, column_keys, mitm_min_bad, random_schedules, subset_xor_levels

SEARCHES = pytest.mark.parametrize("search", [mitm_min_bad, stimlib.min_weight],
                                   ids=["mitm_min_bad", "stimlib.min_weight"])


def xor_of(keys) -> int:
    total = 0
    for key in keys:
        total ^= key
    return total


def enumerated_min_bad(keys, bound: int) -> int:
    """The least number of distinct nonzero keys with XOR 1, by trying every subset of at most ``bound`` keys."""
    distinct = sorted({key for key in keys if key})
    for size in range(1, bound + 1):
        if any(xor_of(subset) == 1 for subset in itertools.combinations(distinct, size)):
            return size
    return bound + 1


@SEARCHES
def test_equals_enumeration_on_random_keys(search):
    gen = np.random.default_rng(5)
    for _ in range(400):
        n_bits = int(gen.integers(1, 11))
        keys = [int(key) for key in gen.integers(0, 1 << n_bits, int(gen.integers(0, 13)))]
        for bound in range(1, 7):
            assert search(keys, bound) == enumerated_min_bad(keys, bound), (keys, bound)


@pytest.mark.parametrize("keys, bound, expected", [
    ([], 3, 4),                     # nothing to combine
    ([0, 0], 2, 3),                 # zero keys are no columns
    ([1], 1, 1),                    # a single bad column
    ([2, 3], 1, 2),                 # found only with two
    ([2, 3], 2, 2),
    ([6, 6, 7], 4, 2),              # equal keys count once: 6 ^ 7 = 1
    ([2, 4, 7], 3, 3),
    ([2, 4, 8], 3, 4),              # independent keys without the logical bit
])
@SEARCHES
def test_small_cases(search, keys, bound, expected):
    assert search(keys, bound) == expected


@SEARCHES
def test_equals_enumeration_on_d3_columns(search):
    keys = column_keys(Code(3))
    for bound in (1, 2, 3):
        assert search(keys, bound) == enumerated_min_bad(keys, bound)
    assert search(keys, 3) == 3


@SEARCHES
def test_equals_enumeration_on_d5_columns(search):
    code = Code(5)
    for pi, seq in random_schedules(6, np.random.default_rng(11)):
        keys = column_keys(code, pi, seq)
        assert search(keys, 3) == enumerated_min_bad(keys, 3)


def test_the_two_searches_agree_on_stim_symptoms():
    """D5 one-round circuits of random schedules, both sectors, every bound up to d - 1; one D7 circuit."""
    for pi, seq in random_schedules(12, np.random.default_rng(13)):
        for sector in "XZ":
            symptoms = stimlib.dem_keys(stimlib.one_round_circuit(5, pi, seq, sector=sector))
            for bound in range(1, 5):
                assert stimlib.min_weight(symptoms, bound) == mitm_min_bad(symptoms, bound), (pi, seq, sector, bound)
    (pi, seq), = random_schedules(1, np.random.default_rng(17))
    symptoms = stimlib.dem_keys(stimlib.one_round_circuit(7, pi, seq))
    assert stimlib.min_weight(symptoms, 6) == mitm_min_bad(symptoms, 6)


def test_symptom_xors_within():
    """within(a) holds the XOR of every set of at most a distinct nonzero symptoms, once per set, sorted."""
    gen = np.random.default_rng(3)
    for _ in range(100):
        values = [int(v) for v in gen.integers(0, 64, int(gen.integers(0, 9)))]
        distinct = sorted({v for v in values if v})
        xors = stimlib.SymptomXors(values)
        for size in (2, 0, 4, 1, 3):                # any order: levels are built on demand
            expected = sorted(xor_of(subset) for k in range(size + 1)
                              for subset in itertools.combinations(distinct, k))
            within = xors.within(size)
            assert within.dtype == np.uint64 and within.tolist() == expected


def test_subset_xor_levels():
    gen = np.random.default_rng(2)
    for _ in range(100):
        values = [int(v) for v in gen.integers(0, 64, int(gen.integers(0, 9)))]
        levels = subset_xor_levels(values, 4)
        assert len(levels) == 5
        for size, level in enumerate(levels):
            expected = sorted({xor_of(subset) for subset in itertools.combinations(sorted(set(values)), size)})
            assert level.dtype == np.uint64 and level.tolist() == expected
