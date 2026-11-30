"""D9 cross-check of twoflag against the independent Stim circuits (twoflag_stim).

``twoflag_stim`` builds physical Stim circuits (correct CNOT directions, full
hyperedge DEM) and finds the exact circuit-level fault distance with its own C++
search.  It shares no code with twoflag.  Experiment A (noiseless round, noisy
round, noiseless round, perfect readout) is the circuit version of the column
model, so its exact distance must equal twoflag's minimum bad-set weight.

Cases: one known D9-valid schedule, one known schedule that is D7-valid but
not D9-valid (weight 8), and one random D9-valid and one random D7-valid,
D9-invalid schedule from the committed sweep results over all 954 placements.
"""
from __future__ import annotations

import csv
import gzip
import random
from pathlib import Path

import pytest
from known_schedules import D9_INVALID_D7_VALID, D9_VALID

from twoflag import cppcore
from twoflag.schedule import Schedule, all_placements
from twoflag.verify import Verifier

stim = pytest.importorskip("stim")
from twoflag_stim.circuits import experiment_a  # noqa: E402
from twoflag_stim.distance import exact_distance  # noqa: E402

RESULTS = Path(__file__).resolve().parents[2] / "twoflag" / "results"


def stim_tokens(placement: str) -> str:
    """'D'/'1'/'2' placement string -> twoflag_stim tokens ('d', 'f1s', 'f1e', ...).

    Written out here, not taken from ``twoflag_stim.placements.string_to_tokens``, so that the
    cross-check does not rest on that package's own reading of the placement strings."""
    started: set[str] = set()
    tokens = []
    for ch in placement:
        if ch == "D":
            tokens.append("d")
        else:
            tokens.append(f"f{ch}{'e' if ch in started else 's'}")
            started.add(ch)
    return " ".join(tokens)


def test_stim_tokens():
    assert stim_tokens("1DDD2DD1DD2D") == "f1s d d d f2s d d f1e d d f2e d"


def _valid_rows(d: int) -> set[tuple[int, str]]:
    """The ``(placement id, pi digits)`` of every schedule in the committed valid list at distance d."""
    with gzip.open(RESULTS / f"d{d}_valid.csv.gz", "rt") as f:
        return {(int(placement_id), pi) for placement_id, _, pi in list(csv.reader(f))[1:]}


@pytest.fixture(scope="module")
def d9_cases() -> list[tuple[Schedule, int | None]]:
    """``(schedule, minimum bad-set weight at d = 9 if it is asserted here, else None)``."""
    cases = [(Schedule.from_legacy714(known.legacy714_index), known.min_bad_weight[9])
             for known in (D9_INVALID_D7_VALID, D9_VALID)]
    if (RESULTS / "d9_valid.csv.gz").exists():
        rng = random.Random(909)
        valid_at_9 = sorted(_valid_rows(9))
        valid_at_7_only = sorted(_valid_rows(7) - set(valid_at_9))
        placements = all_placements()
        for rows, expected_weight in ((valid_at_9, 9), (valid_at_7_only, None)):
            placement_id, pi = rng.choice(rows)
            cases.append((Schedule(tuple(int(c) for c in pi), placements[placement_id]), expected_weight))
    return cases


def test_d9_python_and_cpp_agree_with_stim(d9_cases):
    verifier = Verifier.for_distance(9)
    schedules = [schedule for schedule, _ in d9_cases]
    from_python = [verifier.min_bad_weight(schedule) for schedule in schedules]
    for (schedule, expected_weight), weight in zip(d9_cases, from_python):
        if expected_weight is not None:
            assert weight == expected_weight, (schedule, weight)
    if cppcore.compiler() is not None:
        from_cpp, _ = cppcore.min_weights(9, [(schedule.placement_id, schedule.pi) for schedule in schedules])
        assert from_cpp == from_python
    for schedule, weight in zip(schedules, from_python):
        circuit = experiment_a(9, list(schedule.pi), stim_tokens(schedule.placement))
        distance = exact_distance(circuit, 8, want_witness=False).distance
        assert distance == weight, (schedule, distance, weight)
