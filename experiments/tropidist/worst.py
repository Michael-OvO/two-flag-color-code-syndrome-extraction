"""V_9 is contained in V_d: minimum for the worst octagon prices over V_9, by tropidist's Rank DP.

    python worst.py run D [D ...]        minimum for each distance; d means that all of V_9 is valid at D
    python worst.py example D [D ...]    the schedule of Eq. (1), from all of its fault columns
    python worst.py control D [D ...]    prices lowered by one, one (octagon, pattern) at a time; prices over V_7
"""
import collections
import hashlib
import json
import sys
import time

from common import build, certified, dp, physical_problem, plan_of, worst_problem, worst_table

EXAMPLE = ((0, 6, 7, 2, 3, 1, 4, 5), "12DDD1DDDD2D")


def report(kind, d, p, **more):
    plan = plan_of(p)
    digest = hashlib.sha256(repr((p.nrows, p.h, p.l)).encode()).hexdigest()
    head = {"kind": kind, "d": d, "columns": p.ncols, "rows": p.nrows, "table_bits": plan.peak_bits,
            "input_sha256": digest, **more}
    t0 = time.time()
    print(json.dumps({**head, "minimum": dp(p), "seconds": round(time.time() - t0, 1)}), flush=True)


if __name__ == "__main__":
    mode, ds = sys.argv[1], [int(x) for x in sys.argv[2:]]
    table = worst_table(certified(9))
    for d in ds:
        if mode == "run":
            report("worst", d, worst_problem(d, table))
        elif mode == "example":
            assert EXAMPLE in certified(9)
            report("example", d, physical_problem(d, *EXAMPLE))
        else:
            report("worst over V_7", d, worst_problem(d, worst_table(certified(7))))
            hist = collections.defaultdict(collections.Counter)
            for b in range(len(build(d)["blocks"])):
                for E in range(1, 128):
                    price = min(table[E], table[255 - E])
                    if 2 <= price:
                        hist[b][dp(worst_problem(d, table, lower=(b, E)))] += 1
            print(json.dumps({"kind": "control", "d": d, "minimum_by_octagon": {b: dict(h) for b, h in hist.items()}}),
                  flush=True)
