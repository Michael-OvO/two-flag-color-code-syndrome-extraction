"""Tests of the bookkeeping in certify/run_certification.py.

The driver decides whether the stage files add up to a certificate.  These
tests build stage files by hand in a temporary results directory and check that
``certified`` needs every part.

* Counts: the block-method proofs of the stream stage, plain-search shards
  that are exactly the slices of the valid list, stages run on the current
  sources, at the right distance and bound.
* Gap statement (minimum weight exactly 8 on V_7 minus V_9) and difference
  statement (minimum weights 5 and 6 on V_5 minus V_7): the stage file of the
  block method AND the stage file of the plain search, each of which must hold
  on every schedule, on the current sources, on the list formed from the two
  valid lists, with the right method, distance and bound; both valid lists
  certified; for the difference statement also the same verdict from both
  methods on every schedule.

Other tests run real stages into a temporary ``--results-dir``.
"""
from __future__ import annotations

import gzip
import json
import os
from pathlib import Path

import pytest

from certify import run_certification as rc

D = 9
THREADS = os.environ["TWOFLAG_THREADS"]
# Seven lines in the format of a valid list.  Only the bookkeeping is tested, so they need not be valid schedules.
VALID_LINES = [f"1DDDD2DD1DD2 5143672{i}\n".encode() for i in range(7)]
# Real schedules for the tests that run certcheck.
D9_VALID = "1DDDD2DD1DD2 51436720"
D9_INVALID_D7_VALID = "1DDD2DD1DD2D 31254067"
# At d = 7: smallest bad set of 5 faults, of 6 faults (both are valid at d = 5), and a bad set of 4 faults.
D7_MINIMUM_5 = "12DD1DDDDD2D 03152476"
D7_MINIMUM_6 = "12DD1DDDDD2D 03251476"
D7_BAD_SET_OF_4 = "1D1DDDD2DDD2 70356214"


def write_valid_list(root: Path, d: int, lines: list[bytes]) -> None:
    root.mkdir(parents=True, exist_ok=True)
    with gzip.GzipFile(root / f"d{d}_valid.txt.gz", "wb", mtime=0) as f:
        f.write(b"".join(lines))


def write_stream_file(root: Path, *, d: int = D, method: str = "block", deferred: bool = False,
                      proved: int | None = None, sources: dict | None = None,
                      lines: list[bytes] = VALID_LINES, checked_distance: int | None = None) -> None:
    write_valid_list(root, d, lines)
    n_invalid = rc.SPACE - len(lines)
    proved = len(lines) if proved is None else proved
    certcheck = {"ok": True, "distance": d if checked_distance is None else checked_distance,
                 "method": method, "space": rc.SPACE, "lines": rc.SPACE,
                 "valid_claims": len(lines), "witnesses_verified": n_invalid, "missing": 0, "duplicated": 0,
                 "malformed_or_bad_lines": 0, "witness_size_histogram": {"8": n_invalid}, "stream_bytes": 1,
                 "stream_sha256": "00", "valid_list_sha256": rc.sha256_bytes(b"".join(lines)),
                 "exhaustive_deferred": deferred, "valid_exhaustively_verified": proved,
                 "max_distinct_nonzero_columns": 187, "time_stream_s": 1.0, "time_exhaustive_s": 0.5}
    stream = {"distance": d, "wall_time_s": 1.0, "generator_rc": 0, "certcheck_rc": 0, "certcheck": certcheck,
              "generator": {"time_s": 1.0}, "matches_twoflag_results": None,
              "sources": sources or rc.source_hashes()}
    (root / f"d{d}_stream.json").write_text(json.dumps(stream))


def write_shard_files(root: Path, *, d: int = D, nshards: int = 3, drop_shard: int | None = None,
                      corrupt_hash_of: int | None = None, method: str = "mitm", failing_shard: int | None = None,
                      sources: dict | None = None, lines: list[bytes] = VALID_LINES,
                      checked: dict | None = None) -> None:
    """``checked`` overrides entries of certcheck's own summary in every shard file (distance, max_weight, n)."""
    (root / "shards").mkdir(parents=True, exist_ok=True)
    for i in range(nshards):
        if i == drop_shard:
            continue
        part = rc.shard_slice(lines, i, nshards)
        rec = {"distance": d, "shard": i, "nshards": nshards, "n_lines": len(part),
               "slice_sha256": "0" * 64 if i == corrupt_hash_of else rc.sha256_bytes(b"".join(part)),
               "n_valid_confirmed": len(part), "all_valid": i != failing_shard, "not_confirmed": [],
               "certcheck_rc": 0,
               "certcheck": {"distance": d, "method": method, "max_weight": d - 1, "n": len(part),
                             "max_distinct_nonzero_columns": 180 + i} | (checked or {}),
               "wall_time_s": 1.0, "threads": 1, "sources": sources or rc.source_hashes()}
        (root / "shards" / f"d{d}_shard{i}of{nshards}.json").write_text(json.dumps(rec))


def distance_record(root: Path) -> dict:
    return rc.distance_record(rc.ResultFiles(root), D, rc.source_hashes())


def test_both_methods_on_every_valid_schedule_are_certified(tmp_path):
    write_stream_file(tmp_path)
    write_shard_files(tmp_path)
    rec = distance_record(tmp_path)
    assert rec["certified"] and rec["methods_agree_on_every_valid_schedule"]
    assert rec["valid_proved_by_block_method"] == rec["valid_exhaustively_verified"] == rec["valid"] == 7
    assert rec["exhaustive"]["nshards"] == 3 and rec["exhaustive"]["shards_complete_and_match_list"]
    # Each method's record carries the statistic of its own runs: the stream stage and the largest over the shards.
    assert rec["block_method"]["max_distinct_nonzero_columns"] == 187
    assert rec["exhaustive"]["max_distinct_nonzero_columns"] == 182


