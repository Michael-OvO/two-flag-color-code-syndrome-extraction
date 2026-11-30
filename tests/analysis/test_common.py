"""The shared helpers agree with the core conventions and with their definitions."""
import numpy as np
import pytest

from twoflag.analysis import common, structure
from twoflag.analysis.common import (KAPPA_UNCAPPED, PATTERNS, PERMS, all_pattern_actions, base_tables,
                                     local_to_time_all, pattern_action, perm_rank, schedule_toll_table)
from twoflag.codes import get_code
from twoflag.schedule import N_PERMS, Schedule, all_placements, lehmer_rank, lehmer_unrank
from twoflag.tables import base_kappa, permute_table

SAMPLE_RANKS = np.random.default_rng(0).choice(N_PERMS, 50, replace=False)


def test_perm_rank_is_the_core_lehmer_rank():
    assert all(tuple(PERMS[r]) == lehmer_unrank(r) for r in range(N_PERMS))
    assert np.array_equal(perm_rank(PERMS), np.arange(N_PERMS))
    for r in SAMPLE_RANKS:
        assert perm_rank(PERMS[r]) == r == lehmer_rank(PERMS[r])
    assert perm_rank(PERMS[SAMPLE_RANKS].reshape(5, 10, 8)).shape == (5, 10)


def test_pattern_actions():
    sigma = (1, 2, 0, 3, 4, 5, 7, 6)
    action = pattern_action(sigma)
    assert action[0b00000001] == 0b00000010 and action[0b01000100] == 0b10000001
    for r in SAMPLE_RANKS:
        assert np.array_equal(all_pattern_actions()[r], pattern_action(PERMS[r]))


def test_local_to_time_matches_the_core():
    for r in SAMPLE_RANKS:
        assert np.array_equal(local_to_time_all()[r], permute_table(PATTERNS, PERMS[r]))


def test_base_tables_are_uncapped():
    tables = base_tables()
    assert tables.max() == 8 < KAPPA_UNCAPPED
    for pid in (0, 100, 477, 953):
        assert np.array_equal(tables[pid], base_kappa(all_placements()[pid], 2 * KAPPA_UNCAPPED))


@pytest.mark.parametrize("d", (5, 7, 9))
def test_block_minimum_matches_its_definition(d):
    rng = np.random.default_rng(d)
    schedules = list(zip(rng.integers(0, common.N_PLACEMENTS, 40).tolist(), rng.integers(0, N_PERMS, 40).tolist()))
    for block, danger in enumerate(common.danger_profiles(d)):
        minimum = structure.block_minimum(d, block)
        for pid, rank in schedules:
            toll = schedule_toll_table(Schedule.from_ids(pid, PERMS[rank])).astype(int)
            assert minimum[pid, rank] == min(d, int((toll + danger).min()))


def test_coset_weight_is_the_minimum_weight_of_a_data_error():
    code = get_code(5)
    weight = common.coset_weight_table(code, 5)
    for syndrome, parity in ((0, 1), (0, 0), (0b101, 1), (0b10010, 0)):
        error = common.min_weight_data_error(5, syndrome, parity, 5)
        expected = 5 if error is None else len(error)
        assert weight[(syndrome << 1) | parity] == expected
