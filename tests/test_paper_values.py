"""paper/values.tex must be what paper/scripts/make_values.py writes from the committed results.

The script reads the certificate summary, the certified lists, the Stim and memory-experiment
results and the machine-check summary, checks them against one another, and writes every
number that the paper prints.  This test regenerates the file into a temporary directory and
compares it byte for byte with the committed paper/values.tex, so that a change of a result
file without a regeneration (or a hand edit of values.tex) fails the suite.  Every line of
values.tex is derived from committed files (the git head printed there is the one recorded
in the certificate summary, not the current HEAD), so no line is excluded.  About 2 s.
"""
from __future__ import annotations

import difflib
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "paper" / "scripts" / "make_values.py"
COMMITTED = ROOT / "paper" / "values.tex"


def test_values_tex_is_regenerated(tmp_path):
    # make_values.py refuses when certify/certcheck.cpp is not the source recorded in the
    # certificate.  That is the case on a branch that changes certcheck (certcheck 2.1, d = 11)
    # until the certificate is re-run with it; the regression check certify/compare_regression.py
    # shows that the re-run gives the same results (see certify/README.md).
    summary = json.loads((ROOT / "certify" / "results" / "certificate_summary.json").read_text())
    recorded = summary["tools"]["certcheck"]["source_sha256"]
    current = hashlib.sha256((ROOT / "certify" / "certcheck.cpp").read_bytes()).hexdigest()
    if current != recorded:
        pytest.xfail("certify/certcheck.cpp differs from the certified source; "
                     "re-run the certificate (or the regression check) before regenerating values.tex")
    out = tmp_path / "values.tex"
    run = subprocess.run([sys.executable, str(SCRIPT), str(out)], capture_output=True, text=True,
                         timeout=120, cwd=tmp_path)
    assert run.returncode == 0, f"make_values.py failed:\n{run.stdout}\n{run.stderr}"
    fresh = out.read_text().splitlines()
    committed = COMMITTED.read_text().splitlines()
    diff = "\n".join(difflib.unified_diff(committed, fresh, "paper/values.tex (committed)",
                                          "make_values.py (fresh)", lineterm="", n=0))
    assert fresh == committed, ("paper/values.tex is stale; run "
                                "`.venv/bin/python paper/scripts/make_values.py` and rebuild the paper.\n" + diff)