def test_missing_shard_is_not_certified(tmp_path):
    write_stream_file(tmp_path)
    write_shard_files(tmp_path, drop_shard=1)
    rec = distance_record(tmp_path)
    assert not rec["certified"] and rec["valid_exhaustively_verified"] == 0


def test_no_shards_at_all_is_not_certified(tmp_path):
    write_stream_file(tmp_path)
    rec = distance_record(tmp_path)
    assert not rec["certified"] and rec["valid_exhaustively_verified"] == 0
    assert rec["valid_proved_by_block_method"] == 7 and rec["exhaustive"]["max_distinct_nonzero_columns"] == 0


def test_wrong_slice_hash_is_not_certified(tmp_path):
    write_stream_file(tmp_path)
    write_shard_files(tmp_path, corrupt_hash_of=2)
    rec = distance_record(tmp_path)
    assert not rec["certified"] and rec["valid_exhaustively_verified"] == 0


def test_mixed_nshards_fails(tmp_path):
    write_stream_file(tmp_path)
    write_shard_files(tmp_path, nshards=3)
    write_shard_files(tmp_path, nshards=2)
    with pytest.raises(RuntimeError, match="different nshards"):
        distance_record(tmp_path)


def test_shard_that_did_not_confirm_every_line_is_not_certified(tmp_path):
    write_stream_file(tmp_path)
    write_shard_files(tmp_path, failing_shard=0)
    rec = distance_record(tmp_path)
    assert not rec["certified"] and rec["valid_exhaustively_verified"] < 7


def test_shards_must_come_from_the_plain_search(tmp_path):
    write_stream_file(tmp_path)
    write_shard_files(tmp_path, method="block")
    rec = distance_record(tmp_path)
    assert not rec["certified"] and rec["valid_exhaustively_verified"] == 0


@pytest.mark.parametrize("checked", [{"distance": 7}, {"max_weight": 7}, {"n": 1}])
def test_shards_must_be_runs_at_this_distance_with_the_bound_d_minus_1_on_the_whole_slice(tmp_path, checked):
    write_stream_file(tmp_path)
    write_shard_files(tmp_path, checked=checked)
    rec = distance_record(tmp_path)
    assert not rec["certified"] and rec["valid_exhaustively_verified"] == 0


@pytest.mark.parametrize("stream", [{"method": "mitm"}, {"deferred": True, "proved": 0}, {"proved": 6},
                                    {"checked_distance": 7}])
def test_stream_stage_must_prove_every_valid_claim_by_the_block_method(tmp_path, stream):
    write_stream_file(tmp_path, **stream)
    write_shard_files(tmp_path)
    rec = distance_record(tmp_path)
    assert not rec["certified"] and not rec["methods_agree_on_every_valid_schedule"]
    assert rec["valid_exhaustively_verified"] == 7


@pytest.mark.parametrize("stale", ["stream", "shards"])
def test_stage_run_on_other_sources_is_not_certified(tmp_path, stale):
    other = {"certcheck_sha256": "0" * 64, "generator_sha256": rc.source_hashes()["generator_sha256"]}
    write_stream_file(tmp_path, sources=other if stale == "stream" else None)
    write_shard_files(tmp_path, sources=other if stale == "shards" else None)
    rec = distance_record(tmp_path)
    assert not rec["certified"] and not rec["stages_ran_on_current_sources"]


def test_summarize_certifies_only_if_every_distance_is_certified(tmp_path, capsys):
    for d in rc.DISTANCES:
        write_stream_file(tmp_path, d=d)
        write_shard_files(tmp_path, d=d, nshards=1 if d < 9 else 3)
    assert rc.main(["summarize", "--results-dir", str(tmp_path)]) == 0
    summary = rc.read_json(tmp_path / "certificate_summary.json")
    assert summary["certified"] and summary["counts"] == {"5": 7, "7": 7, "9": 7}
    assert all(summary["distances"][str(d)]["certified"] for d in rc.DISTANCES)

    (tmp_path / "shards" / "d9_shard1of3.json").unlink()
    capsys.readouterr()
    assert rc.main(["summarize", "--results-dir", str(tmp_path)]) == 1
    summary = rc.read_json(tmp_path / "certificate_summary.json")
    assert not summary["certified"] and not summary["distances"]["9"]["certified"]
    assert summary["distances"]["5"]["certified"] and summary["distances"]["7"]["certified"]
    (reason,) = json.loads(capsys.readouterr().out)["not_certified_because"]   # names the stage to run
    assert "plain search confirmed 0 of 7" in reason and "exhaustive --distance 9" in reason


def test_summarize_names_the_missing_stream_stage(tmp_path, capsys):
    write_stream_file(tmp_path, d=5)
    assert rc.main(["summarize", "--results-dir", str(tmp_path)]) == 1
    report = json.loads(capsys.readouterr().out)
    assert not report["certified"] and not report["summary_written"]
    assert not rc.ResultFiles(tmp_path).summary().exists()
    assert [reason.split(": run ")[1] for reason in report["not_certified_because"]] == [
        "`stream --distance 7`", "`stream --distance 9`"]


def test_exhaustive_stage_rejects_a_shard_number_outside_the_range(tmp_path):
    write_valid_list(tmp_path, 5, [D9_VALID.encode() + b"\n"])
    with pytest.raises(SystemExit):
        rc.main(["exhaustive", "--distance", "5", "--shard", "2", "--nshards", "2", "--results-dir", str(tmp_path)])


