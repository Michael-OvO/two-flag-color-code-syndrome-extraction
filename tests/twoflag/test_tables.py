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
        t = schedule_kappa(random_schedule(rng), 5)
        assert t[0] == 0 and t.max() <= 5


@pytest.mark.parametrize("cap", (5, 7, 9, 20))
def test_kappa_permutation_identity(cap, rng):
    # kappa_{pi,P}(E) = kappa_{id,P}(pi^{-1} E)
    for _ in range(300):
        s = random_schedule(rng)
        assert np.array_equal(schedule_kappa(s, cap), schedule_kappa_direct(s, cap))


def test_permute_table_is_group_action(rng):
    T = base_kappa(all_placements()[123], 9)
    for _ in range(50):
        a = tuple(rng.sample(range(8), 8))
        b = tuple(rng.sample(range(8), 8))
        assert np.array_equal(permute_table(permute_table(T, b), a), permute_table(T, compose(a, b)))


def test_distinct_base_tables():
    # regression values: 954 placements give 547 distinct uncapped base tables
    # (max kappa = 8); capping at d >= 4 does not merge any of them.
    P = all_placements()
    for cap in (4, 5, 7, 9):
        assert len({base_kappa(p, cap).tobytes() for p in P}) == 547
    assert max(int(base_kappa(p, 20).max()) for p in P) == 8 < KAPPA_UNCAPPED


@pytest.mark.parametrize("d", (3, 5))
def test_fixed_table_matches_explicit_flag_bfs(d):
    code = get_code(d)
    M = fixed_cost_table(code, d)
    ex = fixed_cost_table_explicit(code, d)
    for key in range(len(M)):
        assert int(M[key]) == ex.get(key, d)


@pytest.mark.parametrize("d", (5, 7, 9))
def test_weight4_gadget_never_beats_data(d):
    # every weight-4 pattern is dominated by data columns, so M is the data-only table
    code = get_code(d)
    M = fixed_cost_table(code, d)
    k4 = w4_kappa(d)
    for row in code.weight4:
        keys = block_keys(code, row)
        for E in range(1, 16):
            assert k4[E] >= M[keys[E]]
    data_columns = {(code.syndrome(1 << q) << 1) | 1: 1 for q in range(code.n)}
    assert np.array_equal(M, fixed_cost_table(code, d, generators=data_columns))


# ---------------------------------------------------------------- explicit M check (D7, D9)
def _explicit_fixed_columns(code, data_only: bool = False) -> np.ndarray:
    """Distinct nonzero keys ``((syn << 1 | parity) << nf) | w4 flags`` of the fixed columns."""
    nf = len(code.weight4)
    keys = {((code.syndrome(1 << q) << 1) | 1) << nf for q in range(code.n)}
    if not data_only:
        keys |= {1 << j for j in range(nf)}  # weight-4 flag measurements
        for j, row in enumerate(code.weight4):
            for dm, fm in gadget_location_columns(W4_EVENTS):
                e = code.embed(row, dm)
                keys.add((((code.syndrome(e) << 1) | (e.bit_count() & 1)) << nf) | (fm << j if fm else 0))
    keys.discard(0)
    return np.array(sorted(keys), dtype=np.uint64)


def _subset_table(cols: np.ndarray, h: int) -> tuple[np.ndarray, np.ndarray]:
    """Sorted distinct XORs of subsets of at most h distinct columns, with minimum sizes."""
    xs, sz = [np.zeros(1, dtype=np.uint64)], [np.zeros(1, dtype=np.int64)]
    level = [(np.zeros(1, dtype=np.uint64), np.full(1, -1, dtype=np.int64))]  # (xor, last index)
    for t in range(1, h + 1):
        px, pl = level[-1]
        nx, nl = [], []
        for j in range(len(cols)):
            sel = pl < j
            nx.append(px[sel] ^ cols[j])
            nl.append(np.full(int(sel.sum()), j, dtype=np.int64))
        level.append((np.concatenate(nx), np.concatenate(nl)))
        xs.append(level[-1][0])
        sz.append(np.full(len(level[-1][0]), t, dtype=np.int64))
    x, s = np.concatenate(xs), np.concatenate(sz)
    order = np.lexsort((s, x))
    x, s = x[order], s[order]
    first = np.ones(len(x), dtype=bool)
    first[1:] = x[1:] != x[:-1]
    return x[first], s[first]


def _min_pair(x: np.ndarray, s: np.ndarray, target: int) -> int | None:
    """min |A| + |B| over table entries with xor(A) ^ xor(B) = target (None if no pair)."""
    q = x ^ np.uint64(target)
    idx = np.clip(np.searchsorted(x, q), 0, len(x) - 1)
    hit = x[idx] == q
    return int((s[hit] + s[idx[hit]]).min()) if hit.any() else None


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
    nf = len(code.weight4)
    M = fixed_cost_table(code, d)
    x3, s3 = _subset_table(_explicit_fixed_columns(code), 3)
    x4 = s4 = None
    if d == 9:
        x4, s4 = _subset_table(_explicit_fixed_columns(code, data_only=True), 4)
    rng = np.random.default_rng(d)
    checked = 0
    for v in range(d + 1):
        states = np.flatnonzero(M == v)
        if states.size == 0:
            continue
        for t in rng.choice(states, size=min(40, states.size), replace=False):
            e = _min_pair(x3, s3, int(t) << nf)
            if v <= 6:
                assert e == v, (t, v, e)
            else:
                assert e is None or e >= 7, (t, v, e)
                if x4 is not None:
                    e4 = _min_pair(x4, s4, int(t) << nf)
                    assert (e4 if e4 is not None and e4 < d else d) == v, (t, v, e4)
            checked += 1
    assert checked >= 6 * 40
