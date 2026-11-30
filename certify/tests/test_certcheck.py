"""Tests of the independent certificate checker (certify/certcheck.cpp).

Run: .venv/bin/python -m pytest certify/tests -q

The checker must accept genuine witnesses and valid claims, and reject every
kind of corrupted input: wrong or incomplete witnesses, false valid claims,
non-canonical placements, non-permutations, missing or duplicated schedules.
Its two methods for a valid verdict (``block`` and ``mitm``) must agree.

The tests use ``TWOFLAG_THREADS`` threads per program (default 4).
"""
from __future__ import annotations

import json
import os
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from certify import run_certification as rc  # noqa: E402

SPACE = 954 * 40320
THREADS = os.environ.get("TWOFLAG_THREADS", "4")
METHODS = ("block", "mitm")
# Schedules (placement, pi) with known verdicts.
D9_VALID = ("1DDDD2DD1DD2", "51436720")             # valid at d = 5, 7 and 9
D9_INVALID_D7_VALID = ("1DDD2DD1DD2D", "31254067")  # valid at d = 5 and 7; its smallest bad set at d = 9 has 8 faults
D5_INVALID = ("12D12DDDDDDD", "01234567")


@pytest.fixture(scope="module")
def certcheck() -> str:
    rc.ensure_built()
    return str(rc.CERTCHECK_BIN)


def run_stream(certcheck: str, d: int, text: str, *extra: str) -> dict:
    proc = subprocess.run([certcheck, "--distance", str(d), "--threads", THREADS, *extra], input=text,
                          capture_output=True, text=True)
    out = json.loads(proc.stdout)
    assert proc.returncode == (0 if out["ok"] else 1)
    return out


def check_list(certcheck: str, d: int, rows: list[tuple[str, str]], tmp_path: Path, method: str = "block",
               max_weight: int | None = None) -> list[str]:
    src = tmp_path / "list.txt"
    src.write_text("".join(f"{p} {pi}\n" for p, pi in rows))
    bound = [] if max_weight is None else ["--max-weight", str(max_weight)]
    proc = subprocess.run([certcheck, "--distance", str(d), "--threads", THREADS, "--method", method,
                           "--check-list", str(src), *bound], capture_output=True, text=True, check=True)
    assert json.loads(proc.stderr)["method"] == method
    return proc.stdout.splitlines()


def random_schedules(n: int, seed: int) -> list[tuple[str, str]]:
    rng = random.Random(seed)
    placements = rc.placements()
    return [(rng.choice(placements), "".join(rng.sample("01234567", 8))) for _ in range(n)]


def verdicts(lines: list[str]) -> list[str]:
    """The verdict word of each check-list output line (the bad set after ``BAD`` may differ by method)."""
    return [line.split()[2] for line in lines]


def test_self_test(certcheck):
    proc = subprocess.run([certcheck, "--self-test"], capture_output=True, text=True)
    assert proc.returncode == 0 and json.loads(proc.stdout)["self_test"] is True


def test_placement_enumeration_matches_twoflag():
    from twoflag.schedule import all_placements
    assert rc.placements() == list(all_placements())


@pytest.mark.parametrize("method", METHODS)
def test_check_list_verdicts(certcheck, tmp_path, method):
    res = check_list(certcheck, 5, [D9_VALID, D5_INVALID], tmp_path, method)
    assert res[0].endswith(" VALID") and " BAD " in res[1]
    res = check_list(certcheck, 7, [D9_VALID, D9_INVALID_D7_VALID], tmp_path, method)
    assert all(r.endswith(" VALID") for r in res)
    res = check_list(certcheck, 9, [D9_VALID], tmp_path, method)
    assert res == [f"{D9_VALID[0]} {D9_VALID[1]} VALID"]


