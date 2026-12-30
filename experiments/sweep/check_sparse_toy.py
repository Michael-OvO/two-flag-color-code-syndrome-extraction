"""Extra tests of the unknown-support separator outside the code geometry.

The first three cases give each site a private check plus optional shared checks. All choices
on the site toggle its private check, so an independent oracle enumerates
two values on each occupied site and ignores the others.
"""
import itertools
import json
import random
from functools import reduce
from operator import or_, xor

from sparse_separator import WIDTH, Site, Solver, touch


def test(points, m, rng):
    n = len(points)
    sites = []
    for i, (x, y) in enumerate(points):
        key = 2 << i
        other = key ^ 1
        for j, (u, v) in enumerate(points):
            if i == j or max(abs(x - u), abs(y - v)) > WIDTH:
                continue
            edge = 2 << (n + min(i, j) * n + max(i, j))
            if rng.randrange(2):
                key ^= edge
            if rng.randrange(2):
                other ^= edge
        costs = {key: rng.randint(1, 3), other: rng.randint(1, 3)}
        sites.append(Site(x, y, costs, reduce(or_, costs)))
    target = reduce(xor, [rng.choice(list(s.choices)) for s in sites[:m]], 0)
    cap = 3 * m + 1
    exact = min(
        sum(s.choices[k] for s, k in zip(sites[:m], keys))
        for keys in itertools.product(*(s.choices for s in sites[:m]))
        if reduce(xor, keys, 0) == target
    )
    solver = Solver()
    answer = solver.minimum(sites, target, m, cap)
    if answer != exact:
        raise AssertionError((answer, exact))
    print(json.dumps(dict(n=n, m=m, optimum=answer, oracle=exact, **vars(solver))), flush=True)


def dense(sites, key, budget, cap):
    """Capacity-indexed 0/1 DP with one group per site."""
    bins = [{0: 0}] + [{} for _ in range(budget)]
    for site in sites:
        for n in range(budget, 0, -1):
            for a, c in bins[n - 1].items():
                for b, d in site.choices.items():
                    if c + d < cap:
                        bins[n][a ^ b] = min(c + d, bins[n].get(a ^ b, cap))
    return min(costs.get(key, cap) for costs in bins)


def random_checks(trials=1500):
    """Vary cap, occupancy, geometry, and key while retaining local checks."""
    rng = random.Random(931423)
    cuts = 0
    for t in range(trials):
        n = rng.randrange(5, 15)
        scale = rng.choice([1, 2, 6, 31]) if t % 6 == 0 else rng.choice([1, 4, 9])
        coords = rng.sample([(scale*i, scale*j) for i in range(5) for j in range(5)], n)
        adjacent = [[] for _ in coords]
        for i in range(rng.randrange(1, 11)):
            x, y = rng.choice(coords)
            near = [j for j, (a, b) in enumerate(coords) if max(abs(a-x), abs(b-y)) <= WIDTH//2]
            for j in rng.sample(near, rng.randrange(1, len(near)+1)):
                adjacent[j].append(i)
        sites = []
        for (x, y), ids in zip(coords, adjacent, strict=True):
            costs = {}
            for _ in range(rng.randrange(1, 4)):
                key = rng.randrange(2) + sum(2 << i for i in ids if rng.randrange(2))
                if key:
                    costs[key] = rng.randrange(1, 8)
            if costs:
                sites.append(Site(x, y, costs, reduce(or_, costs)))
        budget = rng.randrange(1, n+1) if t % 5 else n
        cap = rng.randrange(1, 14) if t % 4 else 20
        mask = touch(sites)
        goal = rng.randrange(1, mask+1) & mask if mask else 0
        solver = Solver()
        actual = solver.minimum(sites, goal, budget, cap)
        expected = dense(sites, goal, budget, cap)
        if actual != expected:
            raise AssertionError((t, actual, expected, sites, goal, budget, cap))
        cuts += solver.cuts
    print(json.dumps({"random_subproblems": trials, "cuts": cuts}))


if __name__ == "__main__":
    random_checks()
    rng = random.Random(123456)
    # Diameter > 4*WIDTH requires trials with nonzero expansions.
    test([(100 * i, 0) for i in range(6)] + [(210, 0), (320, 0)], 6, rng)
    # Non-pair branch and nested recursive calls with q=ceil(11/5)=3.
    test([(i % 4, i // 4) for i in range(11)], 11, rng)
    test([((i % 4) * 18, (i // 4) * 18) for i in range(12)], 11, rng)
