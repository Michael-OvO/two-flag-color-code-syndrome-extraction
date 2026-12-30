"""Small independent checks of the sparse geometric recurrence."""
from __future__ import annotations

import json
import random

import numpy as np
from sparse_separator import Solver, schedule_tables

from twoflag import family
from twoflag.codes import get_code
from twoflag.schedule import Schedule
from twoflag.tables import block_keys, fixed_cost_table
from twoflag.verify import Verifier


def dense(d, tables):
    """Original literal code and fixed-part table with independent local costs."""
    code = get_code(d)
    names = {qs: name for name, qs in family.build(d).faces.items()}
    current = fixed_cost_table(code, d).astype(int)
    idx = np.arange(len(current))
    for row in code.weight8:
        next_cost = current.copy()
        costs = tables[names[code.checks[row]]]
        for key, cost in zip(block_keys(code, row), costs, strict=True):
            if cost < d:
                np.minimum(next_cost, current[idx ^ int(key)] + cost, out=next_cost)
        current = next_cost
    return int(current[1])


def check(d, tables, name, raw=False, expected=None):
    oracle = dense(d, tables) if expected is None else expected
    solver = Solver()
    actual = solver.run(d, tables, prune=not raw)
    if actual != oracle:
        raise AssertionError((d, name, actual, oracle))
    print(json.dumps(dict(d=d, case=name, raw=raw, optimum=actual, reference=oracle, **vars(solver))), flush=True)


def main():
    rng = random.Random(20261230)
    for d in (5, 7):
        reference = Verifier.for_distance(d)
        for pid, pi in ((34, "06723145"), (0, "01234567"), (33, "01234567"), (412, "56743012")):
            schedule = Schedule.from_ids(pid, tuple(map(int, pi)))
            check(d, schedule_tables(d, pid, pi), f"{pid}/{pi}", expected=reference.min_bad_weight(schedule))

        tables = {}
        for face in family.build(d).faces:
            if face[0] != "oct":
                continue
            costs = [0] + [10**30 + rng.randrange(1000) for _ in range(255)]
            for e in rng.sample(range(1, 256), 255 if d == 5 else 5):
                costs[e] = rng.randrange(1, d)
            tables[face] = costs
        for raw in (False, True):
            check(d, tables, "per-block positive costs", raw=raw)


if __name__ == "__main__":
    main()
