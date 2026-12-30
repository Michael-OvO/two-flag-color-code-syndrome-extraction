"""Exact optimum for positive local tables by a sparse geometric separator.

See SPARSE_SEPARATOR.md. This is a proof-of-concept algorithm. Distances
5 through 9 are practical examples. Use positive integer costs for masks 1..255.
"""
from __future__ import annotations

import argparse
import itertools
import json
from dataclasses import dataclass
from functools import reduce
from operator import or_

from twoflag import family

WIDTH = 20


@dataclass
class Site:
    x: int
    y: int
    choices: dict[int, int]  # key (syndrome << 1 | parity) -> cost
    touch: int


def sites_for(d, tables, prune=True):
    """One table per ('oct', a, b) in the order of family.build(d).faces."""
    patch = family.build(d)
    if set(tables) != {face for face in patch.faces if face[0] == "oct"}:
        raise ValueError("supply one local table per octagon")
    unit = [1] * patch.n
    for row, support in enumerate(patch.faces.values(), 1):
        for q in support:
            unit[q] |= 1 << row
    sites = [Site(x, y, {key: 1}, key) for (x, y), key in zip(patch.xy, unit)]
    for name, costs in tables.items():
        if len(costs) != 256 or costs[0] != 0 or any(not isinstance(x, int) or x < 1 for x in costs[1:]):
            raise ValueError("expected zero at pattern 0 and 255 positive integer tolls")
        support = patch.faces[name]
        keys = [0] * 256
        choices = {}
        for e in range(1, 256):
            keys[e] = keys[e & (e - 1)] ^ unit[support[(e & -e).bit_length() - 1]]
            # A cheaper pattern plus ordinary data flips can replace this
            # pattern in the original problem. Do this only once at the root.
            if prune and any(costs[a] < costs[e] and costs[a] + (a ^ e).bit_count() <= costs[e]
                             for a in range(256)):
                continue
            if keys[e] and costs[e] < d:
                choices[keys[e]] = min(costs[e], choices.get(keys[e], d))
        if keys[-1]:
            raise AssertionError("octagon key")
        if choices:
            sites.append(Site(-10 * name[1], -10 * name[2], choices, reduce(or_, choices)))
    return sites


def expansions(sites, q, diameter, x, y, size, pair=None):
    # The original square must be tight in at least one dimension and
    # anchored at the two minima. Only test t at membership changes.
    # Between changes the earliest t has the largest occupancy budget.
    end = 0 if diameter <= 4 * WIDTH else (size - 1) // 2
    events = {0}
    touches_x = touches_y = touches_far = False
    n = 0
    for s in sites:
        dist = max(x - s.x, s.x - x - size, y - s.y, s.y - y - size)
        if dist <= 0:
            n += 1
            touches_x |= s.x == x
            touches_y |= s.y == y
            touches_far |= s.x == x + size or s.y == y + size
        elif end:
            if dist <= end:
                events.add(dist)
            if 0 < dist - WIDTH <= end:
                events.add(dist - WIDTH)
    if n >= q and touches_x and touches_y and touches_far:
        for t in sorted(events):
            yield sites, x - t, y - t, size + 2 * t, pair


def squares(sites, q):
    """Generate all necessary squares without knowing the selected sites."""
    xs = sorted({s.x for s in sites})
    ys = sorted({s.y for s in sites})
    diameter = max(xs[-1] - xs[0], ys[-1] - ys[0])
    if q == 2:
        # Enumerate the closest pair anchoring a minimum enclosing square.
        for a, b in itertools.combinations(sites, 2):
            size = max(abs(a.x - b.x), abs(a.y - b.y))
            # No selected site can be closer to either endpoint than
            # the closest-pair distance. Restrict this trial accordingly.
            reduced = [v for v in sites if v is a or v is b or
                       (max(abs(v.x - a.x), abs(v.y - a.y)) >= size and
                        max(abs(v.x - b.x), abs(v.y - b.y)) >= size)]
            if diameter <= 4 * WIDTH:
                yield reduced, min(a.x, b.x), min(a.y, b.y), size, (a, b)
            else:
                yield from expansions(reduced, q, diameter, min(a.x, b.x), min(a.y, b.y), size, (a, b))
        return
    sides = sorted({b - a for coords in (xs, ys) for a, b in itertools.combinations(coords, 2)})
    for x in xs:
        for y in ys:
            for side in sides:
                yield from expansions(sites, q, diameter, x, y, side)


def cut(sites, x, y, size):
    inside, ring, outside = [], [], []
    for s in sites:
        offset = max(x - s.x, s.x - x - size, y - s.y, s.y - y - size)
        group = inside if offset <= 0 else ring if offset <= WIDTH else outside
        group.append(s)
    # The actual neighbours form a subset of the geometric ring.
    # Uncoupled sites may join the outside without spoiling balance.
    support = touch(inside) & ~1
    outside.extend(s for s in ring if not (s.touch & support))
    ring = [s for s in ring if s.touch & support]
    return inside, ring, outside


