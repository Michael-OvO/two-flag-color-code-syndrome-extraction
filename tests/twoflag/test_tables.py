"""The toll tables kappa and the fixed-part table M."""
import numpy as np
import pytest
from schedule_sampling import random_schedule

from twoflag.codes import get_code
from twoflag.columns import gadget_location_columns
from twoflag.schedule import W4_EVENTS, all_placements, compose
from twoflag.tables import (KAPPA_UNCAPPED, base_kappa, block_keys, fixed_cost_table, fixed_cost_table_explicit,
                            permute_table, schedule_kappa, schedule_kappa_direct, w4_kappa)


def test_kappa_zero_and_cap(rng):
    for _ in range(50):
        kappa = schedule_kappa(random_schedule(rng), 5)
        assert kappa[0] == 0 and kappa.max() <= 5


@pytest.mark.parametrize("cap", (5, 7, 9, 20))
def test_kappa_permutation_identity(cap, rng):
    # kappa_{pi,P}(E) = kappa_{id,P}(pi^{-1} E)
    for _ in range(300):
        schedule = random_schedule(rng)
        assert np.array_equal(schedule_kappa(schedule, cap), schedule_kappa_direct(schedule, cap))


def test_permute_table_is_group_action(rng):
    base = base_kappa(all_placements()[123], 9)
    for _ in range(50):
        a = tuple(rng.sample(range(8), 8))
        b = tuple(rng.sample(range(8), 8))
        assert np.array_equal(permute_table(permute_table(base, b), a), permute_table(base, compose(a, b)))


def test_distinct_base_tables():
    # regression values: 954 placements give 547 distinct uncapped base tables
    # (max kappa = 8); capping at d >= 4 does not merge any of them.
    placements = all_placements()
    for cap in (4, 5, 7, 9):
        assert len({base_kappa(placement, cap).tobytes() for placement in placements}) == 547
    assert max(int(base_kappa(placement, 20).max()) for placement in placements) == 8 < KAPPA_UNCAPPED


@pytest.mark.parametrize("d", (3, 5))
def test_fixed_table_matches_explicit_flag_bfs(d):
    code = get_code(d)
    fixed_cost = fixed_cost_table(code, d)  # M_d
    explicit = fixed_cost_table_explicit(code, d)
    for key in range(len(fixed_cost)):
        assert int(fixed_cost[key]) == explicit.get(key, d)


@pytest.mark.parametrize("d", (5, 7, 9))
def test_weight4_gadget_never_beats_data(d):
    # every weight-4 pattern is dominated by data columns, so M is the data-only table
    code = get_code(d)
    fixed_cost = fixed_cost_table(code, d)  # M_d
    w4_toll = w4_kappa(d)
    for row in code.weight4:
        keys = block_keys(code, row)
        for pattern in range(1, 16):
            assert w4_toll[pattern] >= fixed_cost[keys[pattern]]
    data_columns = {(code.syndrome(1 << q) << 1) | 1: 1 for q in range(code.n)}
    assert np.array_equal(fixed_cost, fixed_cost_table(code, d, generators=data_columns))


# ---------------------------------------------------------------- explicit M check (D7, D9)
# M_d is compared with its literal definition by a meet in the middle written out here.  A fixed column is
# packed as ``(state key << n_w4) | weight-4 flag bits``, where the state key is ``(syndrome << 1) | parity``.
def _explicit_fixed_columns(code, data_only: bool = False) -> np.ndarray:
    """The distinct nonzero fixed columns in packed form: data columns and, unless ``data_only``,
    the weight-4 flag columns and the weight-4 location columns."""
    n_w4 = len(code.weight4)
    columns = {((code.syndrome(1 << q) << 1) | 1) << n_w4 for q in range(code.n)}
    if not data_only:
        columns |= {1 << j for j in range(n_w4)}  # weight-4 flag measurements
        for j, row in enumerate(code.weight4):
            for local_data, local_flag in gadget_location_columns(W4_EVENTS):
                error = code.embed(row, local_data)
                state_key = (code.syndrome(error) << 1) | (error.bit_count() & 1)
                columns.add((state_key << n_w4) | (local_flag << j))
    columns.discard(0)
    return np.array(sorted(columns), dtype=np.uint64)