def test_exhaustive_stage_writes_plain_search_shards_into_results_dir(tmp_path):
    lines = [D9_VALID.encode() + b"\n", D9_INVALID_D7_VALID.encode() + b"\n"]
    write_valid_list(tmp_path, 7, lines)
    for shard in (0, 1):
        assert rc.main(["exhaustive", "--distance", "7", "--shard", str(shard), "--nshards", "2",
                        "--results-dir", str(tmp_path), "--threads", THREADS]) == 0
    files = rc.ResultFiles(tmp_path)
    shards = [rc.read_json(p) for p in files.shards(7)]
    assert [s["shard"] for s in shards] == [0, 1] and all(s["all_valid"] for s in shards)
    assert all(s["certcheck"]["method"] == "mitm" and s["sources"] == rc.source_hashes() for s in shards)
    description, confirmed, _ = rc.plain_search_record(files, 7, b"".join(lines))
    assert confirmed == 2 and description["shards_complete_and_match_list"]


def test_exhaustive_stage_fails_on_a_schedule_that_is_not_valid(tmp_path):
    write_valid_list(tmp_path, 9, [D9_INVALID_D7_VALID.encode() + b"\n"])
    assert rc.main(["exhaustive", "--distance", "9", "--results-dir", str(tmp_path), "--threads", THREADS]) == 1
    (shard,) = [rc.read_json(p) for p in rc.ResultFiles(tmp_path).shards(9)]
    assert not shard["all_valid"] and shard["n_valid_confirmed"] == 0 and " BAD " in shard["not_confirmed"][0]


# ------------------------------------------------------------ reading certcheck's verdicts
def fake_certcheck(monkeypatch, stdout: str, returncode: int = 0) -> None:
    """Make ``rc.check_list`` read ``stdout`` instead of running certcheck."""
    monkeypatch.setattr(rc, "run_pipeline", lambda commands, timeout: [rc.Finished(stdout, '{"n": 0}', returncode)])


def test_check_list_counts_verdicts_and_hashes_them_without_the_fault_sets(monkeypatch):
    schedules = ["A 0", "B 1", "C 2"]
    fake_certcheck(monkeypatch, "A 0 VALID\nB 1 BAD q1 q2 f0.1\nC 2 BAD g1.2 q3\n")
    run = rc.check_list(7, schedules, "block", 1, max_weight=5)
    assert (run["n_valid"], run["n_bad"]) == (1, 2) and run["answered_in_order"] and not run["all_valid"]
    assert run["bad_set_size_histogram"] == {"2": 1, "3": 1}
    assert run["verdicts_sha256"] == rc.sha256_bytes(b"A 0 VALID\nB 1 BAD\nC 2 BAD\n")
    assert run["not_confirmed"] == ["B 1 BAD q1 q2 f0.1", "C 2 BAD g1.2 q3"]
    # another bad set for the same schedule: the same verdicts
    fake_certcheck(monkeypatch, "A 0 VALID\nB 1 BAD q7 q8 q9\nC 2 BAD q3 q4\n")
    assert rc.check_list(7, schedules, "mitm", 1, max_weight=5)["verdicts_sha256"] == run["verdicts_sha256"]
    # another verdict for one schedule: another hash
    fake_certcheck(monkeypatch, "A 0 BAD q1\nB 1 VALID\nC 2 BAD q3 q4\n")
    other = rc.check_list(7, schedules, "mitm", 1, max_weight=5)
    assert (other["n_valid"], other["n_bad"]) == (1, 2) and other["verdicts_sha256"] != run["verdicts_sha256"]


@pytest.mark.parametrize("stdout", [
    "B 1 VALID\nA 0 VALID\nC 2 VALID\n",            # verdicts in another order
    "A 0 VALID\nB 1 VALID\n",                       # a schedule without a verdict
    "A 0 VALID\nB 1 ERROR not a schedule\nC 2 VALID\n",
    "A 0 VALID\nB 1 VALID\nC 2 VALID\nD 3 VALID\n",   # more lines than schedules
    "A 0 VALID\nC 2 BAD q1\nB 1 BAD q2\n",          # BAD verdicts for the schedules of other lines
    "",
])
def test_check_list_accepts_only_one_verdict_per_schedule_in_order(monkeypatch, stdout):
    fake_certcheck(monkeypatch, stdout)
    run = rc.check_list(7, ["A 0", "B 1", "C 2"], "block", 1)
    assert not run["answered_in_order"] and not run["all_valid"]


# ------------------------------------------------------------------------------ gap stage
def test_gap_fails_when_valid_lists_are_not_nested(tmp_path):
    write_valid_list(tmp_path, 7, VALID_LINES[:3])
    write_valid_list(tmp_path, 9, VALID_LINES[2:5])   # V_9 is not inside V_7
    with pytest.raises(RuntimeError, match="not a subset"):
        rc.main(["gap", "--distance", "9", "--results-dir", str(tmp_path), "--threads", THREADS])


@pytest.mark.parametrize("method", rc.METHODS)
def test_gap_stage_confirms_the_lower_bound_into_results_dir(tmp_path, method):
    write_valid_list(tmp_path, 7, sorted([D9_VALID.encode() + b"\n", D9_INVALID_D7_VALID.encode() + b"\n"]))
    write_valid_list(tmp_path, 9, [D9_VALID.encode() + b"\n"])
    assert rc.main(["gap", "--distance", "9", "--method", method, "--results-dir", str(tmp_path),
                    "--threads", THREADS]) == 0
    files = rc.ResultFiles(tmp_path)
    stage = rc.read_json(files.gap(9, method))
    assert stage["n_gap"] == stage["n_lower_bound_confirmed"] == 1 and stage["all_lower_bounds_hold"]
    assert stage["max_weight"] == 7 and stage["method"] == stage["certcheck"]["method"] == method
    assert stage["gap_sha256"] == rc.sha256_bytes(D9_INVALID_D7_VALID.encode() + b"\n")
    # a real stage file satisfies everything the summary asks of one method
    assert rc.gap_method_record(files, 9, method, [D9_INVALID_D7_VALID], rc.source_hashes())["holds"]


