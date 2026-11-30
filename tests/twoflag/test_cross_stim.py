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
    """'D'/'1'/'2' placement string -> twoflag_stim tokens ('d', 'f1s', 'f1e', ...)."""
    seen: dict[str, int] = {}
    out = []
    for ch in placement:
        if ch == "D":
            out.append("d")
        else:
            out.append(f"f{ch}{'s' if seen.get(ch, 0) == 0 else 'e'}")
            seen[ch] = seen.get(ch, 0) + 1
    return " ".join(out)


def test_stim_tokens():
    assert stim_tokens("1DDD2DD1DD2D") == "f1s d d d f2s d d f1e d d f2e d"


def _results_rows(d: int) -> set[tuple[int, str]]:
    with gzip.open(RESULTS / f"d{d}_valid.csv.gz", "rt") as f:
        return {(int(r[0]), r[2]) for r in list(csv.reader(f))[1:]}


@pytest.fixture(scope="module")
def d9_cases() -> list[tuple[Schedule, int]]:
    cases = [(Schedule.from_legacy714(known.legacy714_index), known.min_bad_weight[9])
             for known in (D9_INVALID_D7_VALID, D9_VALID)]
    if (RESULTS / "d9_valid.csv.gz").exists():
        rng = random.Random(909)
        v9 = sorted(_results_rows(9))
        only7 = sorted(_results_rows(7) - set(v9))
        P = all_placements()
        for rows, w in ((v9, 9), (only7, None)):
            pid, pi = rng.choice(rows)
            cases.append((Schedule(tuple(int(c) for c in pi), P[pid]), w))
    return cases


def test_d9_python_and_cpp_agree_with_stim(d9_cases):
    V = Verifier.for_distance(9)
    py = [V.min_bad_weight(s) for s, _ in d9_cases]
    for (s, expect), w in zip(d9_cases, py):
        if expect is not None:
            assert w == expect, (s, w)
    if cppcore.compiler() is not None:
        cpp, _ = cppcore.min_weights(9, [(s.placement_id, s.pi) for s, _ in d9_cases])
        assert cpp == py
    for (s, _), w in zip(d9_cases, py):
        res = exact_distance(experiment_a(9, list(s.pi), stim_tokens(s.placement)), 8, want_witness=False)
        assert res.distance == w, (s, res.distance, w)
