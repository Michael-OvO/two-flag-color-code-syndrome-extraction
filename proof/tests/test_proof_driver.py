"""proof/run_all.py and proof/make_certvalues.py."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

import make_certvalues
import run_all

PROOF = Path(__file__).resolve().parents[1]
CERTVALUES_TEX = PROOF.parent / "report" / "proof" / "certvalues.tex"
FAST_CHECKS = ("d3_base", "logical_parity")


def run_driver(*args) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(PROOF / "run_all.py"), *args], capture_output=True, text=True)


def test_every_check_script_is_found():
    names = run_all.check_names()
    assert len(names) == 36
    assert "common" not in names and "stimlib" not in names
    assert all((PROOF / "checks" / f"{name}.py").exists() for name in names)


def test_out_option_and_summary_layout(tmp_path):
    out = tmp_path / "nested" / "summary.json"
    result = run_driver("--out", str(out), "--threads", "2", *FAST_CHECKS)
    assert result.returncode == 0, result.stdout + result.stderr
    summary = json.loads(out.read_text())
    assert set(summary) == {"generated_utc", "python", "platform", "n_scripts", "n_pass", "n_subchecks", "all_pass",
                            "wall_s", "checks"}
    assert set(summary["checks"]) == set(FAST_CHECKS)
    assert summary["n_scripts"] == summary["n_pass"] == 2 and summary["all_pass"]
    assert summary["n_subchecks"] == sum(record["n_checks"] for record in summary["checks"].values())
    for name, record in summary["checks"].items():
        assert record["name"] == name and record["pass"] and record["returncode"] == 0
        assert all(set(item) == {"label", "pass", "detail"} for item in record["checks"])


def test_partial_run_keeps_the_other_records(tmp_path):
    out = tmp_path / "summary.json"
    assert run_driver("--out", str(out), FAST_CHECKS[0]).returncode == 0
    first = json.loads(out.read_text())["checks"][FAST_CHECKS[0]]
    assert run_driver("--out", str(out), "--jobs", "1", FAST_CHECKS[1]).returncode == 0      # --jobs: the old name
    summary = json.loads(out.read_text())
    assert set(summary["checks"]) == set(FAST_CHECKS) and summary["n_scripts"] == 2
    assert summary["checks"][FAST_CHECKS[0]] == first


def test_unknown_check_is_an_error(tmp_path):
    out = tmp_path / "summary.json"
    result = run_driver("--out", str(out), "no_such_check")
    assert result.returncode != 0 and "no_such_check" in result.stderr
    assert not out.exists()


def test_certvalues_tex_is_what_the_generator_writes():
    if not (make_certvalues.SUMMARY.exists() and CERTVALUES_TEX.exists()):
        pytest.skip("certificate summary or certvalues.tex absent")
    assert make_certvalues.render() == CERTVALUES_TEX.read_text()


@pytest.mark.parametrize("value, expected", [
    (True, r"\texttt{true}"), (None, r"\texttt{null}"), (1234567, "1,234,567"), (0.25, "0.25"),
    ("a_b & 50%", r"a\_b \& 50\%"), ("ab" * 16, r"\texttt{\seqsplit{" + "ab" * 16 + "}}"),
    ([1, 2000], "1, 2,000"), ({"7": 3, "8": 4000}, "7: 3; 8: 4,000"),
])
def test_typeset(value, expected):
    assert make_certvalues.typeset("key", value) == expected


def test_typewriter_keys_and_histograms(tmp_path):
    summary = tmp_path / "summary.json"
    summary.write_text(json.dumps({"tool": {"source": "certify/certcheck.cpp", "threads": 4},
                                   "nested": {"histogram": {"7": 1, "8": 2}, "stage": {"ok": True}}}))
    lines = make_certvalues.render(summary).splitlines()
    assert r"\certdef{tool.source}{\texttt{certify/certcheck.cpp}}" in lines
    assert r"\certdef{tool}{source: \texttt{certify/certcheck.cpp}; threads: 4}" in lines      # a flat object
    assert r"\certdef{nested.histogram}{7: 1; 8: 2}" in lines and r"\certdef{nested.histogram.8}{2}" in lines
    assert not any(line.startswith(r"\certdef{nested}{") for line in lines)                      # not flat
