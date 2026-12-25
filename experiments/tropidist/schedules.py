"""Smallest bad set of single schedules, from all fault columns, by tropidist's Rank DP.

    python schedules.py DISTANCE SET COUNT PROCESSES     SET: V5, V7, V9 (first COUNT after a fixed shuffle; 0 = all)
                                                         or S (COUNT random schedules)
Compares with the certified lists: valid iff minimum >= d."""
import collections
import json
import multiprocessing as mp
import random
import sys
import time

from common import certified, dp, physical_problem


def random_schedule(rng):
    while True:
        w = list("DDDDDDDD1122")
        rng.shuffle(w)
        w = "".join(w)
        if w.index("1") < w.index("2") and all("D" in w[w.index(c) + 1:w.rindex(c)] for c in "12"):
            return tuple(rng.sample(range(8), 8)), w


def run(job):
    d, (pi, pl) = job
    return dp(physical_problem(d, pi, pl))


if __name__ == "__main__":
    d, name, count, procs = int(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    rng = random.Random(488)
    if name == "S":
        todo = [random_schedule(rng) for _ in range(count)]
    else:
        todo = certified(int(name[1:]))
        rng.shuffle(todo)
        todo = todo[:count or None]
    valid = set(certified(min(d, 9)))                    # V_11 = V_9
    t0 = time.time()
    with mp.Pool(procs) as pool:
        w = pool.map(run, [(d, s) for s in todo], chunksize=50)
    wrong = [(s, x) for s, x in zip(todo, w) if (x >= d) != (s in valid)]
    print(json.dumps({"d": d, "set": name, "schedules": len(todo), "valid": sum(s in valid for s in todo),
                      "minimum": dict(sorted(collections.Counter(w).items())), "disagreements": len(wrong),
                      "examples": wrong[:3], "seconds": round(time.time() - t0, 1)}))
