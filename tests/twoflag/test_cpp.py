"""The C++ generator agrees with the Python package."""
import csv
import random
import subprocess

import numpy as np
import pytest
from known_schedules import D9_VALID_ID34

from twoflag import cppcore
from twoflag.codes import DISTANCES, get_code
from twoflag.schedule import N_PERMS, Schedule, all_placements, canonical_to_legacy, lehmer_rank
from twoflag.verify import Verifier

pytestmark = pytest.mark.skipif(cppcore.compiler() is None, reason="no C++ compiler")


@pytest.fixture(scope="module", autouse=True)
def binary():
    return cppcore.ensure_built()


def test_placements_and_legacy_map_identical():
    c2l = canonical_to_legacy()
    expect = [(pid, seq, c2l.get(pid, -1)) for pid, seq in enumerate(all_placements())]
    assert cppcore.list_placements() == expect


@pytest.mark.parametrize("d", DISTANCES)
def test_supports_identical(d):
    code = get_code(d)
    assert cppcore.dump_code(d) == (code.n, list(code.checks))


def _random_schedules(rng, k):
    return [(rng.randrange(954), tuple(rng.sample(range(8), 8))) for _ in range(k)]


@pytest.mark.parametrize("d,k", [(5, 1500), (7, 400), (9, 16)])
def test_min_weights_agree_with_python(d, k, rng, legacy_d7_valid):
    V = Verifier.for_distance(d)
    sched = _random_schedules(rng, k)
    # enrich with near-misses: schedules that pass distance d - 2
    if d == 7:
        V5 = Verifier.for_distance(5)
        while len(sched) < k + 60:
            pid, pi = _random_schedules(rng, 1)[0]
            if V5.preserves(Schedule.from_ids(pid, pi)):
                sched.append((pid, pi))
    if d == 9:
        for i in rng.sample(list(legacy_d7_valid), 40):
            s = Schedule.from_legacy714(int(i))
            sched.append((s.placement_id, s.pi))
    cpp, info = cppcore.min_weights(d, sched)
    py = [V.min_bad_weight(Schedule.from_ids(pid, pi)) for pid, pi in sched]
    assert cpp == py
    assert info["n_schedules"] == len(sched)
    if d > 5:
        assert d in py and min(py) < d


def test_d5_sweep_reproduces_legacy_exactly(tmp_path, legacy_d5_valid):
    out = tmp_path / "v.csv"
    summary = cppcore.sweep(5, "legacy714", out=out)
    assert summary["n_valid"] == 679_680 and summary["n_schedules"] == 714 * N_PERMS
    with open(out) as f:
        rows = list(csv.reader(f))[1:]
    idx = np.array(sorted(int(r[1]) for r in rows))
    assert np.array_equal(idx, legacy_d5_valid)
    # legacy config index is consistent with (placement id, pi)
    c2l = canonical_to_legacy()
    for r in random.Random(3).sample(rows, 2000):
        assert int(r[1]) == c2l[int(r[0])] * N_PERMS + lehmer_rank([int(c) for c in r[2]])


def test_d7_sweep_reproduces_legacy_exactly(tmp_path, legacy_d7_valid):
    out = tmp_path / "v.csv"
    summary = cppcore.sweep(7, "all", out=out)
    with open(out) as f:
        rows = list(csv.reader(f))[1:]
    assert summary["n_valid"] == len(rows)
    idx = np.array(sorted(int(r[1]) for r in rows if r[1]))
    assert summary["n_valid_legacy714"] == idx.size == 16_128
    assert np.array_equal(idx, legacy_d7_valid)
    # every C++-valid row outside the legacy family is valid for Python as well
    V = Verifier.for_distance(7)
    extra = [r for r in rows if not r[1]]
    assert extra
    for r in extra:
        assert V.preserves(Schedule.from_ids(int(r[0]), [int(c) for c in r[2]]))


# ---------------------------------------------------------------- input validation
@pytest.mark.parametrize("line,message", [
    ("954,01234567", "out of range"),
    ("-1,01234567", "bad schedule line"),
    ("12,00000000", "bad permutation"),
    ("12,0123456", "bad permutation"),
    ("12,012345678", "bad permutation"),
    ("12,01234568", "bad permutation"),
    ("12", "bad schedule line"),
])
def test_schedules_mode_rejects_bad_input(tmp_path, line, message):
    src = tmp_path / "in.csv"
    src.write_text(line + "\n")
    proc = subprocess.run([str(cppcore.ensure_built()), "--distance", "5", "--schedules", str(src)],
                          capture_output=True, text=True)
    assert proc.returncode == 2 and message in proc.stderr, (proc.returncode, proc.stderr)


def test_schedules_mode_accepts_both_row_formats(tmp_path):
    known = D9_VALID_ID34
    assert (known.placement_id, known.legacy714_index, known.pi) == (34, 2907270, "06723145")
    src = tmp_path / "in.csv"
    src.write_text("placement_id,legacy_config_index,pi\n34,2907270,06723145\n34,06723145\n")
    proc = subprocess.run([str(cppcore.ensure_built()), "--distance", "7", "--schedules", str(src)],
                          capture_output=True, text=True, check=True)
    assert proc.stdout.splitlines()[1:] == ["34,06723145,7,1", "34,06723145,7,1"]


def test_witness_stream_flags_parse():
    proc = subprocess.run([str(cppcore.ensure_built()), "--distance", "4", "--witness-stream"],
                          capture_output=True, text=True)
    assert proc.returncode == 2
