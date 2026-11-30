"""Command lines of the two drivers (twoflag_stim.campaign, twoflag_stim.solver_check)."""
import pytest

from twoflag_stim import campaign, solver_check


@pytest.mark.parametrize("flag", ["--threads", "--procs"])
def test_worker_count_flag_and_its_alias(flag):
    assert campaign.parse_args(["d7valid@7", flag, "3"]).threads == 3
    assert solver_check.parse_args([flag, "3"]).threads == 3


def test_campaign_rejects_unknown_sets_and_experiments():
    assert campaign.parse_args(["d7valid@9", "--exps", "A,AX,B2"]).exps == ["A", "AX", "B2"]
    for argv in (["d8valid@8"], ["d7valid@7", "--exps", "A,C"]):
        with pytest.raises(SystemExit):
            campaign.parse_args(argv)
