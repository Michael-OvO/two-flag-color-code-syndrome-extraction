"""certify/compare_regression.py: the comparison itself, and the re-run if one is present.

The re-run (every d = 5, 7, 9 stage into certify/results_regression, about 20 minutes on 10
threads) is not part of the test suite; when its summary exists, the last test requires every
compared field to equal the committed certificate.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from certify import compare_regression as cr

REGRESSION = Path(__file__).resolve().parents[1] / "results_regression"


def copy_of_committed(tmp_path: Path) -> Path:
    out = tmp_path / "rerun"
    (out / "shards").mkdir(parents=True)
    shutil.copy(cr.COMMITTED / "certificate_summary.json", out)
    for p in (cr.COMMITTED / "shards").glob("*.json"):
        shutil.copy(p, out / "shards")
    return out


def test_identical_directories_compare_equal(tmp_path):
    ok, lines = cr.compare(cr.COMMITTED, copy_of_committed(tmp_path))
    assert ok and lines[-1].endswith("all identical")
    names = {line.split()[1].rstrip(":") for line in lines[:-1]}
    for must in ("distances.9.stream_sha256", "distances.9.valid_list_sha256",
                 "distances.7.difference_min_weight.block_method.verdicts_sha256",
                 "distances.7.difference_min_weight.plain_search.verdicts_sha256",
                 "distances.9.gap_exact_weight.gap_sha256", "shards/d9_shard2of3.json:slice_sha256"):
        assert must in names


@pytest.mark.parametrize("edit", ("stream", "verdicts", "shard", "missing", "timing"))
def test_a_changed_result_is_reported(tmp_path, edit):
    out = copy_of_committed(tmp_path)
    summary = json.loads((out / "certificate_summary.json").read_text())
    if edit == "stream":
        summary["distances"]["5"]["stream_sha256"] = "0" * 64
    elif edit == "verdicts":
        summary["distances"]["7"]["difference_min_weight"]["plain_search"]["verdicts_sha256"]["max_weight_5"] = "x"
    elif edit == "missing":
        del summary["distances"]["9"]["gap_exact_weight"]["plain_search_cross_check"]
    elif edit == "timing":  # not a result: must not count
        summary["distances"]["9"]["timings_s"]["pipeline_wall"] = 1e9
        summary["tools"]["certcheck"]["version"] = "certcheck 99"
    (out / "certificate_summary.json").write_text(json.dumps(summary))
    if edit == "shard":
        (out / "shards" / "d9_shard0of3.json").unlink()
    ok, lines = cr.compare(cr.COMMITTED, out)
    assert ok == (edit == "timing")


@pytest.mark.skipif(not (REGRESSION / "certificate_summary.json").exists(), reason="no regression re-run present")
def test_regression_rerun_matches_the_committed_certificate():
    ok, lines = cr.compare(cr.COMMITTED, REGRESSION)
    assert ok, "\n".join(line for line in lines if not line.startswith("same"))
