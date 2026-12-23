"""certify/d11_shards.py: prepare / run / merge, and the merge's refusals.

Run at d = 7 on a short list (the plain search at d = 11 takes minutes per valid schedule);
the bookkeeping does not depend on d.  One block-method run at d = 11 checks the real setting.
"""
from __future__ import annotations

import json
import shutil

import pytest

from certify import d11_shards as ds
from certify import run_certification as rc
from test_certcheck import D9_VALID, random_schedules
from test_certcheck_d11 import D11_BAD_AT_10

THREADS = 2


def make_list(tmp_path, rows):
    path = tmp_path / "list.txt"
    path.write_text("".join(f"{p} {pi}\n" for p, pi in rows))
    return path


@pytest.fixture()
def d7_run(tmp_path):
    rows = random_schedules(8, seed=3) + [D9_VALID, D11_BAD_AT_10]
    work = tmp_path / "work"
    ds.prepare(work, make_list(tmp_path, rows), distance=7)
    for method in ds.METHODS:
        for shard in range(3):
            assert ds.run_shard(work, method, shard, 3, THREADS) == 0
    return work, [f"{p} {pi}" for p, pi in rows]


def test_merge_of_complete_runs(d7_run):
    work, rows = d7_run
    result = ds.merge(work)
    block, mitm = result["methods"]["block"], result["methods"]["mitm"]
    assert block["complete"] and mitm["complete"] and result["methods_agree_on_every_schedule"]
    assert block["n_valid"] + block["n_bad"] == len(rows) and block["n_valid"] >= 1  # D9_VALID is valid at d = 7
    assert not result["all_valid"] and not result["certified"]  # random schedules are bad
    # The verdict hash follows the convention of run_certification.check_list.
    whole = rc.check_list(7, rows, "block", THREADS)
    assert block["verdicts_sha256"] == whole["verdicts_sha256"] == mitm["verdicts_sha256"]
    merged_lines = (work / "d11" / "mitm_verdicts.txt").read_text().splitlines()
    assert merged_lines == [f"{r} {'VALID' if v.endswith('VALID') else 'BAD'}" for r, v in zip(rows, merged_lines)]


def test_finished_shard_is_skipped(d7_run, capsys):
    work, _ = d7_run
    before = (work / "d11" / "mitm" / "shard1of3.json").read_text()
    assert ds.run_shard(work, "mitm", 1, 3, THREADS) == 0
    assert "already finished" in capsys.readouterr().out
    assert (work / "d11" / "mitm" / "shard1of3.json").read_text() == before


def test_unfinished_shard_is_redone(d7_run):
    """A shard whose .json was never written (killed or preempted) runs again, with the same lines."""
    work, _ = d7_run
    base = work / "d11" / "block" / "shard2of3"
    lines = base.with_suffix(".txt").read_text()
    base.with_suffix(".json").unlink()
    (base.parent / "shard2of3.txt.tmp123").write_text("partial")  # leftover of a killed task: ignored
    assert ds.run_shard(work, "block", 2, 3, THREADS) == 0
    assert base.with_suffix(".txt").read_text() == lines
    assert ds.merge(work)["methods"]["block"]["complete"]


@pytest.mark.parametrize("damage", ("missing", "verdict", "order", "other_n", "rc", "source", "slice"))
def test_damaged_runs_are_refused(d7_run, damage):
    work, _ = d7_run
    base = work / "d11" / "mitm" / "shard1of3"
    record = json.loads(base.with_suffix(".json").read_text())
    if damage == "missing":
        base.with_suffix(".json").unlink()
    elif damage == "verdict":
        text = base.with_suffix(".txt").read_text().splitlines()
        text[0] = text[0].split(" BAD ")[0] + " VALID" if " BAD " in text[0] else text[0][:-5] + "BAD q0"
        base.with_suffix(".txt").write_text("\n".join(text) + "\n")
    elif damage == "order":
        text = base.with_suffix(".txt").read_text().splitlines()
        base.with_suffix(".txt").write_text("\n".join(text[::-1]) + "\n")
    elif damage == "other_n":
        shutil.copy(base.with_suffix(".json"), base.parent / "shard0of2.json")
    elif damage == "rc":
        record["certcheck_rc"] = 1
    elif damage == "source":
        record["certcheck_source_sha256"] = "0" * 64
    elif damage == "slice":
        record["certcheck"]["first_line"] += 1
    if damage in ("rc", "source", "slice"):
        base.with_suffix(".json").write_text(json.dumps(record))
    result = ds.merge(work)
    assert result["methods"]["block"]["complete"] and not result["methods_agree_on_every_schedule"]
    if damage == "verdict":
        # A flipped verdict is a well-formed line: the shard is complete, and the
        # disagreement with the other method is what refuses it.
        assert result["methods"]["mitm"]["complete"]
    else:
        assert not result["methods"]["mitm"]["complete"] and result["methods"]["mitm"]["problems"]