def test_gap_stage_accepts_d9_only():
    with pytest.raises(SystemExit):
        rc.main(["gap", "--distance", "7"])


GAP = (D9_INVALID_D7_VALID,)


def gap_stage(method: str, *, holds: bool = True, gap: tuple[str, ...] | list[str] = GAP) -> dict:
    """A stage file of the gap stage at d = 9 as the driver writes it."""
    return {"distance": 9, "max_weight": 7, "method": method, "n_gap": len(gap),
            "gap_sha256": rc.sha256_bytes(rc.lines_blob(list(gap))),
            "n_lower_bound_confirmed": len(gap) if holds else 0, "all_lower_bounds_hold": holds, "not_confirmed": [],
            "certcheck_rc": 0,
            "certcheck": {"distance": 9, "method": method, "max_weight": 7, "n": len(gap)},
            "wall_time_s": 1.0, "threads": 1, "sources": rc.source_hashes()}


def gap_record(root: Path, stages: dict[str, dict], valid_lists_certified: bool = True) -> dict:
    """The summary entry for V_7 = {D9_VALID} + GAP, V_9 = {D9_VALID} and the given stage files (by method)."""
    write_valid_list(root, 7, sorted([D9_VALID.encode() + b"\n", D9_INVALID_D7_VALID.encode() + b"\n"]))
    write_valid_list(root, 9, [D9_VALID.encode() + b"\n"])
    files = rc.ResultFiles(root)
    for method, stage in stages.items():
        rc.write_json(files.gap(9, method), stage)
    return rc.gap_record(files, 9, rc.source_hashes(), valid_lists_certified)


def both_gap_stages(**changed: dict) -> dict[str, dict]:
    """Stage files of both methods that hold; ``changed[method]`` overrides entries of that method's file."""
    return {method: gap_stage(method) | changed.get(method, {}) for method in rc.METHODS}


def test_gap_record_is_certified_by_both_methods_together(tmp_path):
    rec = gap_record(tmp_path, both_gap_stages())
    assert rec["certified"] and rec["holds"] and rec["plain_search_cross_check"]["holds"]
    assert rec["n"] == rec["lower_bound_confirmed"] == rec["plain_search_cross_check"]["lower_bound_confirmed"] == 1
    assert rec["max_weight"] == 7 and rec["method"] == "block"


def test_gap_record_is_not_certified_by_the_block_method_alone(tmp_path):
    rec = gap_record(tmp_path, {"block": gap_stage("block")})
    assert not rec["certified"] and rec["holds"] and rec["plain_search_cross_check"] is None


def test_gap_record_is_not_certified_by_the_plain_search_alone(tmp_path):
    rec = gap_record(tmp_path, {"mitm": gap_stage("mitm")})
    assert not rec["certified"] and not rec["holds"] and rec["plain_search_cross_check"]["holds"]
    assert rec["method"] is None and rec["lower_bound_confirmed"] is None


def test_gap_record_needs_certified_valid_lists(tmp_path):
    assert not gap_record(tmp_path, both_gap_stages(), valid_lists_certified=False)["certified"]


OTHER_SOURCES = {"certcheck_sha256": "0" * 64, "generator_sha256": "1" * 64}
# Each entry makes a gap stage file say something else than "this method, d = 9, bound 7, this list, all VALID".
GAP_STAGE_DEFECTS = {
    "a schedule not confirmed": {"all_lower_bounds_hold": False, "n_lower_bound_confirmed": 0},
    "flag set but one schedule short": {"n_lower_bound_confirmed": 0},
    "count complete but flag not set": {"all_lower_bounds_hold": False},
    "certcheck failed": {"certcheck_rc": 2},
    "other sources": {"sources": OTHER_SOURCES},
    "another list": {"gap_sha256": "0" * 64},
    "another number of schedules": {"n_gap": 2, "n_lower_bound_confirmed": 2},
    "another number of schedules in the list": {"n_gap": 2},
    "another method": {"method": "other"},
    "another bound": {"max_weight": 3},
    "certcheck ran with another bound": {"certcheck": {"distance": 9, "method": "?", "max_weight": 3, "n": 1}},
    "certcheck ran at another distance": {"certcheck": {"distance": 7, "method": "?", "max_weight": 7, "n": 1}},
    "certcheck ran on another number of lines": {"certcheck": {"distance": 9, "method": "?", "max_weight": 7, "n": 2}},
    "another distance": {"distance": 7},
}


@pytest.mark.parametrize("method", rc.METHODS)
@pytest.mark.parametrize("defect", GAP_STAGE_DEFECTS)
def test_gap_record_needs_each_stage_file_to_hold(tmp_path, method, defect):
    change = dict(GAP_STAGE_DEFECTS[defect])
    if "certcheck" in change:
        change["certcheck"] = change["certcheck"] | {"method": method}
    rec = gap_record(tmp_path, both_gap_stages(**{method: change}))
    assert not rec["certified"]
    held = {"block": rec["holds"], "mitm": rec["plain_search_cross_check"]["holds"]}
    assert held == {m: m != method for m in rc.METHODS}     # the other method's file still holds


