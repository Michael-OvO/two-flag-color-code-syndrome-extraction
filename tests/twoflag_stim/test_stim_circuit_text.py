"""The exact text of 40 circuits is pinned, so that a change to the circuit builder that
alters any gate, noise channel, detector or observable is noticed.

A pin is the first 16 hex digits of the SHA-256 of ``str(circuit)``.  The pins were
recorded with Stim ``STIM_VERSION_OF_RESULTS``; another Stim version may print circuits
differently, so the test is skipped there.
"""
import hashlib
import random

import pytest
import stim

from twoflag_stim.circuits import (UNFLAGGED_W8_SCHEDULE, build_circuit, experiment_a, experiment_b,
                                   experiment_both)
from twoflag_stim.distance import STIM_VERSION_OF_RESULTS
from twoflag_stim.placements import placement_by_id

PINS = {
    "d3/A": "bbbde8b46f1b8406", "d3/AX": "5da77632033612c4", "d3/B2": "6f0d061ef2c79181",
    "d3/B3": "68b0eacda807ae56", "d3/B2X": "25987ad9d9e0bbd3", "d3/Adep": "0a7c341ad2926155",
    "d3/Both": "00eb5cfa9d22fbba", "d3/capacityZ": "68b968c62e8046ba", "d3/capacityX": "3c1982ea0b2212ff",
    "d3/A-bare-w4": "39c667325ace17ac",
    "d5.0/A": "2ca8620c874f5f0e", "d5.0/AX": "d821b3292c3009d5", "d5.0/B2": "6b9c0d52e3675345",
    "d5.0/B3": "3b36e83b0050f626", "d5.0/B2X": "9ee3b2aea73b36f0", "d5.0/Adep": "d6fc5664cec2bc1f",
    "d5.0/Both": "0360670109fcb068",
    "d5.1/A": "3369cda01cbbe206", "d5.1/AX": "fb716e632a68b4a1", "d5.1/B2": "13694255854c92f7",
    "d5.1/B3": "fa61b4258449c661", "d5.1/B2X": "c185e12318b05042", "d5.1/Adep": "5252f53d28ecb68a",
    "d5.1/Both": "a4028016a6aaccf0",
    "d5/AX-orderZX": "9b42b91b2d0d734b", "d5/AX-unflagged": "5ef578753d522b80",
    "d5/Both-flaggedX": "41701c043085733b", "d5/A-bare8": "27840409979e7574",
    "d7/A": "ba2434089aeadbc4", "d7/AX": "b360f9ffc250a4d6", "d7/B2": "b93f482159670cf4",
    "d7/B3": "688540e922bf0c50", "d7/B2X": "d39b01b0c6ceecd2", "d7/Adep": "e30b1d75ff0df892",
    "d7/Both": "9927a82a9449ad80",
    "d9/A": "9d5a771818a72294", "d9/AX": "33754fc784b29e53", "d9/B2": "d92d0b3a72eaa1bf",
    "d9/Both": "5ba3baf63dda3429", "d9/capacityZ": "ec46c19b5353f92b",
}


def all_experiments(d, pi=None, placement=None) -> dict[str, stim.Circuit]:
    return {"A": experiment_a(d, pi, placement),
            "AX": experiment_a(d, pi, placement, basis="X"),
            "B2": experiment_b(d, pi, placement, R=2),
            "B3": experiment_b(d, pi, placement, R=3),
            "B2X": experiment_b(d, pi, placement, R=2, basis="X"),
            "Adep": experiment_a(d, pi, placement, noise_kind="depolarize"),
            "Both": experiment_both(d, pi, placement)}


def pinned_circuits() -> dict[str, stim.Circuit]:
    rng = random.Random(2026)

    def random_schedule():
        pi = list(range(8))
        rng.shuffle(pi)
        return pi, placement_by_id(rng.randrange(954))

    circuits = {f"d3/{name}": circuit for name, circuit in all_experiments(3).items()}
    circuits["d3/capacityZ"] = build_circuit(3, code_capacity=True)
    circuits["d3/capacityX"] = build_circuit(3, code_capacity=True, basis="X")
    circuits["d3/A-bare-w4"] = experiment_a(3, w4_schedule="d d d d")
    for k in range(2):
        circuits.update({f"d5.{k}/{name}": circuit for name, circuit in all_experiments(5, *random_schedule()).items()})
    pi, placement = random_schedule()
    circuits["d5/AX-orderZX"] = experiment_a(5, pi, placement, basis="X", order="ZX")
    circuits["d5/AX-unflagged"] = experiment_a(5, pi, placement, basis="X", flagged="")
    circuits["d5/Both-flaggedX"] = experiment_both(5, pi, placement, flagged="X")
    circuits["d5/A-bare8"] = experiment_a(5, list(range(8)), UNFLAGGED_W8_SCHEDULE)
    circuits.update({f"d7/{name}": circuit for name, circuit in all_experiments(7, *random_schedule()).items()})
    d9 = all_experiments(9, *random_schedule())
    circuits.update({f"d9/{name}": d9[name] for name in ("A", "AX", "B2", "Both")})
    circuits["d9/capacityZ"] = build_circuit(9, code_capacity=True)
    return circuits


@pytest.mark.skipif(stim.__version__ != STIM_VERSION_OF_RESULTS,
                    reason=f"pins were recorded with Stim {STIM_VERSION_OF_RESULTS}")
def test_circuit_text_is_pinned():
    digests = {name: hashlib.sha256(str(circuit).encode()).hexdigest()[:16]
               for name, circuit in pinned_circuits().items()}
    assert digests == PINS
