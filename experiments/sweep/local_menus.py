"""Unique largest repeatable schedule menus on one block. See LOCAL_MENUS.md.

Python >= 3.10, standard library only. No certified lists or sweep code
are read. Slots 0..7 are in time order before the data relabelling.
"""

from collections import Counter
from functools import reduce
from itertools import combinations
from math import factorial
from operator import xor

FULL = 255
TRIPLES = [x for x in range(256) if x.bit_count() == 3]
FOURS = [x for x in range(128) if x.bit_count() == 4]  # one per complementary pair


def check(ok, detail):
    if not ok:
        raise AssertionError(detail)


def placements():
    """Choose four flag slots and the canonical label sequence."""
    for slots in combinations(range(12), 4):
        for labels in ("1122", "1212", "1221"):
            p = ["D"] * 12
            for slot, label in zip(slots, labels, strict=True):
                p[slot] = label
            word = "".join(p)
            if all("D" in word[word.index(k):word.rindex(k)] for k in "12"):
                yield word


def cheap_masks(word):
    """Enumerate the 14 columns in all subsets of size at most three."""
    columns = [256, 512]  # individual flag readout flips
    suffix = 0
    slot = 8
    for label in reversed(word):
        if label == "D":
            slot -= 1
            suffix ^= 1 << slot
        else:
            suffix ^= int(label) << 8
        columns.append(suffix)
    costs = {0: 0}
    for weight in (1, 2, 3):
        for group in combinations(columns, weight):
            m = reduce(xor, group)
            if m >= 256:
                continue  # at least one nonzero flag
            if m.bit_count() > 4:
                m ^= FULL
            costs.setdefault(m, weight)
    return costs


def graph(costs):
    """Clean triples and their induced Johnson graph."""
    bad = set()
    for y in FOURS:
        for m, w in costs.items():
            dist = (m ^ y).bit_count()
            if w + min(dist, 8 - dist) < 4:
                bad.add(y)
                break
    vertices = [b for b in TRIPLES if all(b & y not in (0, b) for y in bad)]
    edges = [(a, b) for a, b in combinations(vertices, 2) if (a & b).bit_count() == 2]
    return vertices, edges


def main():
    words = list(placements())
    check(len(words) == len(set(words)) == 954, "placements")
    classes = Counter()
    hits = exclusions = 0
    for word in words:
        costs = cheap_masks(word)
        vertices, edges = graph(costs)
        if not vertices:
            continue
        one = {t for t in TRIPLES if costs.get(t) == 1}
        two = {t for t in TRIPLES if costs.get(t) == 2}
        classes[len(one), len(two), len(vertices), len(edges)] += 1
        for b in vertices:
            weak = {t for t in TRIPLES if (t & b).bit_count() == 1}
            check(one | two <= weak, (word, b, "strong triple"))
            if not one:
                hits += len(two)
                # The two triples must have the same point of b and
                # disjoint pairs outside b. Count each forbidden t once.
                exclusions += sum(
                    any(t & u == t & b for u in two) for t in weak
                )
        for a, b in edges:
            # Every one-fault triple consists of the two exchanged labels
            # and one point outside a union b. Such a triple is isolated.
            for t in one:
                check(t & (a | b) == a ^ b, (word, a, b, t))
    print("cost1 cost2 vertices edges placements")
    for stats, count in sorted(classes.items()):
        print(*stats, count)
    print("empty graphs", len(words) - sum(classes.values()))

    boundary_factor = factorial(3) * factorial(5)
    interior_factor = factorial(4) * factorial(2) ** 2
    boundary = sum(v * n for (_, _, v, _), n in classes.items()) * boundary_factor
    interior = sum(e * n for (_, _, _, e), n in classes.items()) * interior_factor
    safe = sum(v * n for (i, _, v, _), n in classes.items() if not i) * boundary_factor
    weak_count = 30
    neighbour, r = divmod(hits * boundary_factor, weak_count)
    loss, s = divmod(exclusions * boundary_factor, weak_count)
    check(r == s == 0 and loss >= neighbour > boundary - safe, "strict optimum")
    print("boundary", boundary, "no unit triples", safe, "others", boundary - safe)
    print("one neighbour", neighbour, "all neighbours", loss)
    print("interior", interior)
    check((boundary, safe, neighbour, loss, interior) ==
          (794880, 760320, 91584, 249408, 96768), "recorded totals")


if __name__ == "__main__":
    main()