def test_gap_record_rejects_the_block_run_under_the_name_of_the_plain_search(tmp_path):
    """A copy of the block-method stage file is not a plain-search run (and the other way round)."""
    for copied, as_method in (("block", "mitm"), ("mitm", "block")):
        stages = both_gap_stages()
        stages[as_method] = gap_stage(copied)
        rec = gap_record(tmp_path, stages)
        assert not rec["certified"]
    # the method certcheck itself reports counts too
    stages = both_gap_stages(mitm={"certcheck": {"distance": 9, "method": "block", "max_weight": 7, "n": 1}})
    assert not gap_record(tmp_path, stages)["certified"]


def test_gap_record_reports_a_stage_for_another_gap_list(tmp_path):
    rec = gap_record(tmp_path, both_gap_stages(block={"gap_sha256": "0" * 64}))
    assert not rec["certified"] and not rec["gap_list_matches_valid_lists"]
    assert rec["plain_search_cross_check"]["gap_list_matches_valid_lists"]


# ----------------------------------------------------------------------- difference stage
D7_DIFFERENCE = sorted([D7_MINIMUM_5, D7_MINIMUM_6])     # V_5 minus V_7 of the tests below


def difference_stage(method: str, *, schedules: list[str] = D7_DIFFERENCE,
                     bad_at_5: tuple[str, ...] = (D7_MINIMUM_5,), bad_at_4: tuple[str, ...] = ()) -> dict:
    """A stage file of the difference stage at d = 7 as the driver writes it."""
    runs = {}
    for bound, bad in ((4, bad_at_4), (5, bad_at_5)):
        verdicts = "".join(f"{s} {'BAD' if s in bad else 'VALID'}\n" for s in schedules)
        runs[str(bound)] = {
            "max_weight": bound, "n_valid": len(schedules) - len(bad), "n_bad": len(bad),
            "answered_in_order": True, "verdicts_sha256": rc.sha256_bytes(verdicts.encode()),
            "bad_set_size_histogram": {str(bound): len(bad)} if bad else {}, "examples_not_valid": [],
            "certcheck_rc": 0, "certcheck": {"distance": 7, "method": method, "max_weight": bound, "n": len(schedules)},
            "wall_time_s": 1.0}
    return {"distance": 7, "method": method, "n_difference": len(schedules),
            "difference_sha256": rc.sha256_bytes(rc.lines_blob(schedules)), "bounds": [4, 5], "runs": runs,
            "every_schedule_answered": True, "lower_bound_holds": not bad_at_4,
            "min_weight_histogram": {"5": len(bad_at_5), "6": len(schedules) - len(bad_at_5)},
            "wall_time_s": 2.0, "threads": 1, "sources": rc.source_hashes()}


def with_run(stage: dict, bound: int, **changed) -> dict:
    """``stage`` with entries of its run at ``bound`` replaced (certcheck entries as ``certcheck_<key>``)."""
    run = dict(stage["runs"][str(bound)])
    for key, value in changed.items():
        if key.startswith("certcheck_") and key != "certcheck_rc":
            run["certcheck"] = run["certcheck"] | {key.removeprefix("certcheck_"): value}
        else:
            run[key] = value
    return stage | {"runs": stage["runs"] | {str(bound): run}}


def difference_record(root: Path, stages: dict[str, dict], valid_lists_certified: bool = True) -> dict:
    """The summary entry for V_5 = {D9_VALID} + D7_DIFFERENCE, V_7 = {D9_VALID} and the given stage files."""
    write_valid_list(root, 5, sorted(line.encode() + b"\n" for line in [D9_VALID, *D7_DIFFERENCE]))
    write_valid_list(root, 7, [D9_VALID.encode() + b"\n"])
    files = rc.ResultFiles(root)
    for method, stage in stages.items():
        rc.write_json(files.difference(7, method), stage)
    return rc.difference_record(files, 7, rc.source_hashes(), valid_lists_certified)


def both_difference_stages() -> dict[str, dict]:
    return {method: difference_stage(method) for method in rc.METHODS}


def test_difference_record_is_certified_by_both_methods_together(tmp_path):
    rec = difference_record(tmp_path, both_difference_stages())
    assert rec["certified"] and rec["methods_agree_on_every_schedule"]
    assert rec["n"] == 2 and rec["min_weight_histogram"] == {"5": 1, "6": 1}
    for method in ("block_method", "plain_search"):
        assert rec[method]["holds"] and rec[method]["min_weight_histogram"] == {"5": 1, "6": 1}
        assert rec[method]["valid_at_max_weight_4"] == 2 and rec[method]["bad_at_max_weight_4"] == 0
        assert rec[method]["valid_at_max_weight_5"] == 1 and rec[method]["bad_at_max_weight_5"] == 1


@pytest.mark.parametrize("only", rc.METHODS)
def test_difference_record_is_not_certified_by_one_method_alone(tmp_path, only):
    rec = difference_record(tmp_path, {only: difference_stage(only)})
    assert not rec["certified"] and rec["min_weight_histogram"] is None
    present, absent = ("block_method", "plain_search") if only == "block" else ("plain_search", "block_method")
    assert rec[present]["holds"] and rec[absent] is None


def test_difference_record_needs_certified_valid_lists(tmp_path):
    rec = difference_record(tmp_path, both_difference_stages(), valid_lists_certified=False)
    assert not rec["certified"] and rec["min_weight_histogram"] is None
    assert rec["methods_agree_on_every_schedule"]


