"""Independent checks for the weighted hybrid solver against the frontier and dense DP."""

from __future__ import annotations

import argparse
import csv
import json
import random
import subprocess

from check_separator import dense
from hybrid_weights import Hybrid
from sparse_separator import schedule_tables

CASES = ((34, "06723145"), (0, "01234567"), (33, "01234567"), (412, "56743012"))


def compare_schedules(engine, d):
    data = "".join(f"{pid},{pi}\n" for pid, pi in CASES)
    result = subprocess.run(
        [engine, "--distance", str(d), "--schedules", "/dev/stdin", "--threads", "1"],
        input=data,
        text=True,
        capture_output=True,
        check=True,
    )
    oracle = list(csv.DictReader(result.stdout.splitlines()))
    values = []
    for (pid, pi), row in zip(CASES, oracle, strict=True):
        tables = schedule_tables(d, pid, pi)
        solver = Hybrid(d, tables)
        actual = (pid, pi, solver.run())
        expected = (int(row["placement_id"]), row["pi"], int(row["min_weight"]))
        if actual != expected:
            raise AssertionError((d, actual, expected))
        values.append(actual[-1])
        if d == 7 and pid == 34 and (solver.run(limit=0) != expected[-1] or not solver.used_separator):
            raise AssertionError("forced separator restart")
    print(json.dumps({"d": d, "weights": values, "reference": "frontier"}), flush=True)


def compare_tables(rng, d, count):
    for t in range(count):
        tables = schedule_tables(d, 0, "01234567")
        for face in tables:
            costs = [0] + [10**35 for _ in range(255)]
            for e in rng.sample(range(1, 256), rng.randint(5, 150 if d == 5 else 25)):
                costs[e] = rng.randint(1, d)
            tables[face] = costs
        solver = Hybrid(d, tables)
        actual = solver.run(1 if t == 0 and d == 5 else None)
        expected = dense(d, tables)
        if actual != expected:
            raise AssertionError((d, t, actual, expected))
    print(json.dumps({"d": d, "per_block_cases": count, "reference": "dense"}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", default="twoflag/cpp/build/fast_sweep")
    args = parser.parse_args()
    for d in (5, 7, 9, 11, 13, 15):
        compare_schedules(args.engine, d)
    rng = random.Random(14523)
    compare_tables(rng, 5, 100)
    compare_tables(rng, 7, 25)


if __name__ == "__main__":
    main()
