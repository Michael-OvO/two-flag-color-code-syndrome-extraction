"""Exact peak widths for all ordinary T9 frontier transfers.

Run exact_tracks.py first for the clean-cut theorem. This verification
recovers the active variables and counts distinct finite suffix functions
modulo additive constants. See EXACT_WIDTH.md for the proof.
"""

from __future__ import annotations

from collections import defaultdict, deque
from functools import cache
from itertools import product
from typing import NamedTuple

from all_d_certificate import (
    MASK,
    SLOTS,
    Form,
    P,
    Strip,
    bottom,
    check,
    family,
    track,
    words,
)
from constant_width import PHASES, offsets, verify_move_sets
from partial_query import add_items, restrict_options


class Op(NamedTuple):
    keys: tuple
    opts: tuple
    actions: tuple
    order: tuple


def descriptor(strip, v):
    """Build item sort keys and centroid order even for end caps and tails."""
    L, k = strip.L, strip.k
    w = v - 1
    eps = L.parity()
    K = L - 1 - eps
    first = k == K + 2
    last = k == -K
    positions = []
    for j in (1, 2, 3):
        q = k + 1 - j
        if q.parity() == w.parity() or not (w >= q - 1 and w >= -q - 1):
            continue
        for dx in (3, -3):
            h = 10 * (j - 1) - dx
            if (first or h > 0) and (last or h < 20):
                positions.extend([(h, -6), (h, 6)])
    if v == L:
        for j in range(4):
            q = k + 1 - j
            if q.parity() != eps or not (L >= q and L >= -q):
                continue
            for dx in (-7, 7):
                h = 10 * (j - 1) - dx
                if (first or h > 0) and (last or h < 20):
                    positions.append((h, 14))
        if first and not eps:
            positions.append((-3, 14))
        if last and eps:
            positions.append((33, 14))
    for j in (1, 2):
        q = k + 1 - j
        if q.parity() == w.parity() and w >= q and w >= -q:
            positions.append((10 * (j - 1) + 3, -15))

    def order(j):
        u = k + 1 - j
        return (not (u == v + 2 or u == -v - 2), j)

    ordered = tuple(sorted(range(5), key=order))
    row = strip.row(v)
    check(len(positions) == len(row.generators))
    return Op(tuple(positions), row.generators, row.actions, ordered)


def sections(name, eps):
    def segment(s, start, count):
        return tuple(descriptor(s, start - i) for i in range(count))

    short = family(name, eps, Form(0))
    B = bottom(name, short.k)
    yield "finite", segment(short, short.L, (short.L - B + 1).natural())
    if name in ("first", "last"):
        return
    long = family(name, eps, Form(1, 0, 1))
    T = short.L - 1 - eps
    yield "head", segment(long, long.L, 1 + eps)
    yield "tail", segment(long, T + 2, (T + 2 - B + 1).natural())
    bulk = family(name, eps, Form(2, 0, 1, 1))
    yield "bulk", segment(bulk, bulk.L - 1 - eps - 2 * Form(0, 0, 1), 2)


@cache
def touched_mask(g):
    m = 0
    for z, _ in g:
        m |= z
    return m % P


def bits(a):
    return {"X": 0, "H0": 1, "H1": 2, "D": 2, "R": 2}.get(a, 3)


@cache
def request(a, t, top):
    """Every old track edge, including initial old parity if present."""
    table = []
    for st in range(4):
        entries = []
        if (top or a == "X") and st != 0:
            table.append(tuple(entries))
            continue
        for oldp in range(2) if top and a != "X" else [0]:
            for b in range(4):
                if b & ~bits(a):
                    continue
                tr = track(a, oldp * 3 if top else st, b, t, False)
                if tr is not None:
                    out, c, r = tr
                    entries.append((b | (oldp << 5), out, c, r))
        table.append(tuple(entries))
    return tuple(table)


