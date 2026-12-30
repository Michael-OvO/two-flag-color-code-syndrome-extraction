"""Cross-check finite instances of the symbolic strips against audit_bound.

Recover each check's coordinates from its vertices, including half octagons.
Compare full move groups with costs. On every cut, compare the adjoining
ports and check that these are exactly the checks spanning the cut.
"""

from __future__ import annotations

import argparse
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

from all_d_certificate import Form, Strip

OFF = ((5, 2), (2, 5), (5, -2), (-2, 5), (2, -5), (-5, 2), (-2, -5), (-5, -2))
SQ = ((5, 2), (2, 5), (8, 5), (5, 8))
PARITY = ()  # no geometric coordinates
PORTS = {"X": (), "H0": (0,), "H1": (1,), "AB": (0, 1), "R": (1,), "D": (1,), "CD": (0, 1), "N": (0, 1)}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def label(points):
    x, y = points[0]
    possible = []
    for square, offsets in ((False, OFF), (True, SQ)):
        for a, b in offsets:
            xx, yy = x - a, y - b
            if xx % 10 or yy % 10:
                continue
            if all((i - xx, j - yy) in offsets for i, j in points):
                possible.append(((xx - yy) // 10, -(xx + yy) // 10 - int(square)))
    require(len(possible) == 1, "ambiguous or malformed face")
    return possible[0]


def from_cpp(binary, d):
    output = subprocess.run(
        [binary, str(d), "all", "normal", "export"], check=True, capture_output=True, text=True
    )
    stream = iter(output.stdout.splitlines())
    n, r, count = map(int, next(stream).split())
    xy = [tuple(map(int, next(stream).split())) for _ in range(n)]
    faces = []
    for _ in range(r):
        _, *support = map(int, next(stream).split())
        faces.append(label([xy[q] for q in support]))
    faces.append(PARITY)
    require(len(set(faces)) == r + 1, "duplicate face")
    items = Counter()
    for _ in range(count):
        raw = iter(map(int, next(stream).split()))
        bits = {bit: faces[f] for f, bit, _, _ in zip(raw, raw, raw, raw, strict=True) if bit}
        values = iter(map(int, next(stream).split()))
        options = [(0, ())]
        for mask, cost in zip(values, values, strict=True):
            moved = tuple(sorted(bits[1 << j] for j in range(mask.bit_length()) if mask >> j & 1))
            options.append((cost, moved))
        items[tuple(sorted(options))] += 1
    require(next(stream, None) is None, "extra data")
    return items, set(faces)


def verify(binary, d):
    require(d >= 7 and d % 2, "strips require an odd distance >= 7")
    L = (d - 3) // 2
    K = L - 1 - L % 2
    expected, faces = from_cpp(binary, d)
    items = Counter()
    touches = defaultdict(set)
    incoming, outgoing = [], []
    for i, k in enumerate(range(K + 2, -K - 1, -2)):
        strip = Strip(Form(L), Form(k))
        bottom = k - 4 if k >= 3 else (-1 if k == 1 else -k - 1)
        old, new = {}, {}
        for v in range(L, bottom - 1, -1):
            row = strip.row(Form(v))
            a = row.actions
            for ports, op, terminal, start in (
                (old, a.old, a.old_terminal, 0),
                (new, a.new, a.new_terminal, 2),
            ):
                for j in PORTS[op]:
                    ports[k + 1 - start - j, v] = (op, j, terminal)

            def decode(mask, k=k, v=v, i=i):
                ids = []
                while mask:
                    j = (mask & -mask).bit_length() - 1
                    mask &= mask - 1
                    face = PARITY if j == 15 else (k + 1 - j % 5, v - j // 5)
                    require(face in faces, f"unknown face {face} at {(d, k, v)}")
                    if face != PARITY:
                        touches[face].add(i)
                    ids.append(face)
                return tuple(sorted(ids))

            for choices in row.generators:
                options = tuple(sorted((cost, decode(mask)) for mask, cost in choices))
                items[options] += 1
        incoming.append(old)
        outgoing.append(new)
    require(items == expected, "different legal moves or costs")
    require(set(touches) == faces - {PARITY}, "unused check")
    require(not incoming[0] and not outgoing[-1], "nonempty external port")
    for i in range(len(outgoing) - 1):
        cut = {f for f, t in touches.items() if min(t) <= i < max(t)}
        require(cut == outgoing[i].keys(), f"wrong checks on cut {i}")
        require(outgoing[i] == incoming[i + 1], f"inconsistent actions on cut {i}")
    moves = sum((len(k) - 1) * m for k, m in items.items())
    print(
        f"d={d}  {len(outgoing)} strips, {sum(items.values())} items, {moves} nonzero options OK",
        flush=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audit_bound", type=Path)
    parser.add_argument("distances", type=int, nargs="+")
    args = parser.parse_args()
    for distance in args.distances:
        verify(args.audit_bound.resolve(), distance)
