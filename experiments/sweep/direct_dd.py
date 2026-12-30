"""Direct construction of one T9 prefix diagram using no earlier diagrams.

Use the default Plan order and transformed parity. Positions are pairs
(x-y, -x-y) at a physical data site or the centre of a full octagon.
The only dependencies are partial_query.py and all_d_certificate.py.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from itertools import product

from partial_query import add_items, generators, order_key, rows, strip_of, transition

# Site displacements from the labelled parent centre in (10u,10v).
OCT = ((3, -7), (-3, -7), (7, -3), (-7, -3), (7, 3), (-7, 3), (3, 7), (-3, 7))
SQUARE = tuple(product((-3, 3), repeat=2))
RIGHT = tuple(OCT[i] for i in (3, 5, 7, 6))
TOP = tuple(OCT[i] for i in (2, 4, 6, 7))


def support(L, u, v):
    if (u - v) % 2:
        return SQUARE if abs(u) - 1 <= v < L else ()
    if abs(u) <= v <= L:
        return OCT if v < L else OCT[:4]
    if u % 2 and 1 <= u <= L + 1 and v == u - 2:
        return RIGHT
    if not u % 2 and -L - 1 <= u <= -2 and v == -u - 2:
        return TOP
    return ()


@lru_cache(512)
def face_info(L, u, v):
    """Find the actual order and all touching items by local incidence."""
    shape = support(L, u, v)
    if not shape:
        return None
    sites = [(10 * u + x, 10 * v + y) for x, y in shape]
    items = set(sites)
    for x, y in sites:
        for dx, dy in OCT:
            a, b = x - dx, y - dy
            if a % 10 == b % 10 == 0 and (a - b) % 20 == 0 and abs(a) <= b < 10 * L:
                items.add((a, b))
    keys = [order_key(t) for t in items]
    scale = 8 // len(sites)
    centroid = (-scale * sum(y for _, y in sites), -scale * sum(x for x, _ in sites))
    return centroid, min(keys), max(keys)


def active(L, k, v, bound):
    """All live slots at row v, in order of the physical face centroids."""
    hits = []
    for i in range(5):
        info = face_info(L, k + 1 - i, v)
        if info is not None and info[1] <= bound < info[2]:
            hits.append((info[0], i))
    return tuple(i for _, i in sorted(hits))


def positions(L):
    """Yield positions in Plan order using one strip at a time."""
    if L < 2:
        raise ValueError("L must be at least two")
    K = L - 1 - L % 2
    for k in range(K + 2, -K - 1, -2):
        bottom = k - 4 if k >= 3 else (-1 if k == 1 else -k - 1)
        points = (p for v in range(L, bottom - 1, -1) for p in generators(L, k, v))
        yield from sorted(points, key=order_key)


@lru_cache(2048)
def move(vector, actions, items, labels):
    """Normalize all finite successor vectors for each possible row word."""
    costs = add_items(dict(vector), items)
    outgoing = []
    for word in product((0, 1), repeat=len(labels)):
        bits = sum(b << j for b, j in zip(word, labels))
        after = transition(costs, actions, bits & 31, bits >> 5)
        if not after:
            outgoing.append(None)
            continue
        offset = min(after.values())
        norm = tuple(sorted((k, c - offset) for k, c in after.items()))
        outgoing.append((norm, offset))
    return tuple(outgoing)


@dataclass
class Diagram:
    """Terminals 0 and 1 are infinity and constant zero. Edges are (id, cost)."""

    variables: tuple
    nodes: list
    root: tuple
    width: int

    def value(self, bits):
        i, c = self.root
        for bit, _ in zip(bits, self.variables, strict=True):
            if bit not in (0, 1):
                raise ValueError("expected binary values")
            if i:
                i, delta = self.nodes[i][bit]
                c += delta
        return c if i else None


INF = (0, 0)
ZERO = (1, 0)
START = ((0, 0),)


def pair(nodes, index, lo, hi):
    if not (lo[0] or hi[0]):
        return INF
    base = min(c for i, c in (lo, hi) if i)
    key = tuple((i, c - base) if i else INF for i, c in (lo, hi))
    if key not in index:
        index[key] = len(nodes)
        nodes.append(key)
    return index[key], base


def construct(L, pos, mode="minimal"):
    """Construct one exact canonical diagram. No precomputed Plan is needed."""
    k = strip_of(L, pos)
    bound = order_key(pos)
    found = False

    def selected(p):
        nonlocal found
        found |= p == pos
        return order_key(p) <= bound

    states = {START}
    variables = ["p"]
    path = []
    for v, actions, items in rows(L, k, selected, mode):
        labels = active(L, k, v, bound)
        variables.extend((k + 1 - i, v) for i in labels)
        if actions.top:
            labels = (5,) + labels
        edges = {s: move(s, actions, tuple(items), labels) for s in states}
        path.append((len(labels), edges))
        states = {e[0] for group in edges.values() for e in group if e}
    if not found:
        raise ValueError("unknown item position")
    if states != {START}:
        raise ArithmeticError("unexpected terminal register")
    suffix = {START: ZERO}
    nodes = [(), ()]
    width = 0
    for n, edges in reversed(path):
        current = {}
        for state, group in edges.items():
            out = []
            for e in group:
                if e is None or not suffix[e[0]][0]:
                    out.append(INF)
                else:
                    child, c = suffix[e[0]]
                    out.append((child, c + e[1]))
            current[state] = out
        for _ in range(n):
            # Only keys at this level are compared. The interning table
            # has constant size by the row-vector closure.
            index = {}
            for state, b in current.items():
                current[state] = [pair(nodes, index, l, r) for l, r in zip(b[::2], b[1::2])]
            width = max(width, len(index))
        suffix = {s: group[0] for s, group in current.items()}
    return Diagram(tuple(variables), nodes, suffix[START], width)


def stream(L, mode="minimal"):
    """Yield separate canonical DDs without retaining earlier ones."""
    for pos in positions(L):
        yield pos, construct(L, pos, mode)


if __name__ == "__main__":
    import argparse

    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("d", type=int)
    a.add_argument("--mode", choices=["minimal", "sub", "all"], default="minimal")
    a.add_argument("--item", nargs=2, type=int, metavar=("U", "V"))
    args = a.parse_args()
    if args.d < 7 or args.d % 2 != 1:
        a.error("expected odd d >= 7")
    L = (args.d - 3) // 2
    if args.item:
        dd = construct(L, tuple(args.item), args.mode)
        n = len(dd.variables)
        print(f"item={tuple(args.item)} variables={n} nodes={len(dd.nodes)-2} width={dd.width} "
              f"zero={dd.value([0]*n)} parity={dd.value([1]+[0]*(n-1))}")
        if args.item == [0, 0] and L >= 3:
            # At L=2 the second incident face is already closed.
            position = {"p", (L % 2, L), (1-L % 2, L-1)}
            unit = dd.value([int(f in position) for f in dd.variables])
            if (dd.value([0]*n), dd.value([1]+[0]*(n-1)), unit) != (0, args.d, 1):
                raise AssertionError("central cut lost the parity or data move")
            print(f"central data move={unit}")
    else:
        total = peak = 0
        for i, (pos, dd) in enumerate(stream(L, args.mode), 1):
            total += len(dd.nodes) - 2
            peak = max(peak, dd.width)
        print(f"items={i} nodes={total} peak_width={peak} odd_final={dd.value([1])}")
