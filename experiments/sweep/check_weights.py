"""Compare exact multiple-block weights, verdicts and direct witness propagation.

Run from the repository root with PYTHONPATH=. Provide a built kdp11.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import random
import subprocess
import tempfile
from collections import Counter
from pathlib import Path
from time import perf_counter

from twoflag import cppcore
from twoflag.linear_witness import find_witness
from twoflag.schedule import all_placements
from twoflag.sparse_check import verify

ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = [(0, "01234567"), (21, "03152476"), (264, "31254067"),
            (306, "51436720"), (34, "06723145"), (723, "24567103")]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def samples():
    rng = random.Random(20261230)
    rows = [(i, "".join(rng.sample("01234567", 8))) for i in range(954)]
    rows.extend(EXAMPLES)
    # Add stable and near-miss schedules, both rare in uniform samples.
    for d in [5, 7, 9]:
        with gzip.open(ROOT / f"twoflag/results/d{d}_valid.csv.gz", "rt") as f:
            next(f)
            for line in rng.sample(f.readlines(), 128):
                placement, _, order = line.strip().split(",")
                rows.append((int(placement), order))
    return rows


def oracle(binary, d, schedules, threads):
    """kdp11 has a separate data completion oracle and list format."""
    placements = all_placements()
    lines = [f"{placements[i]} {pi}" for i, pi in schedules]
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "input"
        path.write_text("\n".join(lines) + "\n")
        run = subprocess.run([binary, "--distance", str(d), "--threads", str(threads), "--list", path],
                             capture_output=True, text=True, check=True)
    require(json.loads(run.stderr.splitlines()[-1])["exact_minimum"], "oracle mode")
    result = []
    for line, output in zip(lines, run.stdout.splitlines(), strict=True):
        require(output.startswith(line+" "), "oracle changed row order")
        suffix = output[len(line)+1:].split()
        require(suffix == ["VALID"] or (len(suffix) == 2 and suffix[0] == "BAD"), "unexpected oracle verdict")
        result.append(d if suffix[0] == "VALID" else int(suffix[1]))
    return result


def check(binary, threads):
    rows = samples()
    placements = all_placements()
    for d in (5, 7, 9, 11):
        expected = oracle(binary, d, rows, threads)
        if d <= 9:
            require(cppcore.min_weights(d, rows, threads=threads, engine="reference")[0] == expected,
                    "kdp11 vs original DP")
        actual, info = cppcore.min_weights(d, rows, threads=threads, engine="frontier")
        require(actual == expected and info["exact_minimum"], "kdp11 vs frontier")
        single = cppcore.min_weights(d, rows, True, threads, engine="chain")[0]
        require(cppcore.min_weights(d, rows, True, threads, engine="frontier")[0] == single, "thresholds")
        replayed = 0
        for (i, pi), w, u in zip(rows, actual, single, strict=True):
            require(w <= u <= d and (w == d) == (u == d), "minimum vs verdict")
            witness = find_witness(d, placements[i], pi)
            require(u == (d if witness is None else witness.weight), "single-block price")
            if witness:
                verify(witness, placements[i], pi)
                replayed += 1
        print(json.dumps({"d": d, "rows": len(rows), "replayed": replayed, "weight_counts": Counter(actual),
                          "multiple_blocks_better": sum(w < u for w, u in zip(actual, single, strict=True)),
                          "weights_sha256": hashlib.sha256(bytes(actual)).hexdigest()}), flush=True)
    for d in (13, 17, 21, 31, 35, 51):
        actual, info = cppcore.min_weights(d, EXAMPLES, threads=1, engine="frontier")
        single = cppcore.min_weights(d, EXAMPLES, True, 1, engine="chain")[0]
        require(all(w <= u <= d and (w == d) == (u == d) for w, u in zip(actual, single, strict=True)), d)
        print(json.dumps({"d": d, "exact": actual, "best_single": single, "stats": info}), flush=True)
    for d, a, b in ((100001, 13171, 17189), (100001, 24138, 25137),
                    (100001, 20001, 29997), (1000001, 247021, 251227)):
        placement, order = placements[0], "01234567"
        w = find_witness(d, placement, order, block=(a, b))
        require(w is not None, "expected a bad set")
        start = perf_counter()
        peak = verify(w, placement, order)
        print(json.dumps({"d": d, "block": [a, b], "bad_set_weight": w.weight,
                          "peak_odd_checks": peak, "replay_s": perf_counter()-start}), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--threads", type=int, default=1)
    args = parser.parse_args()
    check(args.binary.resolve(), args.threads)