def test_changed_list_is_refused(d7_run):
    work, _ = d7_run
    path = work / "d11" / "list.txt"
    path.write_text(path.read_text().replace("\n", "\n", 1)[:-1] + "x\n")
    with pytest.raises(SystemExit):
        ds.merge(work)


def test_prepare_refuses_another_list(d7_run, tmp_path):
    work, _ = d7_run
    with pytest.raises(SystemExit):
        ds.prepare(work, make_list(tmp_path, [D9_VALID]), distance=7)


def test_d11_block_shards_certify_a_valid_list(tmp_path):
    """At d = 11, block method only: two D9-valid schedules in two shards are VALID."""
    rows = [D9_VALID, ("1DD2DDD2DDD1", "43076251")]
    work = tmp_path / "work"
    info = ds.prepare(work, make_list(tmp_path, rows))
    assert info["distance"] == 11 and info["max_weight"] == 10 and info["list_lines"] == 2
    for shard in range(2):
        assert ds.run_shard(work, "block", shard, 2, THREADS) == 0
    result = ds.merge(work, ("block",))
    assert result["all_valid"] and not result["certified"]  # one method alone is not certified


# ------------------------------------------------------------------ stream (the other inclusion)

def fake_stream(work, **override):
    info = json.loads((work / "d11" / "run_info.json").read_text())
    rec = {"accepted": True, "distance": info["distance"], "wall_time_s": 1.0,
           "valid_list_sha256_hashlib": info["list_sha256"],
           "certcheck_source_sha256": info["certcheck_source_sha256"],
           "generator": {"source_sha256": "x"}, "certcheck": {"witnesses_verified": 1},
           "reference": {"sha256": info["list_sha256"]}} | override
    (work / "d11" / "stream.json").write_text(json.dumps(rec))


def test_merge_without_stream_says_nothing_about_equality(d7_run):
    work, _ = d7_run
    assert "v11_equals_v9_certified" not in ds.merge(work)


@pytest.mark.parametrize("override", ({}, {"accepted": False}, {"reference": {"sha256": "0" * 64}},
                                      {"certcheck_source_sha256": "0" * 64}))
def test_equality_needs_an_accepted_consistent_stream_and_a_certified_valid_side(d7_run, override):
    work, _ = d7_run
    fake_stream(work, **override)
    result = ds.merge(work)
    # the d7_run list contains random (bad) schedules, so the valid side is not certified
    assert result["v11_equals_v9_certified"] is False
    assert result["stream"]["consistent_with_run_info"] is (override == {})


@pytest.mark.skipif(not shutil.os.environ.get("CERTIFY_HEAVY"), reason="seconds of multithreaded work; set CERTIFY_HEAVY=1 (run on DCC)")
@pytest.mark.parametrize("d", (5, 7))
def test_generator_stream_reproduces_the_certified_list(tmp_path, d):
    rec = ds.stream(tmp_path, threads=8, distance=d)
    assert rec["accepted"], rec
    assert rec["certcheck"]["witnesses_verified"] + rec["certcheck"]["valid_claims"] == rc.SPACE


def test_equality_preconditions_follow_the_run_info():
    good = {"distance": 11, "max_weight": 10,
            "list_sha256": "d9a6ef0a3221dd72217eb639e76be7b3dc563ba9f2e4d62df92c5c9955323aef"}
    assert all(ds.equality_preconditions(good).values())
    for bad in ({"distance": 9}, {"max_weight": 9}, {"list_sha256": "0" * 64}):
        assert not all(ds.equality_preconditions(good | bad).values())


def test_d7_run_never_certifies_equality(d7_run):
    work, _ = d7_run
    fake_stream(work)
    result = ds.merge(work)
    assert result["equality_preconditions"]["distance_is_11"] is False
    assert result["v11_equals_v9_certified"] is False
