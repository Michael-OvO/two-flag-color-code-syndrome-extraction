"""Tests of the bookkeeping in certify/run_certification.py.

The driver decides whether the stage files add up to a certificate.  These
tests build stage files by hand in a temporary results directory and check that
``certified`` needs every part: the block-method proofs of the stream stage,
plain-search shards that are exactly the slices of the valid list, stages run
on the current sources, and for the gap stage nested valid lists that are both
certified.  The last tests run real stages into a temporary ``--results-dir``.
"""
from __future__ import annotations

import gzip
import json
import os
from pathlib import Path

import pytest

from certify import run_certification as rc

D = 9
THREADS = os.environ.get("TWOFLAG_THREADS", "4")
# Seven lines in the format of a valid list.  Only the bookkeeping is tested, so they need not be valid schedules.
VALID_LINES = [f"1DDDD2DD1DD2 5143672{i}\n".encode() for i in range(7)]
# Real schedules for the tests that run certcheck.
D9_VALID = "1DDDD2DD1DD2 51436720"
D9_INVALID_D7_VALID = "1DDD2DD1DD2D 31254067"


def write_valid_list(root: Path, d: int, lines: list[bytes]) -> None:
    root.mkdir(parents=True, exist_ok=True)
    with gzip.GzipFile(root / f"d{d}_valid.txt.gz", "wb", mtime=0) as f:
        f.write(b"".join(lines))


def write_stream_file(root: Path, *, d: int = D, method: str = "block", deferred: bool = False,
                      proved: int | None = None, sources: dict | None = None,
                      lines: list[bytes] = VALID_LINES) -> None:
    write_valid_list(root, d, lines)
    n_invalid = rc.SPACE - len(lines)
    proved = len(lines) if proved is None else proved
    certcheck = {"ok": True, "method": method, "space": rc.SPACE, "lines": rc.SPACE,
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
                      sources: dict | None = None, lines: list[bytes] = VALID_LINES) -> None:
    (root / "shards").mkdir(parents=True, exist_ok=True)
    for i in range(nshards):
        if i == drop_shard:
            continue
        part = rc.shard_slice(lines, i, nshards)
        rec = {"distance": d, "shard": i, "nshards": nshards, "n_lines": len(part),
               "slice_sha256": "0" * 64 if i == corrupt_hash_of else rc.sha256_bytes(b"".join(part)),
               "n_valid_confirmed": len(part), "all_valid": i != failing_shard, "not_confirmed": [],
               "certcheck_rc": 0, "certcheck": {"method": method, "max_distinct_nonzero_columns": 180 + i},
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


@pytest.mark.parametrize("stream", [{"method": "mitm"}, {"deferred": True, "proved": 0}, {"proved": 6}])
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


def test_summarize_certifies_the_gap_only_if_both_valid_lists_are_certified(tmp_path):
    files = rc.ResultFiles(tmp_path)
    for d in rc.DISTANCES:
        lines = VALID_LINES[:5] if d == 9 else VALID_LINES
        write_stream_file(tmp_path, d=d, lines=lines)
        write_shard_files(tmp_path, d=d, nshards=1, lines=lines)
    gap = [line.decode().rstrip("\n") for line in VALID_LINES[5:]]   # V_7 minus V_9
    rc.write_json(files.gap(9, "block"), gap_stage("block", gap=gap))

    def gap_certified() -> bool:
        rc.main(["summarize", "--results-dir", str(tmp_path)])
        summary = rc.read_json(files.summary())
        assert summary["distances"]["9"]["certified"]
        return summary["distances"]["9"]["gap_exact_weight"]["certified"]

    assert gap_certified()
    files.shard(7, 0, 1).unlink()   # V_7 is no longer certified, V_9 still is
    assert not gap_certified()


def test_gap_fails_when_valid_lists_are_not_nested(tmp_path):
    write_valid_list(tmp_path, 7, VALID_LINES[:3])
    write_valid_list(tmp_path, 9, VALID_LINES[2:5])   # V_9 is not inside V_7
    with pytest.raises(RuntimeError, match="not a subset"):
        rc.main(["gap", "--distance", "9", "--results-dir", str(tmp_path), "--threads", THREADS])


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


@pytest.mark.parametrize("method", ["block", "mitm"])
def test_gap_stage_confirms_the_lower_bound_into_results_dir(tmp_path, method):
    write_valid_list(tmp_path, 7, sorted([D9_VALID.encode() + b"\n", D9_INVALID_D7_VALID.encode() + b"\n"]))
    write_valid_list(tmp_path, 9, [D9_VALID.encode() + b"\n"])
    assert rc.main(["gap", "--distance", "9", "--method", method, "--results-dir", str(tmp_path),
                    "--threads", THREADS]) == 0
    stage = rc.read_json(rc.ResultFiles(tmp_path).gap(9, method))
    assert stage["n_gap"] == stage["n_lower_bound_confirmed"] == 1 and stage["all_lower_bounds_hold"]
    assert stage["max_weight"] == 7 and stage["method"] == stage["certcheck"]["method"] == method
    assert stage["gap_sha256"] == rc.sha256_bytes(D9_INVALID_D7_VALID.encode() + b"\n")


def gap_stage(method: str, *, holds: bool = True, gap: tuple[str, ...] | list[str] = (D9_INVALID_D7_VALID,)) -> dict:
    return {"distance": 9, "max_weight": 7, "method": method, "n_gap": len(gap),
            "gap_sha256": rc.sha256_bytes(rc.lines_blob(list(gap))),
            "n_lower_bound_confirmed": len(gap) if holds else 0, "all_lower_bounds_hold": holds, "not_confirmed": [],
            "certcheck_rc": 0, "certcheck": {"method": method}, "wall_time_s": 1.0, "threads": 1,
            "sources": rc.source_hashes()}


def gap_record(root: Path, stages: dict[str, dict], valid_lists_certified: bool = True) -> dict:
    write_valid_list(root, 7, sorted([D9_VALID.encode() + b"\n", D9_INVALID_D7_VALID.encode() + b"\n"]))
    write_valid_list(root, 9, [D9_VALID.encode() + b"\n"])
    files = rc.ResultFiles(root)
    for method, stage in stages.items():
        rc.write_json(files.gap(9, method), stage)
    return rc.gap_record(files, 9, rc.source_hashes(), valid_lists_certified)


def test_gap_record_is_certified_by_the_block_run(tmp_path):
    rec = gap_record(tmp_path, {"block": gap_stage("block")})
    assert rec["certified"] and rec["n"] == rec["lower_bound_confirmed"] == 1
    assert rec["plain_search_cross_check"] is None


def test_gap_record_needs_certified_valid_lists(tmp_path):
    assert not gap_record(tmp_path, {"block": gap_stage("block")}, valid_lists_certified=False)["certified"]


def test_gap_record_needs_the_plain_cross_check_to_hold_if_it_was_run(tmp_path):
    rec = gap_record(tmp_path, {"block": gap_stage("block"), "mitm": gap_stage("mitm")})
    assert rec["certified"] and rec["plain_search_cross_check"]["holds"]
    rec = gap_record(tmp_path, {"block": gap_stage("block"), "mitm": gap_stage("mitm", holds=False)})
    assert not rec["certified"] and not rec["plain_search_cross_check"]["holds"]


def test_gap_record_rejects_a_stage_for_another_gap_list(tmp_path):
    stage = gap_stage("block") | {"gap_sha256": "0" * 64}
    rec = gap_record(tmp_path, {"block": stage})
    assert not rec["certified"] and not rec["gap_list_matches_valid_lists"]
