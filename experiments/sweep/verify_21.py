"""Standalone lower-bound certificate, stdlib only.

Usage: python3 verify_21.py common_witnesses.tsv
Each of the 21 schedules must fail exactly its nominated test, for each
of the three octagon thresholds, over all 4096 switch sets on 12 events.
"""

import csv
import sys
from itertools import combinations, pairwise, permutations
from pathlib import Path


def verify(path):
    # Each shape Y has size four, so 2|Y intersect E| - |E| = 4 - |Y xor E|.
    full = set(range(8))
    y0 = [set(q) for q in combinations((0, 1, 2, 4, 6), 4)]
    y1 = y0 + [{7 if x == 6 else x for x in y} for y in y0]
    y2 = [{x ^ 1 for x in y} for y in y0]
    y3 = [{x ^ 1 for x in y} for y in y1]
    types = {5: y0, 7: y1 + y2, 9: y1 + y3}
    thresholds = {
        d: [
            4 - min((e ^ sum(1 << i for i in z)).bit_count() for y in ys for z in (y, full - y))
            for e in range(256)
        ]
        for d, ys in types.items()
    }
    tests = [
        q
        for n in (1, 2, 3)
        for q in combinations(range(2, 11), n)
        if all(j - i >= 3 for i, j in pairwise(q))
    ]
    proposed = {q for q in tests if (sum(q) - len(q)) % 2}
    if len(tests) != 40 or len(proposed) != 21:
        raise ValueError("incorrect test family")
    orders = ["".join(p) for p in permutations("01234567")]
    spaces = []
    for pos in combinations(range(12), 4):
        for labels in ("1122", "1212", "1221"):
            marked = dict(zip(pos, labels))
            s = "".join(marked.get(i, "D") for i in range(12))
            if all("D" in s[s.index(c) : s.rindex(c)] for c in "12"):
                spaces.append(s)
    spaces.sort()
    if len(spaces) != 954:
        raise ValueError("incorrect placement count")
    seen = set()
    with Path(path).open() as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            p, pi = row["placement"], row["pi"]
            target = tuple(map(int, row["positions"].split("-")))
            if (
                p != spaces[int(row["placement_id"])]
                or pi != orders[int(row["rank"])]
                or tests[int(row["bit"])] != target
                or target in seen
            ):
                raise ValueError(f"invalid witness {row}")
            seen.add(target)
            wanted = sum(1 << i for i in target)
            hits = {d: [] for d in thresholds}
            for mask in range(1 << 12):
                # Direct scan with an ancilla bit toggled before each event.
                data = iter(map(int, pi))
                state = e = flags = 0
                for i, c in enumerate(p):
                    state ^= (mask >> i) & 1
                    if c == "D":
                        e |= state << next(data)
                    elif state:
                        flags ^= 1 << (int(c) - 1)
                cost = mask.bit_count() + flags.bit_count()
                for d, t in thresholds.items():
                    if t[e] > cost:
                        hits[d].append(mask)
            if any(v != [wanted] for v in hits.values()):
                raise ValueError(f"non-isolated witness {row}, {hits}")
    if seen != proposed:
        raise ValueError(f"incorrect coverage {seen ^ proposed}")
    print("21 common witnesses x 3 threshold tables x 4096 toggle sets verified")


if __name__ == "__main__":
    verify(sys.argv[1])