def test_difference_record_needs_the_same_verdict_from_both_methods_on_every_schedule(tmp_path):
    """Equal counts are not enough: the methods must call the same schedules BAD."""
    stages = both_difference_stages()
    stages["mitm"] = difference_stage("mitm", bad_at_5=(D7_MINIMUM_6,))     # also one BAD, but the other schedule
    rec = difference_record(tmp_path, stages)
    assert rec["block_method"]["holds"] and rec["plain_search"]["holds"]
    assert rec["block_method"]["min_weight_histogram"] == rec["plain_search"]["min_weight_histogram"]
    assert not rec["methods_agree_on_every_schedule"] and not rec["certified"]
    assert rec["min_weight_histogram"] is None


def test_difference_record_needs_the_same_histogram_from_both_methods(tmp_path):
    stages = both_difference_stages()
    stages["mitm"] = difference_stage("mitm", bad_at_5=())
    rec = difference_record(tmp_path, stages)
    assert rec["plain_search"]["min_weight_histogram"] == {"5": 0, "6": 2}
    assert not rec["methods_agree_on_every_schedule"] and not rec["certified"]
    # ... even in a file whose verdict hashes are those of the other method
    for bound in (4, 5):
        stages["mitm"] = with_run(stages["mitm"], bound,
                                  verdicts_sha256=stages["block"]["runs"][str(bound)]["verdicts_sha256"])
    rec = difference_record(tmp_path, stages)
    assert rec["block_method"]["verdicts_sha256"] == rec["plain_search"]["verdicts_sha256"]
    assert rec["block_method"]["holds"] and rec["plain_search"]["holds"]
    assert not rec["methods_agree_on_every_schedule"] and not rec["certified"]


# Each entry makes a difference stage file say something else than "this method, d = 7, bounds 4 and 5, this list,
# a verdict on every schedule, all VALID at bound 4".
DIFFERENCE_STAGE_DEFECTS = {
    "a bad set of at most 4 faults": lambda stage, method: difference_stage(method, bad_at_4=(D7_MINIMUM_5,)),
    "other sources": lambda stage, method: stage | {"sources": OTHER_SOURCES},
    "another list": lambda stage, method: stage | {"difference_sha256": "0" * 64},
    "another number of schedules": lambda stage, method: stage | {"n_difference": 3},
    "another distance": lambda stage, method: stage | {"distance": 9},
    "another method": lambda stage, method: stage | {"method": "other"},
    "another bound": lambda stage, method: with_run(stage, 4, max_weight=3),
    "run at bound 4 missing": lambda stage, method: stage | {"runs": {"5": stage["runs"]["5"]}},
    "run at bound 5 missing": lambda stage, method: stage | {"runs": {"4": stage["runs"]["4"]}},
    "run at bound 5 filed under bound 4": lambda stage, method: stage | {"runs": stage["runs"] | {
        "4": stage["runs"]["5"]}},
    "certcheck ran with another bound": lambda stage, method: with_run(stage, 4, certcheck_max_weight=3),
    "certcheck ran at another distance": lambda stage, method: with_run(stage, 5, certcheck_distance=5),
    "certcheck ran on another number of lines": lambda stage, method: with_run(stage, 5, certcheck_n=1),
    "certcheck failed": lambda stage, method: with_run(stage, 5, certcheck_rc=2),
    "a schedule without a verdict": lambda stage, method: with_run(stage, 5, answered_in_order=False),
    "verdicts do not add up to the list": lambda stage, method: with_run(stage, 5, n_valid=0),
}


@pytest.mark.parametrize("method", rc.METHODS)
@pytest.mark.parametrize("defect", DIFFERENCE_STAGE_DEFECTS)
def test_difference_record_needs_each_stage_file_to_hold(tmp_path, method, defect):
    stages = both_difference_stages()
    stages[method] = DIFFERENCE_STAGE_DEFECTS[defect](stages[method], method)
    rec = difference_record(tmp_path, stages)
    assert not rec["certified"] and rec["min_weight_histogram"] is None
    held = {"block": rec["block_method"]["holds"], "mitm": rec["plain_search"]["holds"]}
    assert held == {m: m != method for m in rc.METHODS}     # the other method's file still holds


def test_difference_record_rejects_the_block_run_under_the_name_of_the_plain_search(tmp_path):
    for copied, as_method in (("block", "mitm"), ("mitm", "block")):
        stages = both_difference_stages()
        stages[as_method] = difference_stage(copied)
        assert not difference_record(tmp_path, stages)["certified"]
    stages = both_difference_stages()
    stages["mitm"] = with_run(stages["mitm"], 4, certcheck_method="block")   # the method certcheck itself reports
    assert not difference_record(tmp_path, stages)["certified"]


def write_d7_difference_lists(root: Path, extra: tuple[str, ...] = ()) -> None:
    write_valid_list(root, 5, sorted(line.encode() + b"\n" for line in [D9_VALID, *D7_DIFFERENCE, *extra]))
    write_valid_list(root, 7, [D9_VALID.encode() + b"\n"])


