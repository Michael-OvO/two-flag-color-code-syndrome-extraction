"""Audit direct DD reconstruction against all canonical C++ frontier snapshots.

The geometric Plan and the list of active targets are reconstructed from
twoflag.family. The test independently compares the active order and full canonical nodes.
Pass the snapshot executable as argument one. Ensure both
the project and the folder containing partial_query.py are on PYTHONPATH.
The check compares entire DD functions symbolically, including infeasible
assignments, by sharing the exact interning table with the imported diagram.
"""

from collections import defaultdict
from pathlib import Path
from subprocess import check_output
from sys import argv
from time import perf_counter

from check_strip import must, uv
from direct_dd import stream
from partial_query import order_key

from twoflag.family import build


def planner(d):
    """Reconstruct all touched faces independently in the C++ Plan order."""
    g = build(d)
    coord = [(x - y, x + y) for x, y in g.xy]
    qs = sorted(range(g.n), key=coord.__getitem__)
    rank = {q: i for i, q in enumerate(qs)}
    blocks = {}
    touches = [set() for _ in qs]
    for f, qs_f in g.faces.items():
        for q in qs_f:
            touches[q].add(f)
        if len(qs_f) == 8:
            q = sorted(qs_f, key=rank.__getitem__)[3]
            must(q not in blocks, "block tie")
            blocks[q] = f
    items = []
    for q in reversed(qs):
        if q in blocks:
            f = blocks[q]
            _, u, v = uv(f)
            items.append(((10 * u, 10 * v), set().union(*(touches[z] for z in g.faces[f]))))
        a, b = coord[q]
        items.append(((a, -b), touches[q]))
    keys = [order_key(p) for p, _ in items]
    must(keys == sorted(set(keys)), "nonmonotone order")
    final = {f: i for i, (_, t) in enumerate(items) for f in t}

    def centroid(f):
        u = sum(coord[q][0] for q in g.faces[f]) * (8 // len(g.faces[f]))
        v = sum(-coord[q][1] for q in g.faces[f]) * (8 // len(g.faces[f]))
        return u, v

    cm = {f: centroid(f) for f in g.faces}
    active = set()
    for i, (p, fs) in enumerate(items):
        active.update(fs)
        active.difference_update(f for f in fs if final[f] == i)
        seq = sorted(active, key=lambda f: (cm[f][1], cm[f][0]), reverse=True)
        yield p, tuple(cm[f] for f in seq), [uv(f)[1:] for f in seq]


def check(d, m):
    """Check each boundary and report assignment count, peak width and peak size."""
    since = perf_counter()
    L = (d - 3) // 2
    mode = ["minimal", "sub", "all"][m]
    dump = check_output([str(Path(argv[1]).resolve()), str(d), str(m)], text=True).splitlines()
    peak = 0
    total = 0
    max_width = 0
    for i, (entry, line, (point, dd)) in enumerate(zip(planner(d), dump, stream(L, mode), strict=True)):
        pos, centroids, seq = entry
        rid, cost, count, *nums = map(int, line.split())
        must(
            centroids == tuple(zip(nums[4 * count :: 2], nums[4 * count + 1 :: 2])),
            ("centroids", d, m, i, pos),
        )
        intern = {}
        height = {0: 0, 1: 0}
        by_h = defaultdict(int)
        for j in range(count):
            a, b, c, e = nums[4 * j : 4 * j + 4]
            h = 1 + max(height[a], height[c])
            must((not a or not c or height[a] == height[c]) and max(a, c) < j + 2, "invalid level")
            height[j + 2] = h
            by_h[h] += 1
            intern[((a, b), (c, e))] = j + 2
        must(height[rid] == len(seq) + 1 and len(intern) == count, "non-canonical")
        max_width = max(max_width, *by_h.values())
        must(pos == point and dd.variables == ("p", *seq), ("target mismatch", d, m, i, pos))
        must(len(dd.nodes) == count + 2 and dd.width == max(by_h.values()), ("size mismatch", d, m, i, pos))
        ids = [0, 1]
        for children in dd.nodes[2:]:
            key = tuple((ids[t], n) for t, n in children)
            must(key in intern, ("node mismatch", d, m, i, pos, key))
            ids.append(intern[key])
        root = (ids[dd.root[0]], dd.root[1])
        peak = max(peak, len(dd.nodes) - 2)
        must(root == (rid, cost), ("root mismatch", d, m, i, pos, root, rid, cost))
        total += 1 << (len(seq) + 1)
    print(d, mode, len(dump), total, max_width, peak, round(perf_counter() - since, 3), flush=True)


if __name__ == "__main__":
    for d in map(int, argv[2:] or [7, 9, 11]):
        for m in range(3):
            check(d, m)
