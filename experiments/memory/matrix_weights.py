"""Row and column weights of the decoding matrix of a memory experiment with two-flag gadgets.

The matrix has one row for each detector (changes of the check outcomes, all flag outcomes, and
the final comparison) and one column for each distinct effect of a single fault, taken from the
detector error model of Stim.  Both types of gadget carry flags here, unlike in the logical error
rate runs, and no detector is removed.  The question is whether the matrix stays sparse when the
distance and the number of rounds grow.  Codes with d > 9 come from ``twoflag/family.py``.

    .venv/bin/python experiments/memory/matrix_weights.py       # writes results/matrix_weights.json (seconds)
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from twoflag.family import build as family_member  # noqa: E402
from twoflag_stim.circuits import CODES, Noise, build_circuit  # noqa: E402
from twoflag_stim.distance import dem_mechanisms, dem_of  # noqa: E402

OUT = Path(__file__).resolve().parent / "results" / "matrix_weights.json"
PLACEMENT, PI = "f1s f2s d d d f1e d d d d f2e d", (0, 6, 7, 2, 3, 1, 4, 5)  # the example of the article
DISTANCES, ROUNDS = (5, 7, 9, 11, 13, 15, 17), (1, 2, 3, 4, 5)


def weights(d: int, rounds: int) -> dict:
    circuit = build_circuit(d, PI, PLACEMENT, rounds=(True,) * rounds, noise=Noise("depolarize"),
                            final_noisy=True, basis="Z", flagged="XZ")
    columns = [detectors for detectors, _ in dem_mechanisms(dem_of(circuit))]
    rows = Counter(detector for column in columns for detector in column)
    assert len(rows) == circuit.num_detectors, "a detector that no fault flips"
    return {"d": d, "rounds": rounds, "detectors": circuit.num_detectors, "mechanisms": len(columns),
            "max_column_weight": max(map(len, columns)), "max_row_weight": max(rows.values())}


def add_larger_codes() -> None:
    """Register the codes that ``twoflag_stim`` does not list, for this process only."""
    for d in DISTANCES:
        code = family_member(d)
        supports = [list(support) for support in code.faces.values()]
        if d in CODES:
            assert (CODES[d][0], sorted(CODES[d][1])) == (code.n, sorted(supports)), f"d={d}: the two codes differ"
        else:
            CODES[d] = (code.n, supports)


def main() -> None:
    add_larger_codes()
    table = [weights(d, rounds) for d in DISTANCES for rounds in ROUNDS]
    for d in DISTANCES:  # a longer experiment repeats the same rows and columns
        tail = [(r["max_column_weight"], r["max_row_weight"]) for r in table if r["d"] == d and r["rounds"] >= 3]
        assert len(set(tail)) == 1, f"d={d}: the weights still grow with the number of rounds"
    large = {(r["max_column_weight"], r["max_row_weight"]) for r in table if r["d"] >= 11 and r["rounds"] >= 3}
    assert len(large) == 1, "the weights still grow with the distance"
    OUT.write_text(json.dumps({"placement": PLACEMENT, "pi": PI, "noise": "depolarize, with idle errors",
                               "flagged": "XZ", "basis": "Z", "table": table}, indent=1) + "\n")
    for row in table:
        print(row)


if __name__ == "__main__":
    main()
