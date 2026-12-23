"""certcheck 2.1 at d = 11 ([[71, 1, 11]], 81-bit keys) and the sharded check-list mode.

The mutants of the d <= 9 tests, at d = 11: a corrupted witness, a witness with d faults, a false
VALID claim, a tampered stream line.  The plain search at the full bound W = 10 takes minutes per
valid schedule, so here it runs at W = 6 for the agreement test and at W = 10 only on a schedule
with a bad set (it stops at the first pass that shows one); the W = 10 runs on valid schedules are
the smoke test in certify/README.md and the cluster job hpc/certify_d11.sbatch.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import pytest

from certify import run_certification as rc
from test_certcheck import D9_VALID, METHODS, SPACE, THREADS, check_list, random_schedules, run_stream, verdicts

# In V7 minus V9; at d = 11 its smallest bad set has 10 faults (research notes, experiments/d11).
D11_BAD_AT_10 = ("1D2DDD1DDDD2", "47605123")


@pytest.fixture(scope="module")
def certcheck() -> str:
    rc.ensure_built()
    return str(rc.CERTCHECK_BIN)


def test_d11_block_method_verdicts(certcheck, tmp_path):
    res = check_list(certcheck, 11, [D9_VALID, D11_BAD_AT_10], tmp_path, "block")
    assert res[0] == f"{D9_VALID[0]} {D9_VALID[1]} VALID"
    assert len(res[1].split(" BAD ")[1].split()) == 10
    assert verdicts(check_list(certcheck, 11, [D11_BAD_AT_10], tmp_path, "block", max_weight=9)) == ["VALID"]


def test_d11_plain_search_finds_the_bad_set_of_10(certcheck, tmp_path):
    (res,) = check_list(certcheck, 11, [D11_BAD_AT_10], tmp_path, "mitm")
    assert len(res.split(" BAD ")[1].split()) == 10


def test_d11_methods_agree_at_small_bounds(certcheck, tmp_path):
    rows = random_schedules(6, seed=11) + [D9_VALID, D11_BAD_AT_10]
    for max_weight in (3, 4, 5, 6):
        by_method = [verdicts(check_list(certcheck, 11, rows, tmp_path, m, max_weight)) for m in METHODS]
        assert by_method[0] == by_method[1], f"max weight {max_weight}"


def test_d11_witness_is_accepted_and_mutants_rejected(certcheck, tmp_path):
    (res,) = check_list(certcheck, 11, [D11_BAD_AT_10], tmp_path, "block")
    faults = res.split(" BAD ")[1].split()
    head = f"{D11_BAD_AT_10[0]} {D11_BAD_AT_10[1]}"
    out = run_stream(certcheck, 11, f"{head} W {' '.join(faults)}\n", "--defer-exhaustive")
    assert out["witnesses_verified"] == 1 and out["malformed_or_bad_lines"] == 0
    assert out["witness_size_histogram"] == {"10": 1} and out["missing"] == SPACE - 1 and not out["ok"]
    extra = "q70" if "q70" not in faults else "q69"
    first_q = next(i for i, f in enumerate(faults) if f.startswith("q"))
    other = next(f"q{q}" for q in range(71) if f"q{q}" not in faults)
    moved = faults[:first_q] + [other] + faults[first_q + 1:]
    bad_lines = [
        f"{head} W {' '.join(faults[:-1])}",            # one fault dropped: the XOR is not 1
        f"{head} W {' '.join(faults + faults[:1])}",    # repeated fault
        f"{head} W {' '.join(faults)} {extra}",         # 11 faults: also not bad, and not < d
        f"{head} W {' '.join(faults)} q71",             # qubit out of range at n = 71
        f"{head} W {' '.join(faults)} g35.0",           # check row out of range (35 checks)
        f"{head} W {' '.join(faults)} f19.2",           # flag index out of range (row 19 has two flags)
        f"{head} W {' '.join(faults)} g23.6",           # event position out of range (row 23 is weight 4)
        f"{head} W {' '.join(moved)}",                  # one data fault on another qubit
    ]
    out = run_stream(certcheck, 11, "\n".join(bad_lines) + "\n", "--defer-exhaustive")
    assert out["malformed_or_bad_lines"] == len(bad_lines) and out["witnesses_verified"] == 0


def test_d11_witness_with_d_faults_is_rejected(certcheck, tmp_path):
    """A genuine bad set of 11 faults is not a witness at d = 11 (it must have fewer than d)."""
    (res,) = check_list(certcheck, 11, [D11_BAD_AT_10], tmp_path, "block")
    faults = res.split(" BAD ")[1].split()
    head = f"{D11_BAD_AT_10[0]} {D11_BAD_AT_10[1]}"
    # Add a fault whose key is 0: an X on the ancilla before the first CNOT of a gadget spreads to the
    # whole check (a stabilizer) and flips its flag twice (self-test "location 0 is zero").
    eleven = faults + ["g0.0"]
    out = run_stream(certcheck, 11, f"{head} W {' '.join(eleven)}\n", "--defer-exhaustive")
    assert out["witnesses_verified"] == 0 and out["malformed_or_bad_lines"] == 1
    assert ">= d faults" in out["errors"][0]


@pytest.mark.parametrize("method", ("block",))
def test_d11_false_valid_claim_is_refuted(certcheck, method):
    text = f"{D11_BAD_AT_10[0]} {D11_BAD_AT_10[1]} V\n{D9_VALID[0]} {D9_VALID[1]} V\n"
    out = run_stream(certcheck, 11, text, "--method", method)
    assert out["valid_refuted"] == 1 and out["valid_exhaustively_verified"] == 1 and not out["ok"]
    assert "refuted by bad set" in " ".join(out["errors"])


def test_d11_false_valid_claim_is_refuted_by_the_plain_search(certcheck, tmp_path):
    out = run_stream(certcheck, 11, f"{D11_BAD_AT_10[0]} {D11_BAD_AT_10[1]} V\n", "--method", "mitm")
    assert out["valid_refuted"] == 1 and not out["ok"]


def run_shard(certcheck: str, src: Path, shard: str | None, method: str = "mitm") -> tuple[list[str], dict]:
    command = [certcheck, "--distance", "5", "--threads", THREADS, "--method", method, "--check-list", str(src)]
    if shard is not None:
        command += ["--shard", shard]
    proc = subprocess.run(command, capture_output=True, text=True, check=True)
    return proc.stdout.splitlines(), json.loads(proc.stderr)


def test_shards_partition_the_list(certcheck, tmp_path):
    rows = random_schedules(53, seed=5)
    src = tmp_path / "list.txt"
    text = "".join(f"{p} {pi}\n" for p, pi in rows)
    src.write_text(text.replace("\n", "\n\n", 3))  # empty lines are not lines of the list
    whole, summary = run_shard(certcheck, src, None)
    assert len(whole) == 53 and summary["list_sha256"] == hashlib.sha256(text.encode()).hexdigest()
    nshards = 7
    pieces = []
    for i in range(nshards):
        lines, info = run_shard(certcheck, src, f"{i}/{nshards}")
        a, b = i * 53 // nshards, (i + 1) * 53 // nshards
        assert (info["shard"], info["nshards"], info["first_line"], info["end_line"]) == (i, nshards, a, b)
        assert info["list_lines"] == 53 and info["list_sha256"] == summary["list_sha256"]
        assert info["slice_sha256"] == hashlib.sha256("".join(f"{p} {pi}\n" for p, pi in rows[a:b]).encode()).hexdigest()
        again, _ = run_shard(certcheck, src, f"{i}/{nshards}")
        assert again == lines  # a shard run again prints the same lines
        pieces += lines
    assert pieces == whole


@pytest.mark.parametrize("shard", ("7/7", "-1/3", "1", "a/b", "0/0"))
def test_bad_shard_arguments_are_refused(certcheck, tmp_path, shard):
    src = tmp_path / "list.txt"
    src.write_text(f"{D9_VALID[0]} {D9_VALID[1]}\n")
    proc = subprocess.run([certcheck, "--distance", "5", "--check-list", str(src), "--shard", shard],
                          capture_output=True, text=True)
    assert proc.returncode == 2 and proc.stdout == ""