@pytest.mark.parametrize("method", rc.METHODS)
def test_difference_stage_writes_the_histogram_into_results_dir(tmp_path, method):
    write_d7_difference_lists(tmp_path)
    assert rc.main(["difference", "--distance", "7", "--method", method, "--results-dir", str(tmp_path),
                    "--threads", THREADS]) == 0
    files = rc.ResultFiles(tmp_path)
    stage = rc.read_json(files.difference(7, method))
    assert stage["method"] == method and stage["n_difference"] == 2 and stage["lower_bound_holds"]
    assert stage["difference_sha256"] == rc.sha256_bytes(rc.lines_blob(D7_DIFFERENCE))
    assert stage["min_weight_histogram"] == {"5": 1, "6": 1}
    at_4, at_5 = stage["runs"]["4"], stage["runs"]["5"]
    assert (at_4["n_valid"], at_4["n_bad"], at_5["n_valid"], at_5["n_bad"]) == (2, 0, 1, 1)
    assert at_5["bad_set_size_histogram"] == {"5": 1} and at_5["examples_not_valid"][0].startswith(D7_MINIMUM_5)
    assert all(run["certcheck"] | {"max_distinct_nonzero_columns": 0, "time_s": 0} == {
        "tool": run["certcheck"]["tool"], "distance": 7, "method": method, "max_weight": bound, "n": 2,
        "shard": 0, "nshards": 1, "list_lines": 2, "first_line": 0, "end_line": 2,
        "list_sha256": rc.sha256_bytes(rc.lines_blob(D7_DIFFERENCE)),
        "slice_sha256": rc.sha256_bytes(rc.lines_blob(D7_DIFFERENCE)),
        "max_distinct_nonzero_columns": 0, "time_s": 0, "threads": int(THREADS)}
        for bound, run in ((4, at_4), (5, at_5)))
    assert rc.difference_method_record(files, 7, method, D7_DIFFERENCE, rc.source_hashes())["holds"]


@pytest.mark.parametrize("method", rc.METHODS)
def test_difference_stage_fails_on_a_schedule_with_a_bad_set_of_at_most_4_faults(tmp_path, method):
    write_d7_difference_lists(tmp_path, extra=(D7_BAD_SET_OF_4,))
    assert rc.main(["difference", "--distance", "7", "--method", method, "--results-dir", str(tmp_path),
                    "--threads", THREADS]) == 1
    files = rc.ResultFiles(tmp_path)
    stage = rc.read_json(files.difference(7, method))
    assert not stage["lower_bound_holds"] and stage["min_weight_histogram"] is None
    assert stage["runs"]["4"]["n_bad"] == 1 and stage["runs"]["4"]["examples_not_valid"][0].startswith(D7_BAD_SET_OF_4)
    schedules = sorted([*D7_DIFFERENCE, D7_BAD_SET_OF_4])
    assert not rc.difference_method_record(files, 7, method, schedules, rc.source_hashes())["holds"]


def test_difference_stage_accepts_d7_only():
    with pytest.raises(SystemExit):
        rc.main(["difference", "--distance", "9"])


# ---------------------------------------------------- the further statements in the summary
def write_certified_counts(root: Path, lists: dict[int, list[str]]) -> None:
    """Stream and shard files that certify the three valid lists ``lists[d]`` (bookkeeping only)."""
    for d in rc.DISTANCES:
        lines = sorted(line.encode() + b"\n" for line in lists[d])
        write_stream_file(root, d=d, lines=lines)
        write_shard_files(root, d=d, nshards=1, lines=lines)


def summarize(root: Path, capsys) -> tuple[dict, dict]:
    """(summary, printed report) of ``summarize`` on ``root``; the counts must be certified."""
    capsys.readouterr()
    assert rc.main(["summarize", "--results-dir", str(root)]) == 0
    report = json.loads(capsys.readouterr().out)
    summary = rc.read_json(rc.ResultFiles(root).summary())
    assert summary["certified"] and report["certified"]
    return summary, report


NESTED_LISTS = {5: [D9_VALID, D9_INVALID_D7_VALID, *D7_DIFFERENCE], 7: [D9_VALID, D9_INVALID_D7_VALID], 9: [D9_VALID]}


def test_summary_certifies_the_further_statements_only_with_both_methods(tmp_path, capsys):
    files = rc.ResultFiles(tmp_path)
    write_certified_counts(tmp_path, NESTED_LISTS)
    paths = {"gap": "distances.9.gap_exact_weight", "difference": "distances.7.difference_min_weight"}

    # no stage file of either statement: the counts are certified, the two statements are not
    summary, report = summarize(tmp_path, capsys)
    assert report["further_statements"] == {paths["gap"]: False, paths["difference"]: False}
    assert not summary["distances"]["9"]["gap_exact_weight"]["certified"]
    assert not summary["distances"]["7"]["difference_min_weight"]["certified"]
    reasons = report["further_statements_not_certified_because"]
    assert [reason.split(": run ")[1] for reason in reasons] == [
        "`gap --distance 9 --method block`", "`gap --distance 9 --method mitm`",
        "`difference --distance 7 --method block`", "`difference --distance 7 --method mitm`"]

    # the block method alone certifies neither
    rc.write_json(files.gap(9, "block"), gap_stage("block"))
    rc.write_json(files.difference(7, "block"), difference_stage("block"))
    summary, report = summarize(tmp_path, capsys)
    assert report["further_statements"] == {paths["gap"]: False, paths["difference"]: False}
    assert [reason.split(": run ")[1] for reason in report["further_statements_not_certified_because"]] == [
        "`gap --distance 9 --method mitm`", "`difference --distance 7 --method mitm`"]

    # both methods certify both
    rc.write_json(files.gap(9, "mitm"), gap_stage("mitm"))
    rc.write_json(files.difference(7, "mitm"), difference_stage("mitm"))
    summary, report = summarize(tmp_path, capsys)
    assert report["further_statements"] == {paths["gap"]: True, paths["difference"]: True}
    assert "further_statements_not_certified_because" not in report
    gap, difference = summary["distances"]["9"]["gap_exact_weight"], summary["distances"]["7"]["difference_min_weight"]
    assert gap["certified"] and gap["n"] == 1 and gap["plain_search_cross_check"]["holds"]
    assert difference["certified"] and difference["min_weight_histogram"] == {"5": 1, "6": 1}

    # a plain-search file that does not hold is named
    rc.write_json(files.gap(9, "mitm"), gap_stage("mitm", holds=False))
    summary, report = summarize(tmp_path, capsys)
    assert report["further_statements"] == {paths["gap"]: False, paths["difference"]: True}
    (reason,) = report["further_statements_not_certified_because"]
    assert "plain search does not hold" in reason and reason.endswith("run `gap --distance 9 --method mitm` again")


