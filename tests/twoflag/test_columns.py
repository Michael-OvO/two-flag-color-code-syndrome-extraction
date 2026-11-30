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
    schedule = random_schedule(rng) if code.weight8 else None
    columns = build_columns(code, schedule)
    assert len(columns) == ncols
    assert len(set(columns.labels)) == ncols  # every column is a distinct fault location


def test_location_zero_is_trivial(rng):
    for _ in range(50):
        location_columns = gadget_location_columns(random_schedule(rng).events())
        assert len(location_columns) == 12 and location_columns[0] == (0xFF, 0)
    assert gadget_location_columns(W4_EVENTS) == [(15, 0), (14, 0), (14, 1), (12, 1), (8, 1), (8, 0)]


def test_gadget_reversal_identity(rng):
    # location j of the reversed gadget = prefix of the original = whole stabiliser
    # (data 0xFF, flags hit twice) + suffix 12 - j; so the column sets agree modulo
    # the stabiliser, which has zero syndrome and even parity.
    for _ in range(300):
        events = random_schedule(rng).events()
        forward = gadget_location_columns(events)
        backward = gadget_location_columns(events[::-1])
        assert [(data ^ 0xFF, flags) for data, flags in backward] == [(0, 0)] + forward[:0:-1]


def _swap_block_flags(keys, code):
    """The packed column keys with the two flags of every weight-8 block exchanged."""
    first_block_flag_bit = code.r + len(code.weight4)  # position inside the signature (the key without parity)
    swapped = set()
    for key in keys:
        signature = key >> 1
        for block in range(len(code.weight8)):
            flag0, flag1 = first_block_flag_bit + 2 * block, first_block_flag_bit + 2 * block + 1
            if (signature >> flag0 & 1) != (signature >> flag1 & 1):
                signature ^= (1 << flag0) | (1 << flag1)
        swapped.add((signature << 1) | (key & 1))
    return swapped


@pytest.mark.parametrize("d,count", [(5, 200), (7, 60), (9, 20)])
def test_reversal_invariance_of_column_sets(d, count, rng):
    code = get_code(d)
    for _ in range(count):
        schedule = random_schedule(rng)
        forward = build_columns(code, schedule).nonzero_key_set()
        backward = build_columns(code, schedule.reversed()).nonzero_key_set()
        # the canonical reversed placement may have its flag labels swapped
        assert forward == backward or forward == _swap_block_flags(backward, code)


@pytest.mark.parametrize("d", (5, 7, 9))
def test_independent_column_construction_agrees(d, rng):
    code = get_code(d)
    for _ in range(30):
        schedule = random_schedule(rng)
        from_columns_module = [int(key) for key in build_columns(code, schedule).keys()]
        assert from_columns_module == bruteforce.column_keys(code, schedule.pi, schedule.placement)


def test_block_events_uses_pi():
    events = block_events((7, 6, 5, 4, 3, 2, 1, 0), "1D2DD1DDD2DD")
    assert [index for kind, index in events if kind == "d"] == [7, 6, 5, 4, 3, 2, 1, 0]
    assert [index for kind, index in events if kind == "f"] == [0, 1, 0, 1]
