"""Tests of the independent certificate checker (certify/certcheck.cpp).

Run: .venv/bin/python -m pytest certify/tests -q

The checker must accept genuine witnesses and valid claims, and reject every
kind of corrupted input: wrong or incomplete witnesses, false valid claims,
non-canonical placements, non-permutations, missing or duplicated schedules.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from certify import run_certification as rc  # noqa: E402

SPACE = 954 * 40320
# (placement, pi) known from the sweeps (D9-valid implies D7- and D5-valid)
D9_VALID = ("1DDDD2DD1DD2", "51436720")      # legacy row 7606505
D9_INVALID_D7_VALID = ("1DDD2DD1DD2D", "31254067")  # legacy row 6184974 (weight 8)
D5_INVALID = ("12D12DDDDDDD", "01234567")


@pytest.fixture(scope="module")
def certcheck() -> str:
    rc.ensure_built()
    return str(rc.CERTCHECK_BIN)


def run_stream(certcheck: str, d: int, text: str, *extra: str) -> dict:
    proc = subprocess.run([certcheck, "--distance", str(d), "--threads", "2", *extra], input=text,
                          capture_output=True, text=True)
    out = json.loads(proc.stdout)
    assert proc.returncode == (0 if out["ok"] else 1)
    return out


def check_list(certcheck: str, d: int, rows: list[tuple[str, str]], tmp_path: Path) -> list[str]:
    src = tmp_path / "list.txt"
    src.write_text("".join(f"{p} {pi}\n" for p, pi in rows))
    proc = subprocess.run([certcheck, "--distance", str(d), "--threads", "2", "--check-list", str(src)],
                          capture_output=True, text=True, check=True)
    return proc.stdout.splitlines()


def test_self_test(certcheck):
    proc = subprocess.run([certcheck, "--self-test"], capture_output=True, text=True)
    assert proc.returncode == 0 and json.loads(proc.stdout)["self_test"] is True


def test_placement_enumeration_matches_twoflag():
    from twoflag.schedule import all_placements
    assert rc.placements() == list(all_placements())


def test_check_list_verdicts(certcheck, tmp_path):
    res = check_list(certcheck, 5, [D9_VALID, D5_INVALID], tmp_path)
    assert res[0].endswith(" VALID") and " BAD " in res[1]
    res = check_list(certcheck, 7, [D9_VALID, D9_INVALID_D7_VALID], tmp_path)
    assert all(r.endswith(" VALID") for r in res)
    res = check_list(certcheck, 9, [D9_VALID], tmp_path)
    assert res == [f"{D9_VALID[0]} {D9_VALID[1]} VALID"]


@pytest.mark.parametrize("d,row", [(5, D5_INVALID), (9, D9_INVALID_D7_VALID)])
def test_exhaustive_witness_is_accepted_by_stream_mode(certcheck, tmp_path, d, row):
    (res,) = check_list(certcheck, d, [row], tmp_path)
    witness = res.split(" BAD ")[1]
    assert len(witness.split()) < d
    out = run_stream(certcheck, d, f"{row[0]} {row[1]} W {witness}\n")
    assert out["witnesses_verified"] == 1 and out["malformed_or_bad_lines"] == 0
    assert out["missing"] == SPACE - 1 and not out["ok"]


def test_corrupted_witnesses_are_rejected(certcheck, tmp_path):
    (res,) = check_list(certcheck, 5, [D5_INVALID], tmp_path)
    faults = res.split(" BAD ")[1].split()
    head = f"{D5_INVALID[0]} {D5_INVALID[1]}"
    bad_lines = [
        f"{head} W {' '.join(faults[:-1])}",            # incomplete: nonzero syndrome/flags or even parity
        f"{head} W {' '.join(faults + faults[:1])}",    # repeated fault
        f"{head} W {' '.join(faults)} q99",             # qubit out of range
        f"{head} W {' '.join(faults)} g7.12",           # event position out of range
        f"{head} W {' '.join(faults)} f7.2",            # flag index out of range
        f"{head} X",                                    # unknown claim
        f"21D21DDDDDDD {D5_INVALID[1]} W {' '.join(faults)}",  # non-canonical placement
        f"{D5_INVALID[0]} 01234566 W {' '.join(faults)}",      # not a permutation
    ]
    out = run_stream(certcheck, 5, "\n".join(bad_lines) + "\n")
    assert out["malformed_or_bad_lines"] == len(bad_lines) and out["witnesses_verified"] == 0


def test_false_valid_claim_is_refuted_and_duplicates_detected(certcheck):
    text = f"{D5_INVALID[0]} {D5_INVALID[1]} V\n{D9_VALID[0]} {D9_VALID[1]} V\n{D9_VALID[0]} {D9_VALID[1]} V\n"
    out = run_stream(certcheck, 5, text)
    assert out["valid_refuted"] == 1 and out["valid_exhaustively_verified"] == 2
    assert out["duplicated"] == 1 and out["missing"] == SPACE - 2 and not out["ok"]
    assert "refuted by bad set" in " ".join(out["errors"])


def test_full_d5_certificate(certcheck):
    """The complete D5 pipeline: witness generator | certcheck (about 10-20 s)."""
    producer = [str(rc.GENERATOR_BIN), "--distance", "5", "--witness-stream"]
    consumer = [certcheck, "--distance", "5"]
    out, _, gen_err, prc, crc = rc.run_pipeline(producer, consumer, timeout=600)
    check = rc.last_json(out)
    assert prc == 0 and crc == 0 and check["ok"]
    assert check["valid_claims"] == check["valid_exhaustively_verified"] == 794_880
    assert check["witnesses_verified"] == SPACE - 794_880
    summary = rc.RESULTS / "certificate_summary.json"
    if summary.exists():
        assert check["valid_list_sha256"] == json.loads(summary.read_text())["distances"]["5"]["valid_list_sha256"]
