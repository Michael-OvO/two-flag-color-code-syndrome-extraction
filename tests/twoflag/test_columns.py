"""The fault columns: counts, gadget identities and the independent construction."""
import pytest
from schedule_sampling import random_schedule

from twoflag import bruteforce
from twoflag.codes import get_code
from twoflag.columns import build_columns, gadget_location_columns
from twoflag.schedule import W4_EVENTS, block_events


@pytest.mark.parametrize("d,ncols", [(3, 7 + 3 + 18), (5, 80), (7, 157), (9, 259)])
def test_column_counts(d, ncols, rng):
    code = get_code(d)
    s = random_schedule(rng) if code.weight8 else None
    cs = build_columns(code, s)
    assert len(cs) == ncols
    assert len(set(cs.labels)) == ncols  # every column is a distinct fault location


def test_location_zero_is_trivial(rng):
    for _ in range(50):
        s = random_schedule(rng)
        cols = gadget_location_columns(s.events())
        assert len(cols) == 12 and cols[0] == (0xFF, 0)
    assert gadget_location_columns(W4_EVENTS) == [(15, 0), (14, 0), (14, 1), (12, 1), (8, 1), (8, 0)]


def test_gadget_reversal_identity(rng):
    # location j of the reversed gadget = prefix of the original = whole stabiliser
    # (data 0xFF, flags hit twice) + suffix 12 - j; so the column sets agree modulo
    # the stabiliser, which has zero syndrome and even parity.
    for _ in range(300):
        s = random_schedule(rng)
        ev = s.events()
        fwd = gadget_location_columns(ev)
        rev = gadget_location_columns(ev[::-1])
        assert [(dm ^ 0xFF, fm) for dm, fm in rev] == [(0, 0)] + fwd[:0:-1]


def _swap_block_flags(keys, code):
    r, base = code.r, len(code.weight4)
    out = set()
    for k in keys:
        sig = k >> 1
        for b in range(len(code.weight8)):
            i, j = r + base + 2 * b, r + base + 2 * b + 1
            if (sig >> i & 1) != (sig >> j & 1):
                sig ^= (1 << i) | (1 << j)
        out.add((sig << 1) | (k & 1))
    return out


@pytest.mark.parametrize("d,count", [(5, 200), (7, 60), (9, 20)])
def test_reversal_invariance_of_column_sets(d, count, rng):
    code = get_code(d)
    for _ in range(count):
        s = random_schedule(rng)
        a = build_columns(code, s).nonzero_key_set()
        b = build_columns(code, s.reversed()).nonzero_key_set()
        # the canonical reversed placement may have its flag labels swapped
        assert a == b or a == _swap_block_flags(b, code)


@pytest.mark.parametrize("d", (5, 7, 9))
def test_independent_column_construction_agrees(d, rng):
    code = get_code(d)
    for _ in range(30):
        s = random_schedule(rng)
        ours = [int(k) for k in build_columns(code, s).keys()]
        theirs = bruteforce.column_keys(code, s.pi, s.placement)
        assert ours == theirs


def test_block_events_uses_pi():
    ev = block_events((7, 6, 5, 4, 3, 2, 1, 0), "1D2DD1DDD2DD")
    assert [x for k, x in ev if k == "d"] == [7, 6, 5, 4, 3, 2, 1, 0]
    assert [x for k, x in ev if k == "f"] == [0, 1, 0, 1]
