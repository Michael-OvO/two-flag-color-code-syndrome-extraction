"""The C++ generator agrees with the Python package."""
import csv
import random
import subprocess

import numpy as np
import pytest
from known_schedules import D9_VALID_ID34

from twoflag import cppcore
from twoflag.codes import DISTANCES, get_code
from twoflag.schedule import (
    N_PERMS,
    Schedule,
    all_placements,
    canonical_to_legacy,
    lehmer_rank,
)
from twoflag.verify import Verifier

pytestmark = pytest.mark.skipif(cppcore.compiler() is None, reason="no C++ compiler")


@pytest.fixture(scope="module", autouse=True)
def binary():
    return cppcore.ensure_built()


def test_placements_and_legacy_map_identical():
    legacy_pair = canonical_to_legacy()
    expected = [(placement_id, placement, legacy_pair.get(placement_id, -1))
                for placement_id, placement in enumerate(all_placements())]
    assert cppcore.list_placements() == expected


@pytest.mark.parametrize("d", DISTANCES)
def test_supports_identical(d):
    code = get_code(d)
    assert cppcore.dump_code(d) == (code.n, list(code.checks))


def _random_schedules(rng, count):
    """``count`` uniformly random ``(placement id, pi)`` pairs."""
    return [(rng.randrange(954), tuple(rng.sample(range(8), 8))) for _ in range(count)]


@pytest.mark.parametrize("d,n_random", [(5, 1500), (7, 400), (9, 16)])
def test_min_weights_agree_with_python(d, n_random, rng, legacy_d7_valid):
    verifier = Verifier.for_distance(d)
    schedules = _random_schedules(rng, n_random)
    # enrich with near-misses: schedules that pass distance d - 2
    if d == 7:
        verifier_d5 = Verifier.for_distance(5)
        while len(schedules) < n_random + 60:
            placement_id, pi = _random_schedules(rng, 1)[0]
            if verifier_d5.preserves(Schedule.from_ids(placement_id, pi)):
                schedules.append((placement_id, pi))
    if d == 9:
        for config_index in rng.sample(list(legacy_d7_valid), 40):
            schedule = Schedule.from_legacy714(int(config_index))
            schedules.append((schedule.placement_id, schedule.pi))
    from_cpp, summary = cppcore.min_weights(d, schedules)
    from_python = [verifier.min_bad_weight(Schedule.from_ids(placement_id, pi)) for placement_id, pi in schedules]
    assert from_cpp == from_python
    assert summary["n_schedules"] == len(schedules)
    if d > 5:
        assert d in from_python and min(from_python) < d


def _valid_rows(path) -> list[list[str]]:
    """The rows ``[placement_id, legacy_config_index or "", pi]`` of a valid list written by the generator."""
    with open(path) as f:
        return list(csv.reader(f))[1:]  # skip the header


def test_d5_sweep_reproduces_legacy_exactly(tmp_path, legacy_d5_valid):
    out = tmp_path / "v.csv"
    summary = cppcore.sweep(5, "legacy714", out=out, engine="reference")
    assert summary["n_valid"] == 679_680 and summary["n_schedules"] == 714 * N_PERMS
    rows = _valid_rows(out)
    config_indices = np.array(sorted(int(config_index) for _, config_index, _ in rows))
    assert np.array_equal(config_indices, legacy_d5_valid)
    # legacy config index is consistent with (placement id, pi)
    legacy_pair = canonical_to_legacy()
    for placement_id, config_index, pi in random.Random(3).sample(rows, 2000):
        assert int(config_index) == legacy_pair[int(placement_id)] * N_PERMS + lehmer_rank([int(c) for c in pi])


def test_d7_sweep_reproduces_legacy_exactly(tmp_path, legacy_d7_valid):
    out = tmp_path / "v.csv"
    summary = cppcore.sweep(7, "all", out=out, engine="reference")
    rows = _valid_rows(out)
    assert summary["n_valid"] == len(rows)
    config_indices = np.array(sorted(int(config_index) for _, config_index, _ in rows if config_index))
    assert summary["n_valid_legacy714"] == config_indices.size == 16_128
    assert np.array_equal(config_indices, legacy_d7_valid)
    # every C++-valid row outside the legacy family is valid for Python as well
    verifier = Verifier.for_distance(7)
    outside_legacy = [(placement_id, pi) for placement_id, config_index, pi in rows if not config_index]
    assert outside_legacy
    for placement_id, pi in outside_legacy:
        assert verifier.preserves(Schedule.from_ids(int(placement_id), [int(c) for c in pi]))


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
                          capture_output=True, text=True, check=False)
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
                          capture_output=True, text=True, check=False)
    assert proc.returncode == 2
