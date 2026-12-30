"""Every check script reproduces its record in proof/results/checks_summary.json.

The record of a script is its list of sub-checks (label, verdict and the
detail string with the counts and histograms) and its reported quantities;
only timings may differ.  The scripts that need more than a second or so are
marked slow."""
import json
from pathlib import Path

import pytest

import run_all

RECORDED = json.loads((Path(__file__).resolve().parents[1] / "results" / "checks_summary.json").read_text())["checks"]
# certificate_summary compares the certificate with the current sources of certify/ and twoflag/, so its
# record changes whenever those are edited; it is run by run_all.py, not pinned here.
NOT_PINNED = {"certificate_summary"}
SLOW = {"ancilla_subsets", "certificates", "changing_schedules", "coarse_flags", "counts_crosscheck", "counts_d9",
        "critical_patterns", "d5_local", "dominance", "duality", "lifting", "minplus_dp", "multiround", "orbit_expansion",
        "reduction", "reduction_d9", "reversal", "all_distances", "sector_reduction", "single_block", "single_flag_nogo",
        "subadditivity", "tl_equivalence", "w4_neutral"}
TIMEOUT_S = 170
COMPARED = ("name", "pass", "n_checks", "checks", "info")


def cases() -> list:
    return [pytest.param(name, marks=pytest.mark.slow) if name in SLOW else name
            for name in run_all.check_names() if name not in NOT_PINNED]


def test_the_summary_lists_every_script():
    assert set(RECORDED) == set(run_all.check_names())


@pytest.mark.parametrize("name", cases())
def test_script_reproduces_its_record(name):
    record = run_all.run_check(name, TIMEOUT_S)
    assert "error" not in record, record.get("error")
    for field in COMPARED:
        assert record[field] == RECORDED[name][field], field
