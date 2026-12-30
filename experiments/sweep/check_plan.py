"""Compare the C++ plan to the archived hypotenuse-plan generator.

Run with a compiled audit_bound and explicit odd distances. Both definitions
of the patch are checked by coordinates. Never trust just a distance count.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BEYOND = ROOT / "experiments/beyond_d9"
sys.path[:0] = [str(BEYOND / "r5"), str(BEYOND / "scripts"), str(ROOT)]
from family import get
from frontier2 import Plan
from profile_induction_types import expected_type

from twoflag.family import build


def require(ok: bool, item: str):
    if not ok:
        raise ValueError(item)


def reference(plan, mode, path):
    """Turn the original active-bit masks into (checks, full parity) tuples."""
    plan.export(path, mode)
    it = iter(path.read_text().splitlines())
    require(int(next(it)) == plan.C.d + 1, "distance cap")
    frontier = [-1]  # global id for parity
    frames = []
    for kind, _, nopen, pos, closes in plan.plan:
        before = set(frontier)
        if nopen:
            require(next(it) == f"O {nopen}", "open")
            frontier.extend(t for t, i in sorted(pos.items(), key=lambda s: s[1]) if i >= len(before))
        require(all(frontier[i] == t for t, i in pos.items()), "frontier")
        fields = next(it).split()
        require(fields[0].lower() == kind, "operation")
        seq = [(int(fields[1]), 1)] if kind == "q" else list(zip(map(int, fields[2::2]), map(int, fields[3::2])))
        require(kind == "q" or len(seq)*2 == len(fields)-2 == 2*int(fields[1]), "choice count")
        choices = {}
        for mask, cost in seq:
            require(0 < mask < 1 << len(frontier), "mask")
            key = frozenset(frontier[i] for i in range(len(frontier)) if mask >> i & 1)
            choices[key] = min(cost, choices.get(key, cost))
        live = set(frontier)
        if closes:
            require(list(map(int, next(it).split()[1:])) == [len(closes), *sorted(closes, reverse=True)], "close")
            for i in sorted(closes, reverse=True):
                del frontier[i]
        frames.append((live, live - set(frontier), live - before, choices))
    require(frontier == [-1] and next(it, None) is None, "final frontier")
    return frames[::-1]  # reverse time, interchange opening and closing


def dump(binary, code, mode, test):
    """Undo the logical coordinate change and compare in the original basis."""
    result = subprocess.run([binary, str(code.d), mode, test, "export"], check=True, capture_output=True, text=True)
    lines = iter(result.stdout.splitlines())
    n, r, items = map(int, next(lines).split())
    require((n, r, items) == (code.n, code.r, code.n+len(code.blocks)), "shape")
    xy = [tuple(map(int, next(lines).split())) for _ in range(n)]
    require(Counter(xy) == Counter(code.xy), "physical qubits")
    lookup = {frozenset(row): t for t, row in enumerate(code.checks)}
    ids = {}
    for i in range(r):
        kind, *qs = map(int, next(lines).split())
        row = tuple(code.index[xy[q]] for q in qs)
        t = ids[i] = lookup[frozenset(row)]
        if len(row) == 8:
            require(row == code.checks[t], "octagon vertex numbering")
            require(kind == expected_type(False, code.d, code.centers[t]), "octagon type")
        else:
            require(kind == -1 and len(row) == 4, "weight four")
    require(set(ids.values()) == set(range(r)), "face coverage")
    ids[r] = -1
    sq = {t for t, kind in enumerate(code.kinds) if kind == "sq"}
    frames = []
    previous = [-1]
    for _ in range(items):
        slots = iter(map(int, next(lines).split()))
        levels = [(ids[t], b, start, end) for t, b, start, end in zip(slots, slots, slots, slots, strict=True)]
        require(previous == [t for t, _, start, _ in levels if not start], "input level order")
        previous = [t for t, _, _, end in levels if not end]
        active = {t for t, *_ in levels}
        require(len(active) == len(levels), "duplicate level")
        opens = {t for t, _, start, _ in levels if start}
        closes = {t for t, _, _, end in levels if end}
        choices = {}
        raw = iter(map(int, next(lines).split()))
        for mask, cost in zip(raw, raw, strict=True):
            bits = {t for t, b, _, _ in levels if mask & b}
            require(sum(b for t, b, _, _ in levels if t in bits) == mask, "unknown local bit")
            if len(sq & bits) % 2:
                bits ^= {-1}
            if bits:
                key = frozenset(bits)
                choices[key] = min(cost, choices.get(key, cost))
        frames.append((active, opens, closes, choices))
    require(previous == [-1] and next(lines, None) is None, "extra output")
    return frames


def check(binary: Path, d: int, modes: list[str]):
    code = get(d, False)
    member = build(d)
    require(Counter(member.xy) == Counter(code.xy), "family coordinates")
    faces = {frozenset(code.index[member.xy[q]] for q in row) for row in member.faces.values()}
    require(faces == set(map(frozenset, code.checks)), "family checks")
    plan = Plan(code, "hyp", 4)
    with tempfile.TemporaryDirectory() as folder:
        for mode in modes:
            frames = reference(plan, mode, Path(folder) / "plan")
            got = dump(binary, code, "all" if mode == "all" else "sub", "ctrl" if mode == "ctrl" else "normal")
            for i, (actual, expected) in enumerate(zip(got, frames, strict=True)):
                require(actual == expected, f"d={d} mode={mode} step={i}")
            print(f"d={d} {mode} items={len(frames)} choices={sum(len(f[3]) for f in frames)} OK", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("distances", type=int, nargs="+")
    parser.add_argument("--modes", choices=("sub", "ctrl", "all"), nargs="+", default=["sub", "ctrl", "all"])
    args = parser.parse_args()
    for distance in args.distances:
        check(args.binary.resolve(), distance, args.modes)
