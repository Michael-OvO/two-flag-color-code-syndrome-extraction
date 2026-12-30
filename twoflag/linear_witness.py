"""Construct a bad set for one shared schedule on any standard D_d, odd d >= 5.

    python -m twoflag.linear_witness 9 12D12DDDDDDD 01234567
    python -m twoflag.linear_witness 1000001 12D12DDDDDDD 01234567 --summary

Standard library only, Python >= 3.10. Output is one '<P> <pi> V' or
'<P> <pi> W <fault> ...' line. V relies on the simultaneous chain bound.
W minimizes weight within the single-block construction by default.
With --compact it reports the first violation among the 21 fixed tests.
A lighter multi-block fault set can exist in both cases.

Qubit IDs are those of twoflag.family.build. At d in 5,7,9,11 the gadget
rows are the project's historical row numbers. Above 11 we use the insertion
order of twoflag.family.build(d).faces. certcheck only supports 5,7,9,11 and
also requires a complete stream to certify coverage. One W line is sufficient
for an independent XOR check of that schedule.

The schedule decision and summary take O(1) word operations in d. Emitting
the data qubits takes O(d) word operations. Neither builds a patch or stores
the output. Each word has O(log d) bits. Text output may use O(d log d) bytes.
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
from collections.abc import Iterator
from dataclasses import dataclass

# Mask on (0,0) -> gamma, u, v, extra points from the nine-seed appendix.
# The initial L is u+v-1. Complementing the mask preserves every extra point.
_SEEDS = {
    0x17: (1, 0, 2, ((5, -12),)),
    0x47: (1, 1, 1, ((5, -8),)),
    0x53: (1, 1, 1, ((8, -5),)),
    0x55: (-1, 1, 1, ((5, 8),)),
    0x56: (-1, 1, 1, ((8, 5),)),
    0x69: (-1, 1, 2, ((-8, -5), (-5, -12), (8, 5))),
    0x6A: (-1, 1, 2, ((-8, -5), (-5, -12), (5, 8))),
    0x6C: (1, 1, 2, ((-8, -5), (-5, -12), (8, -5))),
    0x78: (1, 1, 2, ((-8, -5), (-5, -12), (5, -8))),
}
_OFF = ((5, 2), (2, 5), (5, -2), (-2, 5), (2, -5), (-5, 2), (-2, -5), (-5, -2))
_VERTEX = {(8, 5): 0, (5, 8): 1, (5, 2): 2, (2, 5): 3}  # R,T,B,L


def _mirror(mask: int) -> int:
    return ((mask & 0x55) << 1) | ((mask & 0xAA) >> 1)


def _profile(index: int) -> tuple[tuple[int, int], ...]:
    """For each E store (T(E), one maximizing Y)."""
    shapes = [
        _mirror(m) if index >= 2 else m
        for seed, (_, u, v, _) in _SEEDS.items() if u + v <= 2 + (index & 1)
        for m in (seed, seed ^ 255)
    ]
    return tuple(max((4 - (y ^ e).bit_count(), y) for y in shapes) for e in range(256))


_PROFILES = tuple(_profile(i) for i in range(4))


def _kind(d: int, a: int, b: int) -> int:
    L = (d - 3) // 2
    if d < 5 or d % 2 == 0 or min(a, b) < 0 or a + b >= L:
        raise ValueError("need odd d >= 5 and a full octagon a,b >= 0, a+b < (d-3)/2")
    return 2 * ((a + b) % 2) + int(a + b < L - 1)


def _qid(t: int, x: int, y: int) -> int:
    """Invert the layer numbering of D_(2t+1) without materializing a layer."""
    rx, ry = x % 10, y % 10
    j, k0 = (rx - x) // 10, (ry - y) // 10
    k, v = j + k0, _VERTEX[rx, ry]
    index = 2 * k * (k + 1) + 2 * j + v % 2
    if v >= 2:
        index += 2 * (k + 1)
    # The top layer omits its first vertex when t is even, its last otherwise.
    if k == t and t % 2 == 0:
        index -= 1
    return index


def completion(d: int, a: int, b: int, shape: int, pattern: int = 0) -> Iterator[int]:
    """Stream the qubit IDs of y XOR embed(pattern) for a prescribed shape.

    With pattern=0 this is a weight-d logical y whose restriction to (a,b)
    is shape. A maximizing shape gives a minimum data completion for pattern.
    """
    kind = _kind(d, a, b)
    if not (0 <= shape <= 255 and 0 <= pattern <= 255):
        raise ValueError("shape and pattern must be eight-bit masks")
    flip = kind >= 2
    m = _mirror(shape) if flip else shape
    seed = min(m, 255 ^ m)
    if seed not in _SEEDS:
        raise ValueError("shape is outside this block's shape family")
    gamma, u, v, extra = _SEEDS[seed]
    t = (d - 1) // 2
    h = t - a - b - u - v
    if h < 0:
        raise ValueError("shape needs an interior block")

    # The local pattern changes only vertices of the anchor.
    for i, (x, y) in enumerate(_OFF):
        if (shape ^ pattern) >> i & 1:
            yield _qid(t, x - 10 * a, y - 10 * b)

    def translated(x: int, y: int) -> int:
        if flip:
            x, y = y, x
        return _qid(t, x - 10 * a, y - 10 * b)

    for x, y in extra:
        yield translated(x, y)
    for i in range(h):
        # Sites 1 and 3 of (u+i,v), before any reflection or side moves.
        yield translated(2 - 10 * (u + i), 5 - 10 * v)
        yield translated(-2 - 10 * (u + i), 5 - 10 * v)

    # A side move appends R,T of a complete square. Account for every
    # subsequent translation immediately, so each output site is visited once.
    alpha, gamma = (gamma, 0) if flip else (0, gamma)
    for i in range(a):
        x, y = -10 * (a - 1 - i), -10 * (b + gamma + i + 1)
        yield _qid(t, x + 8, y + 5)
        yield _qid(t, x + 5, y + 8)
    for j in range(b):
        x, y = -10 * (a + alpha + j + 1), -10 * (b - 1 - j)
        yield _qid(t, x + 8, y + 5)
        yield _qid(t, x + 5, y + 8)


def _row(d: int, a: int, b: int) -> int:
    ell = a + b
    if d == 5:
        return 7
    if d <= 11:
        return ((2,), (4, 6), (12, 13, 14), (19, 21, 20, 22))[ell][a]
    t = (d - 1) // 2
    return t * (t + 1) // 2 + ell * (ell + 1) // 2 + a


@dataclass(frozen=True)
class Witness:
    d: int
    a: int
    b: int
    pattern: int
    shape: int
    locations: tuple[int, ...]
    flag_mask: int

    @property
    def saving(self) -> int:
        return 4 - (self.pattern ^ self.shape).bit_count()

    @property
    def weight(self) -> int:
        return self.d - self.saving + len(self.locations) + self.flag_mask.bit_count()

    @property
    def row(self) -> int:
        return _row(self.d, self.a, self.b)

    def labels(self) -> Iterator[str]:
        for p in self.locations:
            yield f"g{self.row}.{p}"
        for k in range(2):
            if self.flag_mask >> k & 1:
                yield f"f{self.row}.{k}"
        for q in completion(self.d, self.a, self.b, self.shape, self.pattern):
            yield f"q{q}"


def _suffixes(placement: str, pi: str) -> list[int]:
    if sorted(pi) != list("01234567"):
        raise ValueError("pi must be the digits 0..7 in some order")
    if (sorted(placement) != list("1122DDDDDDDD") or
            placement.index("2") < placement.index("1") or
            any("D" not in placement[placement.index(c):placement.rindex(c)] for c in "12")):
        raise ValueError("need a canonical admissible placement with eight D and two of each flag")
    data = iter(map(int, pi))
    cols = [1 << (next(data) if c == "D" else 7 + int(c)) for c in placement]
    for p in range(10, -1, -1):
        cols[p] ^= cols[p + 1]
    return cols


# Every violation is dominated by a choice with switches at least
# three events apart in 2..10. Testing the odd-parity subset alone keeps
# the verdict. Its first violation need not give the greatest saving.
# See experiments/sweep/formal/Decision.lean and CompactPositions.lean.
_CANDIDATES = tuple(
    tuple(sorted(
        (q for q in itertools.combinations(range(2, 11), n)
         if all(b - a >= 3 for a, b in itertools.pairwise(q))),
        key=lambda q: sum(1 << i for i in q),
    ))
    for n in (1, 2, 3)
)
_COMPACT = tuple(tuple(q for q in group if (sum(q) - len(q)) % 2) for group in _CANDIDATES)


def find_witness(d: int, placement: str, pi: str, *,
                 block: tuple[int, int] | None = None, compact: bool = False) -> Witness | None:
    """Check a shared schedule or just one specified block.

    With a supplied block, None means this block meets its own threshold.
    Without one, None is the all-block verdict for the shared schedule.
    Set compact=True to stop at the first of 21 possible violations.
    """
    _kind(d, 0, 0)
    if block is None:
        # The strongest occurring profile of each parity is on row zero or one.
        targets = ((0, 0),) if d == 5 else ((0, 0), (0, 1))
    else:
        targets = (block,)
    profiles = [(a, b, _PROFILES[_kind(d, a, b)]) for a, b in targets]
    cols = _suffixes(placement, pi)
    best = None
    best_gap = 0
    # T <= 4, so a violation has at most three location faults. One flag
    # flip per residual bit is both necessary and sufficient. Location zero
    # is the whole anchor, flag neutral, and adds cost without changing T.
    for r, group in enumerate(_COMPACT if compact else _CANDIDATES, start=1):
        if 4 - r <= best_gap:
            break
        for locs in group:
            column = 0
            for p in locs:
                column ^= cols[p]
            pattern, flags = column & 255, column >> 8
            cost = r + flags.bit_count()
            if 4 - cost <= best_gap:
                continue
            for a, b, profile in profiles:
                toll, shape = profile[pattern]
                if toll - cost > best_gap:
                    best_gap = toll - cost
                    best = Witness(d, a, b, pattern, shape, locs, flags)
            if compact and best is not None:
                return best
    return best


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("d", type=int)
    parser.add_argument("placement")
    parser.add_argument("pi", help="eight digits in time order")
    parser.add_argument("--compact", action="store_true", help="stop at the first failing test among 21")
    parser.add_argument("--summary", action="store_true", help="emit JSON without streaming the fault list")
    args = parser.parse_args()
    try:
        w = find_witness(args.d, args.placement, args.pi, compact=args.compact)
    except ValueError as exc:
        parser.error(str(exc))
    if args.summary:
        info = {"d": args.d, "placement": args.placement, "pi": args.pi, "valid": w is None}
        if w is not None:
            info.update(block=[w.a, w.b], row=w.row, pattern=w.pattern, shape=w.shape,
                        locations=w.locations, flag_mask=w.flag_mask, weight=w.weight,
                        data_faults=w.d - w.saving)
        print(json.dumps(info))
        return

    sys.stdout.write(f"{args.placement} {args.pi} ")
    if w is None:
        print("V")
    else:
        sys.stdout.write("W")
        for label in w.labels():
            sys.stdout.write(" " + label)
        sys.stdout.write("\n")


if __name__ == "__main__":
    main()