@pytest.mark.parametrize("method", METHODS)
def test_max_weight_bounds_the_bad_set(certcheck, tmp_path, method):
    """--max-weight W: VALID iff there is no bad set of at most W faults (odd and even W)."""
    row = D9_INVALID_D7_VALID
    assert verdicts(check_list(certcheck, 9, [row], tmp_path, method, max_weight=7)) == ["VALID"]
    (res,) = check_list(certcheck, 9, [row], tmp_path, method, max_weight=8)
    assert len(res.split(" BAD ")[1].split()) == 8


@pytest.mark.parametrize("d,n,bounds", [(5, 60, range(1, 9)), (7, 12, range(1, 9)), (9, 3, (7, 8))])
def test_methods_agree(certcheck, tmp_path, d, n, bounds):
    rows = random_schedules(n, seed=d) + [D9_VALID, D9_INVALID_D7_VALID, D5_INVALID]
    for max_weight in bounds:
        by_method = [verdicts(check_list(certcheck, d, rows, tmp_path, m, max_weight)) for m in METHODS]
        assert by_method[0] == by_method[1], f"d={d}, max weight {max_weight}"


def test_check_list_reports_lines_that_are_not_schedules(certcheck, tmp_path):
    src = tmp_path / "list.txt"
    src.write_text(f"{D9_VALID[0]} {D9_VALID[1]}\n21D21DDDDDDD 01234567\n{D9_VALID[0]} 01234566\n")
    proc = subprocess.run([certcheck, "--distance", "5", "--threads", THREADS, "--check-list", str(src)],
                          capture_output=True, text=True)
    res = proc.stdout.splitlines()
    assert proc.returncode == 2
    assert res[0].endswith(" VALID") and " ERROR " in res[1] and " ERROR " in res[2]


@pytest.mark.parametrize("method", METHODS)
@pytest.mark.parametrize("d,row", [(5, D5_INVALID), (9, D9_INVALID_D7_VALID)])
def test_exhaustive_witness_is_accepted_by_stream_mode(certcheck, tmp_path, d, row, method):
    (res,) = check_list(certcheck, d, [row], tmp_path, method)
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


@pytest.mark.parametrize("method", METHODS)
def test_false_valid_claim_is_refuted_and_duplicates_detected(certcheck, method):
    text = f"{D5_INVALID[0]} {D5_INVALID[1]} V\n{D9_VALID[0]} {D9_VALID[1]} V\n{D9_VALID[0]} {D9_VALID[1]} V\n"
    out = run_stream(certcheck, 5, text, "--method", method)
    assert out["method"] == method
    assert out["valid_refuted"] == 1 and out["valid_exhaustively_verified"] == 2
    assert out["duplicated"] == 1 and out["missing"] == SPACE - 2 and not out["ok"]
    assert "refuted by bad set" in " ".join(out["errors"])


def test_defer_exhaustive_proves_no_valid_claim(certcheck):
    out = run_stream(certcheck, 5, f"{D5_INVALID[0]} {D5_INVALID[1]} V\n", "--defer-exhaustive")
    assert out["exhaustive_deferred"] and out["valid_claims"] == 1
    assert out["valid_exhaustively_verified"] == 0 and out["valid_refuted"] == 0


def test_full_d5_certificate(certcheck):
    """The complete D5 pipeline: witness generator | certcheck (10 s on 18 threads, about 1 min on 2)."""
    producer = [str(rc.GENERATOR_BIN), "--distance", "5", "--witness-stream", "--threads", THREADS]
    consumer = [certcheck, "--distance", "5", "--threads", THREADS]
    gen_run, check_run = rc.run_pipeline([producer, consumer], timeout=600)
    check = rc.last_json(check_run.stdout)
    assert gen_run.returncode == 0 and check_run.returncode == 0 and check["ok"]
    assert check["method"] == "block"
    assert check["valid_claims"] == check["valid_exhaustively_verified"] == 794_880
    assert check["witnesses_verified"] == SPACE - 794_880
    summary = rc.DEFAULT_RESULTS / "certificate_summary.json"
    if summary.exists():
        assert check["valid_list_sha256"] == json.loads(summary.read_text())["distances"]["5"]["valid_list_sha256"]
