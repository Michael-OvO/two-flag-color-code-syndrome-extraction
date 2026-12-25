"""All 954 x 8! schedules at one distance, one by one, by tropidist's Rank DP.

    python sweep.py DISTANCE PROCESSES OUT.jsonl [FIRST LAST]     placements FIRST..LAST-1 (default all 954)

One line per placement: number of schedules for every minimum weight, and the valid data orders compared with the
certified list.  The last line is the total."""
import collections
import itertools
import json
import multiprocessing as mp
import sys
import time

from common import certified, dp, physical_problem

ORDERS = list(itertools.permutations(range(8)))


def placements():
    out = []
    for ones in itertools.combinations(range(12), 2):
        for twos in itertools.combinations(sorted(set(range(12)) - set(ones)), 2):
            w = ["D"] * 12
            for i in ones:
                w[i] = "1"
            for i in twos:
                w[i] = "2"
            if ones[0] < twos[0] and all("D" in w[a + 1:b] for a, b in (ones, twos)):
                out.append("".join(w))
    return out


def init(d_):
    global D, VALID
    D = d_
    VALID = collections.defaultdict(set)
    for pi, pl in certified(min(d_, 9)):                 # V_11 = V_9
        VALID[pl].add(pi)


def run(job):
    pl, part = job
    hist, wrong, valid = collections.Counter(), [], 0
    for pi in ORDERS[part * 5040:(part + 1) * 5040]:
        w = dp(physical_problem(D, pi, pl))
        hist[w] += 1
        valid += w >= D
        if (w >= D) != (pi in VALID[pl]):
            wrong.append(("".join(map(str, pi)), w))
    return pl, hist, valid, wrong


if __name__ == "__main__":
    d, procs, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    every = placements()
    assert len(every) == 954 and {pl for _, pl in certified(min(d, 9))} <= set(every)
    first, last = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (0, 954)
    chosen = every[first:last]
    t0, total, n_valid, n_wrong = time.time(), collections.Counter(), 0, 0
    by_placement = {pl: [collections.Counter(), 0, []] for pl in chosen}
    with mp.Pool(procs, init, (d,)) as pool:
        for pl, hist, valid, wrong in pool.imap_unordered(run, [(pl, k) for pl in chosen for k in range(8)]):
            r = by_placement[pl]
            r[0] += hist
            r[1] += valid
            r[2] += wrong
    with open(out, "w") as f:
        for pl, (hist, valid, wrong) in by_placement.items():
            assert sum(hist.values()) == 40320
            total += hist
            n_valid += valid
            n_wrong += len(wrong)
            f.write(json.dumps({"placement": pl, "minimum": dict(sorted(hist.items())), "valid": valid,
                                "disagreements": wrong}) + "\n")
        last_line = {"d": d, "placements": len(chosen), "schedules": sum(total.values()),
                     "minimum": dict(sorted(total.items())), "valid": n_valid, "disagreements": n_wrong,
                     "processes": procs, "seconds": round(time.time() - t0, 1)}
        f.write(json.dumps(last_line) + "\n")
    print(json.dumps(last_line))
