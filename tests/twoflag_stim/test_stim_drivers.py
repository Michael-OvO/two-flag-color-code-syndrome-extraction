"""Command lines and summaries of the two drivers (twoflag_stim.campaign,
twoflag_stim.solver_check)."""
import gzip
import json

import pytest

from twoflag_stim import campaign, solver_check


@pytest.mark.parametrize("flag", ["--threads", "--procs"])
def test_worker_count_flag_and_its_alias(flag):
    assert campaign.parse_args(["d7valid@7", flag, "3"]).threads == 3
    assert solver_check.parse_args([flag, "3"]).threads == 3


def test_worker_count_defaults_to_twoflag_threads(monkeypatch):
    monkeypatch.setenv("TWOFLAG_THREADS", "3")
    assert campaign.default_threads() == 3
    assert campaign.parse_args(["d7valid@7"]).threads == 3 == solver_check.parse_args([]).threads
    assert campaign.parse_args(["d7valid@7", "--threads", "2"]).threads == 2
    monkeypatch.delenv("TWOFLAG_THREADS")
    assert campaign.default_threads() >= 1


def test_results_dir_option(tmp_path):
    assert campaign.parse_args(["d7valid@7"]).results_dir == campaign.RESULTS_DIR
    assert solver_check.parse_args([]).results_dir == campaign.RESULTS_DIR
    assert campaign.parse_args(["d7valid@7", "--results-dir", str(tmp_path)]).results_dir == tmp_path
    assert solver_check.parse_args(["--results-dir", str(tmp_path)]).results_dir == tmp_path


def test_solver_check_defaults_are_the_parameters_of_the_stored_validation():
    """The documented command (no options) reruns the stored solver_validation.json."""
    stored = json.loads((campaign.RESULTS_DIR / "solver_validation.json").read_text())
    args = solver_check.parse_args([])
    for experiment in ("A", "AX", "B2"):
        assert stored["d5"][experiment]["n"] == args.n5 + args.n5valid == 400
    assert stored["d5"]["Both_vs_milp_per_observable"]["n_circuits"] == args.nboth == 100
    assert stored["d7"]["A"]["n"] == stored["d7"]["AX"]["n"] == len(stored["d7"]["records"]) == args.n7 == 30
    assert args.seed == 7


def test_campaign_rejects_unknown_sets_and_experiments():
    assert campaign.parse_args(["d7valid@9", "--exps", "A,AX,B2"]).exps == ["A", "AX", "B2"]
    for argv in (["d8valid@8"], ["d7valid@7", "--exps", "A,C"]):
        with pytest.raises(SystemExit):
            campaign.parse_args(argv)


def test_solver_check_summary_counts_mismatches_and_unsolved_references():
    Pair = solver_check.Pair
    d5 = [{"pid": 1, "pi": "01234567", "tag": "random", "A": Pair(3, 3), "AX": Pair(3, 4), "B2": Pair(5, 5),
           "Both_milp": [Pair(3, 3), Pair(4, 5)]}]
    d7 = [{"pid": 2, "pi": "01234567", "tag": "d7valid", "A": Pair(7, None), "AX": Pair(6, 7)}]
    summary = solver_check.summarize(d5, d7)
    assert summary["d5"]["A"] == {"n": 1, "n_mismatch": 0, "hist": {"3": 1}, "mismatches": []}
    assert summary["d5"]["AX"] == {"n": 1, "n_mismatch": 1, "hist": {"3": 1}, "mismatches": d5}
    assert summary["d5"]["Both_vs_milp_per_observable"] == {"n_circuits": 1, "n_mismatch": 1,
                                                            "hist": {"3": 1, "4": 1}}
    assert summary["d7"]["A"] == {"n": 1, "n_unsolved_milp": 1, "n_mismatch": 0}  # unsolved is not a mismatch
    assert summary["d7"]["AX"] == {"n": 1, "n_unsolved_milp": 0, "n_mismatch": 1}
    assert json.loads(json.dumps(summary["d7"]["records"][0]["A"])) == [7, None]  # stored as [exact, reference]


def test_campaign_summary_and_csv_of_one_and_two_observable_experiments(tmp_path, monkeypatch):
    records = [dict(pid=3, pi="01234567", legacy_idx=None, expected=5, A=5, Both=[5, 4], t_A=0.1, t_Both=0.3,
                    seconds=0.4, witness={"Both:1": ["fault"]}),
               dict(pid=2, pi="76543210", legacy_idx=17, expected=5, A=5, Both=[5, 5], t_A=0.1, t_Both=0.1,
                    seconds=0.2)]
    summary = campaign.summarize("d5rand@5", 5, ["A", "Both"], records, wall=1.0, mapping=None)
    assert summary["per_experiment"]["A"] == {"hist": {"5": 2}, "n_match": 2, "n_mismatch": 0, "mismatches": []}
    both = summary["per_experiment"]["Both"]
    assert (both["hist"], both["n_match"], both["n_mismatch"]) == ({"(5, 4)": 1, "(5, 5)": 1}, 1, 1)
    assert both["mismatches"] == [{"pid": 3, "pi": "01234567", "legacy_idx": None, "expected": 5, "Both": [5, 4],
                                   "placement": campaign.placement_by_id(3), "witness": {"Both:1": ["fault"]}}]
    monkeypatch.setattr(campaign, "RESULTS_DIR", tmp_path / "default")
    campaign.write_outputs("stem", summary, records, ["A", "Both"])                          # the default directory
    campaign.write_outputs("stem", summary, records, ["A", "Both"], tmp_path / "given")     # --results-dir
    for results_dir in (tmp_path / "default", tmp_path / "given"):
        assert gzip.open(results_dir / "stem.csv.gz", "rt").read().splitlines() == [
            "placement_id,pi,legacy_config_index,expected,A,Both,seconds",
            "2,76543210,17,5,5,5/5,0.200",
            "3,01234567,,5,5,5/4,0.400"]
        assert json.loads((results_dir / "stem.json").read_text())["per_experiment"] == summary["per_experiment"]
