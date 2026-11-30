"""The sparse block DP (proof/checks/lib/dp.py) against a plain reference.

``reference_min_bad_weight`` evaluates the reduction theorem with Python
dicts, one step of the theorem per line.  The fast DP must return the same
value for every table, capped or not, with and without dominance pruning."""
import numpy as np
import pytest

from common import (LOGICAL_KEY, BlockDP, Code, canonical_placements, kappa, load_valid, min_bad_weight, mu_table,
                    random_schedules)


def reference_min_bad_weight(code, table, d, fixed_cost, prune) -> int:
    """min(d, min over one pattern E_b per block of sum_b table[E_b] + fixed_cost[sum_b key_b(E_b) + LOGICAL_KEY])."""
    cost_of_state = {0: 0}                      # state reached by the patterns chosen so far -> least total toll
    for row in code.w8:
        keys = code.block_keys(row)
        toll_of_key = {}                        # the cheapest nonzero pattern of this block for every key
        for E in range(1, 256):
            toll, key = int(table[E]), int(keys[E])
            if toll >= d or (prune and toll >= int(fixed_cost[key])):
                continue
            toll_of_key[key] = min(toll, toll_of_key.get(key, d))
        extended = dict(cost_of_state)          # E_b = 0 keeps the state
        for state, cost in cost_of_state.items():
            for key, toll in toll_of_key.items():
                if cost + toll < extended.get(state ^ key, d):
                    extended[state ^ key] = cost + toll
        cost_of_state = extended
    return min(d, min(cost + int(fixed_cost[state ^ LOGICAL_KEY]) for state, cost in cost_of_state.items()))


def schedules(d: int, n_random: int, n_valid: int, seed: int):
    """Random schedules and, if the sweep results are present, listed valid ones."""
    gen = np.random.default_rng(seed)
    cases = random_schedules(n_random, gen)
    valid = load_valid(d)
    if valid:
        placements = canonical_placements()
        for i in gen.choice(len(valid), n_valid, replace=False):
            placement_id, pi = valid[int(i)]
            cases.append((pi, placements[placement_id]))
    return cases


@pytest.mark.parametrize("d, n_random, n_valid, prune", [
    (5, 150, 30, True), (5, 150, 30, False),
    (7, 25, 10, True), (7, 25, 10, False),
    (9, 2, 2, True),
    pytest.param(9, 2, 2, False, marks=pytest.mark.slow),       # the unpruned reference needs about a minute at D9
])
def test_equals_reference(d, n_random, n_valid, prune):
    code = Code(d)
    mu = mu_table(d, d)
    dp = BlockDP(code, d, mu, prune)
    for pi, seq in schedules(d, n_random, n_valid, seed=d):
        capped = kappa(pi, seq, cap=d)
        expected = reference_min_bad_weight(code, capped, d, mu, prune)
        assert dp.min_bad_weight(capped) == expected
        assert dp.min_bad_weight(kappa(pi, seq)) == expected            # uncapped tolls give the same capped value
        assert min_bad_weight(code, capped, d, prune, mu) == expected   # the one-off function


@pytest.mark.parametrize("d, bound, mu_cap", [(5, 3, 5), (5, 5, 6), (5, 11, 11), (7, 5, 7), (7, 13, 13)])
def test_equals_reference_for_other_bounds(d, bound, mu_cap):
    """The DP bound and the cap of the fixed-part table are independent parameters."""
    code = Code(d)
    mu = mu_table(d, mu_cap)
    for pi, seq in schedules(d, 12, 0, seed=100 + bound):
        for prune in (True, False):
            table = kappa(pi, seq)
            reference = reference_min_bad_weight(code, table, bound, mu, prune)
            assert min_bad_weight(code, table, bound, prune, mu) == reference


def test_equals_reference_on_arbitrary_tables():
    """Tables that are not toll tables of any gadget."""
    gen = np.random.default_rng(7)
    for d in (5, 7):
        code = Code(d)
        mu = mu_table(d, d)
        for _ in range(15):
            table = gen.integers(1, d + 3, 256)
            table[0] = 0
            for prune in (True, False):
                assert min_bad_weight(code, table, d, prune, mu) == reference_min_bad_weight(code, table, d, mu, prune)


def test_d5_is_the_one_block_formula():
    """With one block the theorem is a single minimum over the 256 patterns."""
    code = Code(5)
    mu = mu_table(5, 5).astype(np.int64)
    keys = code.block_keys(code.w8[0])
    for pi, seq in schedules(5, 300, 0, seed=1):
        table = kappa(pi, seq, cap=5)
        assert min_bad_weight(code, table, 5, False, mu) == min(5, int(np.min(table + mu[keys ^ LOGICAL_KEY])))


def test_no_blocks():
    """D3 has no weight-8 check: w* is the weight of the least logical data error."""
    assert min_bad_weight(Code(3), None, 3) == 3
    assert min_bad_weight(Code(3), None, 2) == 2


def test_cached_values_do_not_depend_on_evaluation_order():
    code = Code(7)
    cases = schedules(7, 20, 5, seed=3)
    tables = [kappa(pi, seq, cap=7) for pi, seq in cases]
    forward = BlockDP(code)
    backward = BlockDP(code)
    values = [forward.min_bad_weight(table) for table in tables]
    assert [backward.min_bad_weight(table) for table in reversed(tables)] == values[::-1]
    assert [BlockDP(code).min_bad_weight(table) for table in tables] == values


def test_bound_must_fit_the_packed_cost():
    with pytest.raises(ValueError):
        BlockDP(Code(5), d=33)
