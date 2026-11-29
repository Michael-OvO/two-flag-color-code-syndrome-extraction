"""Shared fixtures.

``data/legacy_d{5,7}_valid_bitset.bin.gz`` hold the complete legacy valid sets
(679,680 D5 rows and 16,128 D7 rows of ``d5_valid_all.csv`` / ``d7_valid_all.csv``
produced by the compiled legacy verifier port) as gzipped ``numpy.packbits``
bitsets over the 714 * 40320 legacy config indices.
"""
import gzip
import random
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DATA = Path(__file__).resolve().parent / "data"
N_LEGACY = 714 * 40320


def pytest_configure(config):
    config.addinivalue_line("markers", "slow: long-running cross-checks (deselect with -m 'not slow')")


def _bitset(d: int) -> np.ndarray:
    raw = gzip.decompress((DATA / f"legacy_d{d}_valid_bitset.bin.gz").read_bytes())
    return np.unpackbits(np.frombuffer(raw, dtype=np.uint8))[:N_LEGACY].astype(bool)


@pytest.fixture(scope="session")
def legacy_d5_valid() -> np.ndarray:
    """Sorted legacy config indices of all 679,680 legacy D5-valid rows."""
    v = np.flatnonzero(_bitset(5))
    assert v.size == 679_680
    return v


@pytest.fixture(scope="session")
def legacy_d7_valid() -> np.ndarray:
    """Sorted legacy config indices of all 16,128 legacy D7-valid rows."""
    v = np.flatnonzero(_bitset(7))
    assert v.size == 16_128
    return v


@pytest.fixture
def rng() -> random.Random:
    return random.Random(12345)
