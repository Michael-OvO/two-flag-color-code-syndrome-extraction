"""The meet-in-the-middle search (proof/checks/lib/bruteforce.py) against direct enumeration.

Every exhaustive "no bad set below d" statement of the checks, on the column
model and on Stim detector error models, goes through ``mitm_min_bad``."""
import itertools

import numpy as np
import pytest

from common import Code, column_keys, mitm_min_bad, random_schedules, subset_xor_levels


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


def test_equals_enumeration_on_random_keys():
    gen = np.random.default_rng(5)
    for _ in range(400):
        n_bits = int(gen.integers(1, 11))
        keys = [int(key) for key in gen.integers(0, 1 << n_bits, int(gen.integers(0, 13)))]
        for bound in range(1, 7):
            assert mitm_min_bad(keys, bound) == enumerated_min_bad(keys, bound), (keys, bound)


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
def test_small_cases(keys, bound, expected):
    assert mitm_min_bad(keys, bound) == expected


def test_equals_enumeration_on_d3_columns():
    keys = column_keys(Code(3))
    for bound in (1, 2, 3):
        assert mitm_min_bad(keys, bound) == enumerated_min_bad(keys, bound)
    assert mitm_min_bad(keys, 3) == 3


def test_equals_enumeration_on_d5_columns():
    code = Code(5)
    for pi, seq in random_schedules(6, np.random.default_rng(11)):
        keys = column_keys(code, pi, seq)
        assert mitm_min_bad(keys, 3) == enumerated_min_bad(keys, 3)


def test_subset_xor_levels():
    gen = np.random.default_rng(2)
    for _ in range(100):
        values = [int(v) for v in gen.integers(0, 64, int(gen.integers(0, 9)))]
        levels = subset_xor_levels(values, 4)
        assert len(levels) == 5
        for size, level in enumerate(levels):
            expected = sorted({xor_of(subset) for subset in itertools.combinations(sorted(set(values)), size)})
            assert level.dtype == np.uint64 and level.tolist() == expected