@cache
def move_vector(vec, items, old, weights, top, outputs):
    """Restrict each possible active word and normalize the resulting vector."""
    costs = add_items(dict(vec), items)
    req = request(old, weights, top)
    by_output = {m: {} for m in outputs}
    for key, val in costs.items():
        raw = key >> 2
        low = (raw & MASK) | ((raw // P) << 5)
        high = ((raw % P) >> SLOTS) << 2
        for sym, next_st, charge, rate in req[key & 3]:
            word = low ^ sym
            if word not in by_output:
                continue
            nxt = by_output[word]
            if old == "N":
                # This is the final physical row. The only possible
                # affine slopes are 0 and 4. The register must be empty.
                check((high | next_st) == 0 and rate in (0, 4))
                key2 = rate
            else:
                check(not rate)
                key2 = high | next_st
            cost = val + charge
            if key2 not in nxt or nxt[key2] > cost:
                nxt[key2] = cost
    edges = []
    for w in outputs:
        z = by_output[w]
        if not z:
            edges.append(((), 0))
            continue
        if old == "N":
            a, b = z.get(0), z.get(4)
            if a is None:
                base = (b, 4)
            elif b is None or a <= b:
                base = (a, 0)
            else:
                raise ArithmeticError(("unresolved terminal minimum", a, b))
            edges.append((((0, 0),), base))
        else:
            base = min(z.values())
            edges.append((tuple(sorted((k, c - base) for k, c in z.items())), base))
    return tuple(edges)


START = (0, 0, (((0, 0),),))


@cache
def forward(state, action, order, selected, touched, future):
    """Advance all reachable normalized vectors together across one row."""
    s, f, vectors = state
    s |= touched
    f |= future
    active = (s | bits(action.old)) & (f | (bits(action.new) << 2)) & MASK
    labels = ([5] if action.top else []) + [j for j in order if active >> j & 1]
    outputs = tuple(
        sum(b << j for j, b in zip(labels, row, strict=True))
        for row in product((0, 1), repeat=len(labels))
    )
    next_vec = {}
    edges = []
    for vec in vectors:
        for dst, c in move_vector(
            vec, selected, action.old, action.old_terminal, action.top, outputs
        ):
            if not dst:
                edges.append((-1, 0))
                continue
            idx = next_vec.setdefault(dst, len(next_vec))
            edges.append((idx, c))
    return (s >> 5, f >> 5, tuple(next_vec)), (len(labels), tuple(edges))


@cache
def step(state, op, mask, mode):
    """Split touches into the processed and unprocessed parts of this strip."""
    touched = future = 0
    selected = []
    for i, g in enumerate(op.opts):
        if mask >> i & 1:
            touched |= touched_mask(g)
            selected.append(restrict_options(g, mode))
        else:
            future |= touched_mask(g)
    return forward(state, op.actions, op.order, tuple(selected), touched, future)


def cost_add(x, y, sign=1):
    """Integer or affine integer function of the nonnegative height H."""
    if isinstance(x, int) and isinstance(y, int):
        return x + sign * y
    a, b = (x, 0) if isinstance(x, int) else x
    c, d = (y, 0) if isinstance(y, int) else y
    return a + sign * c, b + sign * d


def compress(outputs):
    """Number equal signatures and store relative offsets only within each ID."""
    ids = {}
    result = []
    for kind, offset in outputs:
        if kind is None:
            result.append((0, 0))
            continue
        idx, ref = ids.setdefault(kind, (len(ids) + 1, offset))
        result.append((idx, cost_add(offset, ref, -1)))
    return tuple(result), len(ids)


@cache
def backward(sig, rel):
    """Read one row in reverse and count normalized suffixes at each bit."""
    width, dx = rel
    leaf = []
    for ix, c in dx:
        if ix < 0 or sig[ix][0] == 0:
            leaf.append((0, 0))
            continue
        idx, h = sig[ix]
        leaf.append((idx, cost_add(h, c)))
    peak = 0
    if width == 0:
        return compress([(i if i else None, c) for i, c in leaf])[0], 0
    for _ in range(width):
        group = []
        for (a, x), (b, y) in zip(leaf[::2], leaf[1::2], strict=True):
            key = (a, b, cost_add(y, x, -1) if a and b else 0) if a or b else None
            group.append((key, x if a else y))
        leaf, n = compress(group)
        peak = max(peak, n)
    return leaf, peak


def backwards(sig, rels):
    peak = 0
    for rel in rels[::-1]:
        sig, n = backward(sig, rel)
        peak = max(n, peak)
    return sig, peak


def finite(ops, mode):
    """Check every prefix of a bounded-length sequence of symbolic rows."""
    keys = sorted({(h, dt - 20 * i) for i, op in enumerate(ops) for h, dt in op.keys})
    peak = 0
    check(len(keys) == sum(len(op.keys) for op in ops), "item key collision")
    for bound in [(keys[0][0] - 1, 0)] + keys:
        st = START
        path = []
        for i, op in enumerate(ops):
            mask = sum(
                1 << j for j, (h, dt) in enumerate(op.keys) if (h, dt - 20 * i) <= bound
            )
            st, rel = step(st, op, mask, mode)
            path.append(rel)
        check(st == START)
        sig, n = backwards(((1, 0),), path)
        check(len(sig) == 1 and sig[0][0] == 1)
        peak = max(peak, n)
    return peak


def transitions(state, t, h, ops, mode):
    """Advance the threshold and the vector family over several rows."""
    q = {(state, t, ())}
    for op in ops:
        nxt = set()
        for st, u, path in q:
            mask = sum(1 << j for j, z in enumerate(op.keys) if z <= (h, u))
            new, rel = step(st, op, mask, mode)
            for u2 in range(-16, 5) if u == -16 else [min(14, u + 20)]:
                nxt.add((new, u2, path + (rel,)))
        q = nxt
    return q


def graph(head, bulk, phase, mode):
    """All forward states reached after a head and any number of pairs."""
    previous = defaultdict(set)
    pending = deque()
    for t in range(-16, 15):
        for st, u, path in transitions(START, t, phase, head, mode):
            if (st, u) not in previous:
                pending.append((st, u))
            previous[st, u].add((None, path))
    while pending:
        key = pending.popleft()
        for st, u, path in transitions(*key, phase, bulk, mode):
            if (st, u) not in previous:
                pending.append((st, u))
            previous[st, u].add((key, path))
        check(len(previous) <= 256, "forward exploration exceeded budget")
    return previous


def terminal(state, t, h, tail, mode):
    """The smallest threshold here leaves every tail row before its crossing."""
    cuts = {t} if t >= -15 else range(-16 - 20 * (len(tail) - 1), -15)
    paths = set()
    for z in cuts:
        path = []
        st = state
        for i, op in enumerate(tail):
            mask = sum(1 << j for j, p in enumerate(op.keys) if p <= (h, z + 20 * i))
            st, rel = step(st, op, mask, mode)
            path.append(rel)
        check(st == START)
        paths.add(tuple(path))
    return paths


def explore(prev, tail, h, mode):
    """All backward quotient states induced by all continuations."""
    peak = 0
    seen = set()
    pending = deque()

    def put(k, sig):
        if (k, sig) not in seen:
            pending.append((k, sig))
            seen.add((k, sig))

    for k in prev:
        for path in terminal(*k, h, tail, mode):
            sig, n = backwards(((1, 0),), path)
            peak = max(peak, n)
            put(k, sig)
    while pending:
        k, sig = pending.popleft()
        for parent, path in prev[k]:
            val, n = backwards(sig, path)
            peak = max(peak, n)
            if parent is not None:
                put(parent, val)
            else:
                check(len(val) == 1 and val[0][0] == 1)
        check(len(seen) <= 256, "backward exploration exceeded budget")
    return peak, len(seen)


def templates():
    """Cross-check the symbolic partition against the clean-cut certificate."""
    result = {}
    for name in ("first", "positive", "middle", "negative", "last"):
        for eps in (0, 1):
            part = dict(sections(name, eps))
            reference = dict(words(name, eps))
            check(part.keys() == reference.keys())
            for label, ops in part.items():
                for op, row in zip(ops, reference[label], strict=True):
                    check(op.opts == row.generators and op.actions == row.actions)
                    if label in ("head", "bulk"):
                        check(op.keys == tuple(offsets(op.actions.old)))
                    if label != "finite":
                        check(all(h in PHASES for h, _ in op.keys))
            result[name, eps] = part
    return result


def small_peak(d, mode):
    L = (d - 3) // 2
    K = L - 1 - L % 2
    peak = 0
    for k in range(K + 2, -K - 1, -2):
        strip = Strip(Form(L), Form(k))
        low = k - 4 if k >= 3 else (-1 if k == 1 else -k - 1)
        ops = tuple(descriptor(strip, Form(v)) for v in range(L, low - 1, -1))
        peak = max(peak, finite(ops, mode))
    return peak


def verify(mode, table):
    bound = 12 if mode == "all" else 8
    peak = max(finite(part["finite"], mode) for part in table.values())
    forward_count = reverse_count = 0
    for eps in (0, 1):
        a = table["positive", eps]
        head, bulk = a["head"], a["bulk"]
        for h in PHASES:
            previous = graph(head, bulk, h, mode)
            forward_count += len(previous)
            for name in ("positive", "middle", "negative"):
                b = table[name, eps]
                check(head == b["head"] and bulk == b["bulk"])
                n, rev = explore(previous, b["tail"], h, mode)
                peak = max(peak, n)
                reverse_count += rev
        # Positive strips with n=2 have no variable terminal coefficient.
        # With k=3+2H they give d=19+4H+2*eps, covering all odd d>=19.
        check(
            finite(head + bulk + a["tail"], mode) == bound, "missing positive witness"
        )
    check(peak == bound, "unexpected symbolic upper bound")
    small = [small_peak(d, mode) for d in range(7, 19, 2)]
    expected = [6, 8, 8, 12, 12, 12] if mode == "all" else [8] * 6
    check(small == expected, "small-distance exact widths")
    print(
        f"{mode} d=7..17 {small}, d>=19 {bound}, "
        f"{forward_count} forward and {reverse_count} backward states"
    )
    for f in (move_vector, forward, step, backward):
        f.cache_clear()


def run():
    verify_move_sets()
    table = templates()
    for mode in ("minimal", "sub", "all"):
        verify(mode, table)


if __name__ == "__main__":
    run()