def _subset_xors(columns: np.ndarray, max_size: int) -> tuple[np.ndarray, np.ndarray]:
    """``(xors, sizes)``: the sorted distinct XORs of at most ``max_size`` distinct columns and, for
    each, the size of a smallest subset that produces it."""
    xors_by_size = [np.zeros(1, dtype=np.uint64)]
    # Largest column index of each subset; extending only by larger indices builds every subset once.
    last_index = np.full(1, -1, dtype=np.int64)
    for _ in range(max_size):
        smaller = xors_by_size[-1]
        extended, extended_last = [], []
        for j, column in enumerate(columns):
            extendable = last_index < j
            extended.append(smaller[extendable] ^ column)
            extended_last.append(np.full(int(extendable.sum()), j, dtype=np.int64))
        xors_by_size.append(np.concatenate(extended))
        last_index = np.concatenate(extended_last)
    xors = np.concatenate(xors_by_size)
    sizes = np.concatenate([np.full(len(level), size, dtype=np.int64) for size, level in enumerate(xors_by_size)])
    order = np.lexsort((sizes, xors))  # by XOR, the smallest subset of each XOR first
    xors, sizes = xors[order], sizes[order]
    is_first = np.ones(len(xors), dtype=bool)
    is_first[1:] = xors[1:] != xors[:-1]
    return xors[is_first], sizes[is_first]


def _min_pair_size(xors: np.ndarray, sizes: np.ndarray, target: int) -> int | None:
    """min |A| + |B| over two listed subsets with xor(A) ^ xor(B) = target; None if there is no such pair."""
    partners = xors ^ np.uint64(target)
    position = np.clip(np.searchsorted(xors, partners), 0, len(xors) - 1)
    found = xors[position] == partners
    return int((sizes[found] + sizes[position[found]]).min()) if found.any() else None


STATES_PER_VALUE = 40  # states sampled for each value of M_d


@pytest.mark.parametrize("d", (7, 9))
def test_fixed_table_matches_explicit_mitm_sampled(d):
    """M_d against the literal definition (explicit weight-4 flag bits) on sampled states.

    Subsets of <= 3 distinct fixed columns on each side give the exact minimum
    for values <= 6 and prove ">= 7" otherwise.  For D9 the values 7 and 8 are
    pinned with data-only subsets of <= 4 per side (an upper bound that, with
    the ">= 7" bound and the weight-4 dominance test, is exact; the full M_9 is
    re-proved independently by certify/certcheck for every D9-valid schedule).
    """
    code = get_code(d)
    n_w4 = len(code.weight4)
    fixed_cost = fixed_cost_table(code, d)  # M_d
    all_columns = _subset_xors(_explicit_fixed_columns(code), 3)
    data_columns = _subset_xors(_explicit_fixed_columns(code, data_only=True), 4) if d == 9 else None
    rng = np.random.default_rng(d)
    checked = 0
    for value in range(d + 1):
        states = np.flatnonzero(fixed_cost == value)
        if states.size == 0:
            continue
        for state in rng.choice(states, size=min(STATES_PER_VALUE, states.size), replace=False):
            target = int(state) << n_w4  # the state with all weight-4 flags clear
            explicit = _min_pair_size(*all_columns, target)
            if value <= 6:
                assert explicit == value, (state, value, explicit)
            else:
                assert explicit is None or explicit >= 7, (state, value, explicit)
                if data_columns is not None:
                    data_only = _min_pair_size(*data_columns, target)
                    capped = data_only if data_only is not None and data_only < d else d
                    assert capped == value, (state, value, data_only)
            checked += 1
    assert checked >= 6 * STATES_PER_VALUE
