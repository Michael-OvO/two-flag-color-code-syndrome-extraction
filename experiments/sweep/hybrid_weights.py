"""Exact weighted XOR search with a sparse-separator fallback.

See HYBRID_WEIGHTS.md. Each octagon can have its own positive toll table.
The command line uses the same schedule on every octagon.
"""

from __future__ import annotations

import argparse
import json
import time
from collections import defaultdict
from math import isqrt

from sparse_separator import Solver, schedule_tables, sites_for

from twoflag import family


def bits(v):
    while v:
        k = (v & -v).bit_length() - 1
        yield k
        v &= v - 1


class BudgetExhausted(Exception):
    pass


class Hybrid:
    def __init__(self, d, tables):
        patch = family.build(d)
        self.d = d
        self.visits = 0
        # An octagon has zero key. Either representative, or its lighter
        # realization by data flips, can replace a more costly pattern.
        simplified = {}
        for name, t in tables.items():
            if len(t) != 256 or t[0] or any(not isinstance(x, int) or x < 1 for x in t[1:]):
                raise ValueError("expected zero at pattern 0 and 255 positive integer tolls")
            q = [min(t[e], t[255 ^ e]) for e in range(256)]
            simplified[name] = [0] + [
                c if c < min(e.bit_count(), 8 - e.bit_count()) else d for e, c in enumerate(q[1:], 1)
            ]
        self.sites = sites_for(d, simplified)
        self.goal = 7
        self.best = d
        self.pruned = 0
        self.used_separator = False
        # Keep the real syndrome. Add three copies of parity, each XORed
        # with all checks of one color. The goal is unchanged up to this
        # injective linear transformation.
        colors = []
        for i, face in enumerate(patch.faces):
            if face[0] == "sq":
                c = 2
            elif face[0] in ("right", "top"):
                c = (1 + face[1]) % 2
            else:
                c = (face[1] + face[2]) % 2
            colors.append((1 << (i + 3)) | (1 << c))

        def lift(key):
            v = 7 * (key & 1)
            for f in bits(key >> 1):
                v ^= colors[f]
            return v

        self.events = []
        for i, s in enumerate(self.sites):
            owner = -1 if i < patch.n else i
            for k, w in s.choices.items():
                self.events.append((w, owner, lift(k)))
        # Lowest set bit in an event mask now gives a cheapest event.
        self.events.sort()
        n = self.n = len(self.events)
        self.available = (1 << n) - 1
        self.toggle = [0] * (len(colors) + 3)
        self.joint = [0] * (len(colors) + 3)
        self.compatible = [self.available ^ (1 << i) for i in range(n)]
        self.one = defaultdict(int)
        self.unit = 0
        blocks = defaultdict(int)
        singles = defaultdict(list)
        pairs = defaultdict(list)
        for i, (w, owner, z) in enumerate(self.events):
            self.one[z] |= 1 << i
            if w == 1:
                self.unit |= 1 << i
            if owner >= 0:
                blocks[owner] |= 1 << i
            singles[z].append((w, i))
            for f in bits(z):
                self.toggle[f] |= 1 << i
                self.joint[f] |= z

        # Restrict pair preprocessing to events on one block or within
        # two real-check incidences of one another. Distant pairs remain
        # available in the search.
        nearby = []
        for i, (w, owner, z) in enumerate(self.events):
            local = blocks[owner]
            for k in bits(z & ~7):
                for f in bits(self.joint[k] & ~7):
                    local |= self.toggle[f]
            nearby.append(local & ((1 << i) - 1))
            for j in bits(nearby[-1]):
                v, other, y = self.events[j]
                r = w + v
                key = y ^ z
                # Prefer a cheaper replacement, then fewer events, then an
                # earlier pair. A replacement may not consume a new block.
                conflict = owner == other >= 0 or not key
                owners = (-1, owner, other)
                if not conflict:
                    conflict = any(
                        cost <= r and self.events[a][1] in owners for cost, a in singles.get(key, ())
                    )
                if not conflict:
                    conflict = any(
                        cost <= r and self.events[a][1] in owners and self.events[b][1] in owners
                        for cost, a, b in pairs.get(key, ())
                    )
                if conflict:
                    self.compatible[i] &= ~(1 << j)
                    self.compatible[j] &= ~(1 << i)
                else:
                    pairs[key].append((r, i, j))

        for i, (w, owner, z) in enumerate(self.events):
            if w >= 2 and any(
                r < w and self.events[a][1] in (-1, owner) and self.events[b][1] in (-1, owner)
                for r, a, b in pairs.get(z, ())
            ):
                self.available &= ~(1 << i)

        # An assumed singleton or pair must leave at least one compatible
        # event for every residual bit. Iterate deletions to a fixed point.
        while True:
            last = self.pruned
            for i in bits(self.available):
                remaining = self.available & self.compatible[i]
                delta = self.goal ^ self.events[i][2]
                if any(not (self.toggle[k] & remaining) for k in bits(delta)):
                    self.available &= ~(1 << i)
                    self.pruned += 1
                    continue
                for j in bits(remaining & nearby[i]):
                    left = remaining & self.compatible[j]
                    if any(not (self.toggle[k] & left) for k in bits(delta ^ self.events[j][2])):
                        self.compatible[i] &= ~(1 << j)
                        self.compatible[j] &= ~(1 << i)
                        self.pruned += 1
            if self.pruned == last:
                break

    def visit(self, key, free, paid):
        if self.visits >= self.limit:
            raise BudgetExhausted
        self.visits += 1
        if not key:
            self.best = min(self.best, paid)
            return
        possible = self.one.get(key, 0) & free
        if possible:
            self.best = min(self.best, paid + self.events[(possible & -possible).bit_length() - 1][0])
        if self.best <= paid + 2:
            return
        # A further strict improvement can only use two unit events.
        # They need not form one of the preprocessed local pairs.
        if self.best == paid + 3:
            first = next(bits((key & ~7) or key))
            free &= self.unit
            for i in bits(self.toggle[first] & free):
                if self.one.get(key ^ self.events[i][2], 0) & free & self.compatible[i]:
                    self.best = paid + 2
                    break
            return
        # Greedily pack bits with disjoint incident events and charge
        # their individual minima. Branch at the most constrained bit.
        pending = key
        lower = paid
        fewest = self.n + 1
        for f in bits(key):
            options = self.toggle[f] & free
            if not options:
                return
            if (pending >> f) & 1:
                lower += self.events[(options & -options).bit_length() - 1][0]
                if lower >= self.best:
                    return
                pending &= ~self.joint[f]
            if options.bit_count() < fewest:
                candidates = options
                fewest = options.bit_count()
        for i in bits(candidates):
            w, _, z = self.events[i]
            if paid + w + 1 >= self.best:
                break
            free &= ~(1 << i)
            self.visit(key ^ z, free & self.compatible[i], paid + w)

    def run(self, limit=None):
        """Return the exact optimum. Lower the node limit to exercise the fallback."""
        budget = self.d**4 * (1 << (isqrt(self.d) + 6))
        self.limit = budget if limit is None else min(limit, budget)
        if self.limit < 0:
            raise ValueError("expected a nonnegative node limit")
        self.visits = 0
        self.best = self.d
        self.used_separator = False
        try:
            self.visit(self.goal, self.available, 0)
        except BudgetExhausted:
            # Restart at the original target. Only the feasible upper
            # bound carries over from the incomplete search.
            self.used_separator = True
            self.best = Solver().minimum(self.sites, 1, self.best - 1, self.best)
        return self.best


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("d", type=int)
    parser.add_argument("placement_id", type=int)
    parser.add_argument("pi")
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    tables = schedule_tables(args.d, args.placement_id, args.pi)
    start = time.perf_counter()
    solver = Hybrid(args.d, tables)
    optimum = solver.run(args.limit)
    print(
        json.dumps(
            {
                "distance": args.d,
                "optimum": optimum,
                "events": solver.n,
                "visits": solver.visits,
                "separator": solver.used_separator,
                "seconds": time.perf_counter() - start,
            }
        )
    )


if __name__ == "__main__":
    main()
