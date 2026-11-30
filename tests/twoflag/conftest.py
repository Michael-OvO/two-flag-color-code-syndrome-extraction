"""Fixtures of the twoflag tests."""
import random

import numpy as np
import pytest

from twoflag.legacy714 import legacy_valid_indices


@pytest.fixture(scope="session")
def legacy_d5_valid() -> np.ndarray:
    """Sorted legacy714 config indices of all 679,680 D5-valid schedules of the earlier search."""
    indices = legacy_valid_indices(5)
    assert indices.size == 679_680
    return indices


@pytest.fixture(scope="session")
def legacy_d7_valid() -> np.ndarray:
    """Sorted legacy714 config indices of all 16,128 D7-valid schedules of the earlier search."""
    indices = legacy_valid_indices(7)
    assert indices.size == 16_128
    return indices


@pytest.fixture
def rng() -> random.Random:
    return random.Random(12345)
