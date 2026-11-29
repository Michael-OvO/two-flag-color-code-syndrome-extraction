"""Regenerate twoflag/results/: full sweeps for d = 5, 7, 9 and legacy comparison.

    python -m twoflag.reproduce [--threads N]

Writes per distance: ``d{d}_summary.json`` (C++ sweep summary over all 954
placements and over the legacy 714), ``d{d}_counts.csv`` (valid count per
placement) and ``d{d}_valid.csv.gz`` (placement_id, legacy_config_index, pi).
``comparison.json`` holds nesting / reversal checks, the exact diff against
the legacy valid sets (bitsets in tests/twoflag/data) and the D9 cost of the
full DP per distinct table on the D7-valid schedules.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import shutil
import tempfile
from pathlib import Path

import numpy as np

from . import cppcore
from .schedule import Schedule

RESULTS = Path(__file__).resolve().parent / "results"
LEGACY = Path(__file__).resolve().parents[1] / "tests" / "twoflag" / "data"


def _legacy_set(d: int) -> set[int] | None:
    p = LEGACY / f"legacy_d{d}_valid_bitset.bin.gz"
    if not p.exists():
        return None
    bits = np.unpackbits(np.frombuffer(gzip.decompress(p.read_bytes()), dtype=np.uint8))[:714 * 40320]
    return set(int(i) for i in np.flatnonzero(bits))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--threads", type=int)
    a = ap.parse_args(argv)
    RESULTS.mkdir(exist_ok=True)
    valid: dict[int, list[tuple[int, str, str]]] = {}
    comparison: dict = {}
    with tempfile.TemporaryDirectory() as tmp:
        for d in (5, 7, 9):
            out = Path(tmp) / f"d{d}.csv"
            full = cppcore.sweep(d, "all", a.threads, out=out, counts=RESULTS / f"d{d}_counts.csv")
            leg = cppcore.sweep(d, "legacy714", a.threads)
            (RESULTS / f"d{d}_summary.json").write_text(json.dumps({"all954": full, "legacy714": leg}, indent=1))
            with open(out, "rb") as src, gzip.GzipFile(RESULTS / f"d{d}_valid.csv.gz", "wb", mtime=0) as dst:
                shutil.copyfileobj(src, dst)
            with open(out) as f:
                valid[d] = [tuple(r) for r in list(csv.reader(f))[1:]]
            print(json.dumps({"d": d, "n_valid": full["n_valid"], "legacy": leg["n_valid"],
                              "time_s": full["time_total_s"]}))
    sets = {d: {(int(p), pi) for p, _, pi in rows} for d, rows in valid.items()}
    comparison["nested"] = {"d7_subset_d5": sets[7] <= sets[5], "d9_subset_d7": sets[9] <= sets[7]}

    def rev(x):
        s = Schedule.from_ids(x[0], [int(c) for c in x[1]]).reversed()
        return s.placement_id, "".join(map(str, s.pi))

    comparison["reversal_closed"] = {d: all(rev(x) in sets[d] for x in sets[d]) for d in sets}
    for d in (5, 7):
        L = _legacy_set(d)
        if L is None:
            continue
        ours = {int(li) for _, li, _ in valid[d] if li}
        comparison[f"legacy_d{d}"] = {"legacy": len(L), "ours_in_legacy714": len(ours),
                                      "only_ours": len(ours - L), "only_legacy": len(L - ours)}
    # D9: full DP (no early exit) on every D7-valid schedule, one check per distinct table
    sched = [(int(p), tuple(int(c) for c in pi)) for p, _, pi in valid[7]]
    w, info = cppcore.min_weights(9, sched, threads=a.threads)
    comparison["d9_on_d7_valid"] = {**info, "n_valid_d9": sum(x >= 9 for x in w),
                                    "agrees_with_full_sweep": {s for s, x in zip(sched, w) if x >= 9}
                                    == {(p, tuple(int(c) for c in pi)) for p, pi in sets[9]},
                                    "min_weight_histogram": {str(k): w.count(k) for k in sorted(set(w))}}
    (RESULTS / "comparison.json").write_text(json.dumps(comparison, indent=1))
    print(json.dumps(comparison))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
