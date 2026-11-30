"""Readers of the certified results (``certify/results``), shared by the figure scripts.

Nothing here computes a verdict: the functions read the certificate summary
and the certified valid lists and derive counts from them.
"""
from __future__ import annotations

import gzip
import json
from functools import lru_cache

import pubstyle as ps

RESULTS = ps.ROOT / "certify" / "results"
DISTANCES = (5, 7, 9)
N_GAPS = 9


@lru_cache(maxsize=None)
def summary() -> dict:
    data = json.loads((RESULTS / "certificate_summary.json").read_text())
    assert data["certified"] is True, "the certificate summary is not marked certified"
    for d in DISTANCES:
        entry = data["distances"][str(d)]
        assert entry["certified"] is True
        assert entry["valid"] + entry["invalid"] == entry["space"]
        assert entry["witnesses_verified"] == entry["invalid"]
        assert entry["valid_proved_by_block_method"] == entry["valid"] == entry["valid_exhaustively_verified"]
        assert entry["methods_agree_on_every_valid_schedule"] is True
        assert entry["coverage"] == {"lines": entry["space"], "missing": 0, "duplicated": 0,
                                     "malformed_or_bad_lines": 0}
        assert data["counts"][str(d)] == entry["valid"]
    return data


@lru_cache(maxsize=None)
def valid_list(d: int) -> tuple[tuple[str, str], ...]:
    """The certified valid schedules of distance d as ``(placement, pi)`` strings, in file order."""
    with gzip.open(RESULTS / f"d{d}_valid.txt.gz", "rt") as fh:
        rows = tuple(tuple(line.split()) for line in fh if line.strip())
    assert len(rows) == summary()["counts"][str(d)], f"d={d}: list length differs from the certified count"
    assert len(set(rows)) == len(rows)
    return rows


def gap_pairs(placement: str) -> tuple[tuple[int, int], tuple[int, int]]:
    """``(start gap, end gap)`` of flag 1 and of flag 2; gap g lies after g data CNOTs."""
    gap = 0
    gaps: dict[str, list[int]] = {"1": [], "2": []}
    for event in placement:
        if event == "D":
            gap += 1
        else:
            gaps[event].append(gap)
    return (gaps["1"][0], gaps["1"][1]), (gaps["2"][0], gaps["2"][1])


@lru_cache(maxsize=None)
def derived_counts(d: int) -> dict:
    rows = valid_list(d)
    placements = sorted({placement for placement, _ in rows})
    return {"valid": len(rows), "distinct_pi": len({pi for _, pi in rows}), "valid_placements": len(placements),
            "placements": placements}
