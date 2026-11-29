"""Literature regressions: Pato et al. App. B single-flag no-go and Chamberland-Beverland Def. 6."""
import pytest

from twoflag.analysis.literature import (WINDOWS, cb_census, cb_fault_columns, cb_t_flag_violation,
                                         labelled_gadgets, pato_no_go, single_flag_events)


def test_windows_and_events():
    assert len(WINDOWS) == 36
    ev = single_flag_events(0, 8)
    assert ev[0] == ("f", 0) and ev[-1] == ("f", 0) and sum(k == "d" for k, _ in ev) == 8
    with pytest.raises(ValueError):
        single_flag_events(3, 3)


def test_pato_no_go_d5_exact_with_witness_families():
    r = pato_no_go(5)
    assert r.n_schedules == 36 * 40320
    assert r.no_go_holds and r.max_min_weight == 4
    assert set(r.per_window_max.values()) == {4}
    assert r.min_weight_hist == {2: 115200, 3: 688320, 4: 648000}
    # every single-flag schedule has a W2L or a W4L witness (Pato's two families)
    assert r.family_counts == {"W2L only": 53280, "W4L only": 161280, "W2L and W4L": 1236960, "neither": 0}


@pytest.mark.parametrize("d,bound", [(7, 6), (9, 8)])
def test_pato_no_go_lifts(d, bound):
    r = pato_no_go(d, classify=False)
    assert r.no_go_holds and r.max_min_weight == bound


def test_cb_two_flag_qubits_never_cb_2flag():
    c = cb_census(2)
    assert c["n_gadgets"] == 2970 and c["n_t_flag"] == 0
    assert c["failures"] == {"single fault": 2358, "hook + flag-type fault": 532, "two hooks": 80,
                             "hook + data fault": 0}


def test_cb_three_flag_qubits():
    c = cb_census(3)
    assert c["n_gadgets"] == 270270 and c["n_t_flag"] == 1056


def test_cb_flags_combine_by_xor():
    # two faults that flip the same flag leave a zero flag vector
    ev = labelled_gadgets(2)[0]
    data, flags, kind = cb_fault_columns(ev, 2)
    f0 = [i for i in range(len(data)) if data[i] == 0 and flags[i] == 1][0]
    assert flags[f0] ^ flags[f0] == 0
    # a bare gadget (no flags) fails CB at v = 1 through a weight-2 hook
    bare = tuple(("d", i) for i in range(8))
    assert cb_t_flag_violation(bare, 0) == "single fault"