def touch(sites):
    return reduce(or_, (s.touch for s in sites), 0)


class Solver:
    def __init__(self):
        self.cuts = 0
        self.assignments = 0
        self.compositions = 0

    def leaf(self, sites, key, m, best):
        if not key:
            return 0
        if m < 1 or best <= 1:
            return best
        for s in sites:
            best = min(best, s.choices.get(key, best))
        if m == 1 or best <= 2:
            return best
        pivot = (key & ~1) or 1
        pivot &= -pivot
        for i, s in enumerate(sites):
            if s.touch & pivot:
                for delta, c in s.choices.items():
                    if delta & pivot and c + 1 < best:
                        v = self.leaf(sites[:i] + sites[i + 1:], key ^ delta, m - 1, best - c)
                        best = min(best, c + v)
        return best

    def minimum(self, sites, key, m, best):
        """Minimum over at most m occupied sites, capped at best."""
        if not key:
            return 0
        m = min(m, best - 1, len(sites))
        if m <= 4:
            return self.leaf(sites, key, m, best)
        q = max(2, (m + 4) // 5)
        best = self.minimum(sites, key, q - 1, best)
        if best <= q:
            return best
        for candidates, x, y, side, pair in squares(sites, q):
            if pair:
                # Commit the two selected sites and both their values.
                # They already contribute two units of inner occupancy.
                a, b = pair
                rest = [site for site in candidates if site is not a and site is not b]
                inner, belt, outer = cut(rest, x, y, side)
                for da, ca in a.choices.items():
                    for db, cb in b.choices.items():
                        cost = ca + cb
                        # A pair with zero total key could be dropped
                        # to make a strictly cheaper solution.
                        if cost >= best or da == db:
                            continue
                        target = key ^ da ^ db
                        if not inner:
                            # All ring sites moved outside and q=2 means
                            # there are at most eight remaining choices.
                            value = self.leaf(outer, target, m - 2, best - cost)
                        else:
                            value = self.trial(inner, belt, outer, side, target, q, m, best - cost, forced=2)
                        best = min(best, cost + value)
                if best <= q:
                    break
                continue
            inner, belt, outer = cut(candidates, x, y, side)
            if len(inner) < q:
                continue
            best = self.trial(inner, belt, outer, side, key, q, m, best)
            if best <= q:
                break
        return best

    def trial(self, inner, belt, outer, side, key, q, m, best, forced=0):
        # forced counts sites in the inner budget already paid for.
        self.cuts += 1
        a = touch(inner) & ~1
        b = touch(outer) & ~1
        if a & b:
            raise AssertionError("a real check crosses the separator")
        limit = min(m - q, len(belt), (4 * WIDTH * m) // side)
        child_cap = (4 * m) // 5
        # Last possible changes to otherwise inaccessible syndrome bits.
        suffix = [a | b | 1] * (len(belt) + 1)
        for i in reversed(range(len(belt))):
            suffix[i] = suffix[i + 1] | belt[i].touch

        def enumerate_ring(visit, start, used, residual, cost):
            nonlocal best
            if cost + q - forced >= best or residual & ~suffix[start]:
                return
            self.assignments += 1
            if not residual & ~(a | b | 1):
                for n in range(max(q, m - used - child_cap), min(child_cap, m - used) + 1):
                    for p in (0, 1):
                        self.compositions += 1
                        k = (residual & a) | p
                        v = self.minimum(inner, k, n - forced, best - cost)
                        if v + cost < best:
                            w = self.minimum(outer, residual ^ k, m - used - n, best - cost - v)
                            best = min(best, cost + v + w)
            if used < limit:
                for i in range(start, len(belt)):
                    if residual & ~suffix[i]:
                        break
                    for delta, toll in belt[i].choices.items():
                        if cost + toll + q - forced < best:
                            visit(visit, i + 1, used + 1, residual ^ delta, cost + toll)

        enumerate_ring(enumerate_ring, 0, 0, key, 0)
        return best

    def run(self, d, tables, prune=True):
        sites = sites_for(d, tables, prune)
        return self.minimum(sites, 1, d - 1, d)


def schedule_tables(d, placement_id, pi):
    from twoflag.schedule import Schedule, all_placements
    from twoflag.tables import KAPPA_UNCAPPED, schedule_kappa

    if not 0 <= placement_id < len(all_placements()):
        raise ValueError("unknown placement id")
    schedule = Schedule.from_ids(placement_id, tuple(map(int, pi)))
    t = schedule_kappa(schedule, KAPPA_UNCAPPED).tolist()
    return {f: t for f in family.build(d).faces if f[0] == "oct"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("d", type=int)
    parser.add_argument("placement_id", type=int)
    parser.add_argument("pi")
    parser.add_argument("--raw", action="store_true")
    args = parser.parse_args()
    tables = schedule_tables(args.d, args.placement_id, args.pi)
    solver = Solver()
    value = solver.run(args.d, tables, not args.raw)
    print(json.dumps(dict(distance=args.d, optimum=value, **vars(solver))))