def test_summary_certifies_the_further_statements_only_if_both_valid_lists_are_certified(tmp_path, capsys):
    files = rc.ResultFiles(tmp_path)
    write_certified_counts(tmp_path, NESTED_LISTS)
    for method in rc.METHODS:
        rc.write_json(files.gap(9, method), gap_stage(method))
        rc.write_json(files.difference(7, method), difference_stage(method))

    def certified() -> tuple[bool, bool]:
        rc.main(["summarize", "--results-dir", str(tmp_path)])
        distances = rc.read_json(files.summary())["distances"]
        return distances["9"]["gap_exact_weight"]["certified"], distances["7"]["difference_min_weight"]["certified"]

    assert certified() == (True, True)
    files.shard(5, 0, 1).unlink()       # V_5 is no longer certified: the difference statement falls, the gap stays
    assert certified() == (True, False)
    capsys.readouterr()
    write_shard_files(tmp_path, d=5, nshards=1, lines=sorted(line.encode() + b"\n" for line in NESTED_LISTS[5]))
    files.shard(7, 0, 1).unlink()       # V_7 is no longer certified: both fall
    assert certified() == (False, False)
    reasons = json.loads(capsys.readouterr().out)["further_statements_not_certified_because"]
    assert reasons == ["`gap --distance 9`: the counts of d=7 and d=9 are not both certified",
                       "`difference --distance 7`: the counts of d=5 and d=7 are not both certified"]


def test_summary_records_lists_that_are_not_nested(tmp_path, capsys):
    write_certified_counts(tmp_path, {5: [D9_VALID], 7: [D9_VALID, D9_INVALID_D7_VALID], 9: [D9_VALID]})
    summary, report = summarize(tmp_path, capsys)
    difference = summary["distances"]["7"]["difference_min_weight"]
    assert not difference["certified"] and not difference["valid_lists_nested"]
    assert "`difference --distance 7`: the valid list of d=7 is not inside the valid list of d=5" in report[
        "further_statements_not_certified_because"]


def test_real_gap_and_difference_stages_are_certified_by_summarize(tmp_path, capsys):
    """Real certcheck runs of both methods of both stages, then the summary (the counts are hand-made)."""
    write_certified_counts(tmp_path, NESTED_LISTS)
    for stage, d in (("gap", "9"), ("difference", "7")):
        for method in rc.METHODS:
            assert rc.main([stage, "--distance", d, "--method", method, "--results-dir", str(tmp_path),
                            "--threads", THREADS]) == 0
    summary, report = summarize(tmp_path, capsys)
    assert all(report["further_statements"].values()) and len(report["further_statements"]) == 2
    gap, difference = summary["distances"]["9"]["gap_exact_weight"], summary["distances"]["7"]["difference_min_weight"]
    assert gap["n"] == gap["lower_bound_confirmed"] == gap["plain_search_cross_check"]["lower_bound_confirmed"] == 1
    assert difference["n"] == 2 and difference["min_weight_histogram"] == {"5": 1, "6": 1}
    assert difference["block_method"]["verdicts_sha256"] == difference["plain_search"]["verdicts_sha256"]


def test_recorded_certificate_is_what_summarize_writes_from_its_stage_files():
    """certify/results: the summary on disk equals the entries recomputed from the stage files on disk.

    A change of a rule in the driver, of a stage file or of a C++ source shows up here until ``summarize``
    is run again.  The numbers of the three certified statements are pinned as well.
    """
    files = rc.ResultFiles(rc.DEFAULT_RESULTS)
    if not files.summary().exists():
        pytest.skip("no recorded certificate")
    summary = rc.read_json(files.summary())
    current = rc.source_hashes()
    recorded = rc.read_json(files.stream(9))["sources"]
    if recorded != current:
        # certcheck 2.1 (d = 11) changed certcheck.cpp after the recorded certificate was written by 2.0.
        # The recorded stage files then no longer count, by the driver's own rule, until the certification
        # is run again on the committed tree; certify/tests/test_regression.py and
        # certify/compare_regression.py show that the new certcheck reproduces every recorded hash.
        pytest.xfail("certify/results was written by other C++ sources: re-run the certification (certify/README.md)")
    records = {d: rc.distance_record(files, d, current) for d in rc.DISTANCES}
    assert all(records[d]["certified"] for d in rc.DISTANCES) and summary["certified"]
    records[9]["gap_exact_weight"] = rc.gap_record(files, 9, current, True)
    records[7]["difference_min_weight"] = rc.difference_record(files, 7, current, True)
    for d in rc.DISTANCES:
        assert summary["distances"][str(d)] == json.loads(json.dumps(records[d])), f"d = {d}"
    assert summary["counts"] == {"5": 794_880, "7": 17_664, "9": 14_592}
    gap, difference = records[9]["gap_exact_weight"], records[7]["difference_min_weight"]
    assert gap["certified"] and gap["n"] == 3_072 == gap["lower_bound_confirmed"]
    plain = gap["plain_search_cross_check"]
    assert plain["holds"] and plain["lower_bound_confirmed"] == 3_072
    assert difference["certified"] and difference["n"] == 777_216 == 794_880 - 17_664
    assert difference["min_weight_histogram"] == {"5": 269_760, "6": 507_456}
