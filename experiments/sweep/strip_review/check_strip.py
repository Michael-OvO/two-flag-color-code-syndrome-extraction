"""Independent audit of odd-column Bellman lower bounds on 4.8.8 strips.

The tiling comes from twoflag.family. We reconstruct the actually shared
syndrome bits, their potential and the incoming/outgoing strip interfaces.
We build the grouped transfers directly, with all local patterns and costs.
"""

from collections import defaultdict
from functools import lru_cache
from itertools import combinations

import numpy as np

from twoflag.family import build


def must(test, why):
    if not test:
        raise ArithmeticError(why)


def uv(f):
    """Translate each face name to the (u,v) coordinates of its tiling cell."""
    kind = f[0]
    if kind == "sq":
        _, t, a = f
        return "s", t - 2 * a, t - 1
    if kind == "oct":
        _, a, b = f
        return "o", b - a, b + a
    if kind == "hyp":
        _, a, b = f
        return "h", b - a, b + a
    if kind == "right":
        _, b = f
        return "r", b + 1, b - 1
    if kind == "top":
        _, a = f
        return "t", -a - 1, a - 1
    raise ValueError(kind)


@lru_cache(None)
def profiles(m):
    """Full T9 costs from distance to the allowed four-subsets."""
    shapes = []
    for sel in combinations([0, 1, 2, 4, 6], 4):
        for swap in range((m & 1) + 1):
            shape = sum(1 << (i ^ (m // 2) ^ (swap if i >= 6 else 0)) for i in sel)
            shapes.append(shape)
            shapes.append(255 - shape)
    costs = [4 - min((e ^ y).bit_count() for y in shapes) for e in range(256)]
    cheap = [e for e, c in enumerate(costs) if c == 1 and e.bit_count() == 3]
    for e, price in enumerate(costs):
        alt = min(min((e ^ a).bit_count(), 8 - (e ^ a).bit_count()) + (a != 0) for a in [0] + cheap)
        must(price == alt, "one-triple reduction")
    return tuple(costs)


def build_strips(L):
    g = build(2 * L + 3)
    K = L - 1 - L % 2
    cuts = list(range(K + 2, -K - 1, -2))
    incidence = [set() for _ in range(g.n)]
    blocks = {}
    face_ids = {uv(f) for f in g.faces}
    must(len(face_ids) == len(g.faces), "duplicate face name")
    for f, row in g.faces.items():
        addr = uv(f)
        for q in row:
            incidence[q].add(addr)
        if len(row) == 8:
            blocks[addr] = row
    for q, fs in enumerate(incidence):
        sq = sum(f[0] == "s" for f in fs)
        must(sq <= 1, "repeated square")
        if sq == 0:
            fs.add(("p", 0, L))
        if g.xy[q][0] - g.xy[q][1] > 10:
            must(sum(f[0] not in "sp" and f[1] % 2 for f in fs) == 1, "positive R support")

    # Associate a qubit to the open (k-2,k) strip, with unbounded end strips.
    # A block centred exactly at k goes to that strip, never the previous one.
    def strip(x):
        k = ((x + 9) // 20) * 2 + 1
        k = max(-K, min(k, K + 2))
        must((10 * (k - 2) < x or k == -K) and (x <= 10 * k or k == K + 2), "strip address")
        return k

    items = {k: [] for k in cuts}
    for q, (x, y) in enumerate(g.xy):
        must((x - y) % 10 != 0, "qubit on cut")
        items[strip(x - y)].append(([incidence[q]], (0, 1)))
    for (_, u, v), qs in blocks.items():
        m = 2 * (v % 2) + (v < L - 1)
        items[strip(10 * u)].append(([incidence[q] for q in qs], profiles(m)))

    owners = defaultdict(set)
    touched = {}
    for k, ops in items.items():
        faces = set()
        for qs, _ in ops:
            seen = set().union(*qs)
            for f in seen:
                if f[0] != "p":
                    owners[f].add(k)
                faces.add(f)
        touched[k] = {f for f in faces if f[0] != "p"}
    must(set(owners) == set(face_ids), "coverage")
    for f, ks in owners.items():
        must(max(ks) - min(ks) <= 2, ("too many strips", L, f, ks))
    touched[K + 4] = touched[-K - 2] = set()
    for k in cuts:
        before = touched[k] & touched[k + 2]
        after = touched[k] & touched[k - 2]
        mid = touched[k] - before - after
        yield k, before, after, mid, items[k]


def check_cut(L, k, fs):
    K = L - 1 - L % 2
    if abs(k) > K:
        must(not fs, "endpoint")
        return []
    # Actual crossing rows, sorted into charge phases according to v.
    h = sorted(f for f in fs if f[0] == "h")
    must(h == [("h", k + 1 - L % 2, L)], "hyp row")
    if L % 2:
        h += [("o", k + 1, L - 1), ("s", k, L - 1)]
    seen = h[:]
    groups = [h]
    for t in range(K, abs(k) - 1, -2):
        cells = [("s", k + 1, t), ("o", k, t), ("o", k + 1, t - 1), ("s", k, t - 1)]
        if t == k:
            cells = cells[:2] + [("s", k, t - 1), ("r", k, t - 2)]
        groups.append(cells)
        seen.extend(cells)
    must(set(seen) == fs and len(seen) == len(fs), ("cut discrepancy", L, k, set(seen) ^ fs))
    return groups


def frames(L, k, left, right, mid, ops):
    inputs = check_cut(L, k, left)
    outputs = check_cut(L, k - 2, right)
    n = max(len(inputs), len(outputs))
    cursor = 0
    position = {}
    order = {}
    meta = []
    for i in range(n):
        a = inputs[i] if i < len(inputs) else []
        b = outputs[i] if i < len(outputs) else []
        section = ([("p", 0, L)] if i == 0 else []) + a + b
        if i == n - 1:
            section += sorted(mid)
        for f in section:
            must(f not in position, "duplicate slot")
            position[f] = cursor
            order[f] = i
            cursor += 1

        def tag(side, i=i):
            if i >= len(side):
                return "-"
            if i == 0:
                return "H"
            if side[i][-1][0] == "r":
                return "R"
            if i == len(side) - 1:
                return "N"
            return "C"

        meta.append((tag(inputs), tag(outputs), len(section)))
    starts = [0]
    for a, b, t in meta:
        starts.append(starts[-1] + t)
    masks = [[] for _ in range(n)]
    for qs, prices in ops:
        qkeys = [sum(1 << position[f] for f in seq) for seq in qs]
        j = min(order[f] for seq in qs for f in seq)
        key = [0]
        for x in qkeys:
            key += [u ^ x for u in key]
        table = {}
        for x, c in zip(key, prices, strict=True):
            must(x % (1 << starts[j]) == 0, "skipped syndrome bit")
            x >>= starts[j]
            table[x] = min(c, table.get(x, c))
        masks[j].append(tuple(sorted(table.items())))
    return tuple((info, tuple(sorted(gs))) for info, gs in zip(meta, masks))


INF = 999999
ZERO = np.full((17, 1), INF, dtype=np.int32)
ZERO[0, 0] = 0


@lru_cache(None)
def kernel(frame, slope):
    """Minimize over the options of each item, retaining one choice per item."""
    (_, _, width), ops = frame
    length = max([width] + [m.bit_length() for choices in ops for m, _ in choices])
    must(length <= 15 and len(ops) <= 16, "frame size outside certificate")
    arr = np.full(1 << length, INF, dtype=np.int32)
    arr[0] = 0
    col = np.arange(len(arr))
    for choices in ops:
        before = arr
        arr = arr.copy()
        for m, w in choices:
            if m:
                np.minimum(arr, before[col ^ m] + (0 if slope else w), out=arr)
    return arr.reshape(-1, 1 << width)


def transitions(incoming, value, info, z, slope):
    """Read one full frame and compute its potential difference on the two cuts."""
    a, b, width = info
    head = "H" in (a, b)
    if head:
        must(incoming == 0, "unexpected carry at head")
        old_ps = [0] if a == "-" else [0, 1]
        read = 1
    else:
        old_ps = [0]
        read = 0
    for p in old_ps:
        newp = (p ^ (value & 1)) if head else 0
        if head and b == "-" and newp != 1:
            continue
        score = -(4 if slope else 7 + 2 * z) if head and b == "-" else 0
        cursor = read
        valid = True
        result = 0
        for j, tag in enumerate((a, b)):
            r = (incoming >> (2 * j)) & 1
            s = (incoming >> (2 * j + 1)) & 1
            cost = grad = 0
            if tag == "-":
                must(r == s == 0, "missing state should be empty")
            elif tag == "H":
                parity = p if j == 0 else newp
                h = (value >> cursor) & 1
                cursor += 1
                if z:
                    u = (value >> cursor) & 1
                    v = (value >> (cursor + 1)) & 1
                    cursor += 2
                    r, s = parity ^ h ^ v, parity ^ u ^ v
                    cost = parity + (parity ^ h)
                else:
                    r, s = parity, parity ^ h
                cost += r + s
            else:
                x, y, u, v = [(value >> (cursor + i)) & 1 for i in range(4)]
                cursor += 4
                cost = (s ^ x) + (r ^ x ^ y)
                if tag == "R":
                    if (r ^ x ^ y ^ u) != v:
                        if j == 0:
                            valid = False
                        else:
                            result = 16
                    cost += v
                    r = s = 0
                else:
                    r, s = r ^ x ^ y ^ v, s ^ x ^ u ^ v
                    if tag == "N":
                        # At the central crossing the new cut is -1.
                        central = a == "R"
                        cost += r + (2 if central else 2 + 4 * j) * s
                        grad = 0 if central else 4 * s
                        r = s = 0
                    else:
                        cost += r + s
            result |= (r + 2 * s) << (2 * j)
            score += (1 - 2 * j) * (grad if slope else cost)
        must(cursor <= width, "too few check slots")
        if valid and (value >> cursor) == 0:
            yield result, score


@lru_cache(None)
def links(incoming, info, z, slope):
    outputs = []
    for val in range(1 << info[-1]):
        for target, cost in transitions(incoming, val, info, z, slope):
            outputs.append((val, target, cost))
    return np.array(outputs, dtype=np.int32).reshape(-1, 3).T


def update(state, frame, z, slope):
    info, _ = frame
    choices = kernel(frame, slope)
    must(state.shape[1] <= choices.shape[1], "pending bits extend beyond one stage")
    reduced = np.full((17, choices.shape[1]), INF, dtype=np.int32)
    # For each possible aggregate move x on this frame, minimize
    # previous state + track change over the existing pending bits.
    for i in range(16):
        js = np.flatnonzero(state[i] < INF)
        if not len(js):
            continue
        codes, tgt, fee = links(i, info, z, slope)
        np.minimum.at(reduced, (tgt[None, :], codes[None, :] ^ js[:, None]), state[i, js, None] + fee)
    # Explicitly avoid using a large sentinel as a regular signed cost.
    out = np.min(
        np.where(
            (reduced[:, None, :] < INF) & (choices[None, :, :] < INF),
            reduced[:, None, :] + choices[None, :, :],
            INF,
        ),
        axis=-1,
    )
    must(not np.any(out[16] < INF), "new R violation is reachable")
    return out


def geometry(limit):
    """Represent all strip words by their heads, middle repeats and tails."""
    seen = {}
    for L in range(2, limit + 1):
        K = L - 1 - L % 2
        z = L % 2
        for args in build_strips(L):
            k = args[0]
            seq = frames(L, *args)
            word = "".join(seen.setdefault(f, chr(65 + len(seen))) for f in seq)
            if k > K:
                expected = ("AB", "GH")[z]
            elif k == -K:
                expected = ("EF", "JK")[z]
            elif k > 0:
                m = (K - k) // 2
                expected = (("C", "I")[z] if m == 0 else ("N", "R")[z] + "S" * (m - 1) + "O") + (
                    "D" if k == 1 else "LM"
                )
            else:
                m = (K + k - 2) // 2
                expected = ("N", "R")[z] + "S" * m + "PQ"
            must(word == expected, (L, k, word, expected))
    must(len(seen) == 19, "unexpected frame count")
    return {v: k for k, v in seen.items()}


def base_case():
    """At d=5 directly minimize over all data flips and the sole octagon."""
    code = build(5)
    keys = [1] * code.n
    blocks = []
    for i, support in enumerate(code.faces.values(), 1):
        for q in support:
            keys[q] |= 1 << i
        if len(support) == 8:
            blocks.append(support)
    must(len(blocks) == 1, "expected one block")
    cost = np.full(1 << (len(code.faces) + 1), INF, dtype=np.int32)
    cost[0] = 0
    ids = np.arange(len(cost))
    for key in keys:
        cost = np.minimum(cost, cost[ids ^ key] + 1)
    target = [1]
    for q in blocks[0]:
        target += [v ^ keys[q] for v in target]
    must(np.min(cost[target] + profiles(0)) == 5, "base case")
    print("d=5 direct minimum 5")


def negative_controls():
    """A one-unit reduction on one block must violate a transition for each profile."""
    tested = set()
    for L in (3, 4):
        for k, left, right, mid, ops in build_strips(L):
            for i, (qs, prices) in enumerate(ops):
                if len(qs) != 8:
                    continue
                m = next(x for x in range(4) if prices == profiles(x))
                if m in tested:
                    continue
                cheaper = list(prices)
                cheaper[prices.index(4)] = 3
                changed = ops.copy()
                changed[i] = (qs, tuple(cheaper))
                state = ZERO
                for frame in frames(L, k, left, right, mid, changed):
                    state = update(state, frame, L % 2, False)
                must(np.min(state) == -1, ("missed negative control", m))
                tested.add(m)
    must(len(tested) == 4, "missing control type")
    print("All four one-entry controls give slack -1")


def verify(limit=21):
    must(limit >= 21, "both parities of the K=19 base patches are required")
    base_case()
    frames_by_name = geometry(limit)
    print(f"Full T9 prices, checked all strips for L=2..{limit}")
    for slope in (False, True):
        for z in (0, 1):

            def apply(word, state=ZERO, z=z, slope=slope):
                for x in word:
                    state = update(state, frames_by_name[x], z, slope)
                return state

            for w in (("AB", "GH")[z], ("EF", "JK")[z], ("C", "I")[z] + "D", ("C", "I")[z] + "LM"):
                must(np.array_equal(apply(w), ZERO), (w, z, slope))
            state = apply(("N", "R")[z])
            for turn in range(2):
                for w in ("OD", "OLM", "PQ"):
                    must(np.array_equal(apply(w, state), ZERO), (w, z, slope, turn))
                prev = state
                state = apply("S", state)
            must(np.array_equal(state, prev), ("non-stationary", z, slope))
            print(
                "z",
                z,
                "slope",
                slope,
                "finite",
                np.count_nonzero(state < INF),
                "range",
                np.min(state),
                np.max(state[state < INF]),
                "OK",
            )
    negative_controls()
    print("PASS")


if __name__ == "__main__":
    verify()
