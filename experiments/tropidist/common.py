"""Input for tropidist (github.com/Fanerst/tropidist) written from the definitions in the article.

Nothing here imports twoflag/ or certify/ code.  Codes come from the generator that the d <= 33 review wrote
(experiments/beyond_d9/review/mycode.py); valid schedules are read from the certified lists.
"""
import gzip
import os
import sys
from functools import lru_cache

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "experiments", "beyond_d9", "review"))
sys.path.insert(0, os.environ["TROPIDIST"])            # checkout of tropidist
from mycode import build                                # noqa: E402
from cdist import auto, problem, search, trellis        # noqa: E402,F401


def certified(d):
    with gzip.open(os.path.join(ROOT, "certify", "results", "d%d_valid.txt.gz" % d), "rt") as f:
        return [(tuple(map(int, b)), a) for a, b in (line.split() for line in f if line.strip())]


def events(pi, placement):
    """The 12 CNOTs of an octagon gadget: ('d', label) or ('f', 0 or 1)."""
    it = iter(pi)
    return [("d", next(it)) if c == "D" else ("f", int(c) - 1) for c in placement]


def suffixes(ev):
    """X on the ancilla before CNOT k: (data mask, flag mask) for every k."""
    out, data, flag = [], 0, 0
    for kind, i in reversed(ev):
        if kind == "d":
            data ^= 1 << i
        else:
            flag ^= 1 << i
        out.append((data, flag))
    return out[::-1]


W4 = [("d", 0), ("f", 0), ("d", 1), ("d", 2), ("f", 0), ("d", 3)]


@lru_cache(None)
def base_toll(placement):
    """Toll of every pattern of time slots (data order = identity), over all 2^12 subsets of ancilla faults."""
    data = np.zeros(1, np.int64)
    flag = np.zeros(1, np.int64)
    size = np.zeros(1, np.int64)
    for a, b in suffixes(events(range(8), placement)):
        data, flag, size = (np.concatenate([data, data ^ a]), np.concatenate([flag, flag ^ b]),
                            np.concatenate([size, size + 1]))
    toll = np.full(256, 99, np.int64)
    np.minimum.at(toll, data, size + (flag & 1) + (flag >> 1))
    return toll


def toll(pi, placement):
    pat = np.zeros(256, np.int64)                       # pattern of slots -> pattern of labels
    s = np.arange(256)
    for g, q in enumerate(pi):
        pat |= ((s >> g) & 1) << q
    out = np.empty(256, np.int64)
    out[pat] = base_toll(placement)
    return out


def worst_table(schedules):
    w = np.full(256, 99, np.int64)
    for pi, pl in schedules:
        np.minimum(w, toll(pi, pl), out=w)
    return w


def _syn(checks_of, qubits):
    s = 0
    for q in qubits:
        s ^= checks_of[q]
    return s


def _checks_of(C):
    c = [0] * C["n"]
    for r, qs in enumerate(C["checks"]):
        for q in qs:
            c[q] |= 1 << r
    return c


def _finish(name, cols, nrows):
    cols.sort(key=lambda c: c[0])
    h, l, _ = problem.dedupe([c[1] for c in cols], [c[2] for c in cols])
    return problem.Problem(name, nrows, 1, h, l, [None] * nrows)


def _u(C, qubits):
    """Position in the column order: a sweep along the hypotenuse, checks slightly before their qubits.
    The order changes only the cost (peak table 2^(d+5) entries for worst_problem), never the minimum."""
    x = sum(1.01 * C["xy"][q][0] - 0.99 * C["xy"][q][1] for q in qubits) / len(qubits)
    return x - 3 if len(qubits) > 1 else x


def physical_problem(d, pi, placement):
    """Every fault column of the one-round model.  Weight-4 supports in ascending order, as in the article."""
    C = build(d)
    co, n, r = _checks_of(C), C["n"], len(C["checks"])
    cols = [((_u(C, [q]), 0, 0), co[q], 1) for q in range(n)]
    ev8, row = suffixes(events(pi, placement)), r
    for t, qs in enumerate(C["checks"]):
        qs = qs if len(qs) == 8 else sorted(qs)
        ev = ev8 if len(qs) == 8 else suffixes(W4)
        nf = 2 if len(qs) == 8 else 1
        u = _u(C, qs)
        for f in range(nf):
            cols.append(((u, 1, t), 1 << (row + f), 0))
        for data, flag in ev:
            sup = [qs[i] for i in range(len(qs)) if data >> i & 1]
            cols.append(((u, 1, t), _syn(co, sup) | flag << row, len(sup) & 1))
        row += nf
    return _finish("d%d" % d, cols, row)


def worst_problem(d, table, lower=None):
    """Octagons with the prices of `table` instead of a gadget.  A pattern of price t is a chain of t columns joined
    by t - 1 private rows, so that using it costs t.  Several patterns may be used on one octagon, which can only
    lower the minimum.  Patterns not cheaper than plain data errors are left out.
    Weight-4 checks keep every fault column of their gadget.
    lower: (octagon number, pattern) whose price is reduced by one (control)."""
    C = build(d)
    co, n, r = _checks_of(C), C["n"], len(C["checks"])
    cols = [((_u(C, [q]), 0, 0, 0, 0), co[q], 1) for q in range(n)]
    row = r
    for t, qs in enumerate(C["checks"]):
        if len(qs) == 4:
            qs = sorted(qs)
            u = _u(C, qs)
            cols.append(((u, 1, -1 - t, 0, 0), 1 << row, 0))
            for i, (data, flag) in enumerate(suffixes(W4)):
                sup = [qs[a] for a in range(4) if data >> a & 1]
                cols.append(((u, 1, -1 - t, 1, i), _syn(co, sup) | flag << row, len(sup) & 1))
            row += 1
    for b, t in enumerate(C["blocks"]):
        qs = C["checks"][t]
        u = _u(C, qs)
        price = np.minimum(table, table[::-1]).copy()    # E and its complement differ by the check itself
        if lower is not None and lower[0] == b:
            price[lower[1]] -= 1
            price[255 - lower[1]] -= 1
        for E in range(1, 128):
            k = bin(E).count("1")
            t_E = int(price[E])
            if t_E >= min(k, 8 - k):
                continue
            sup = [qs[i] for i in range(8) if E >> i & 1]
            links = [1 << (row + i) for i in range(t_E - 1)]
            row += t_E - 1
            ends = [0] + links + [0]
            for i in range(t_E):
                v = ends[i] ^ ends[i + 1]
                cols.append(((u, 1, b, E, i), v ^ (_syn(co, sup) if i == 0 else 0), (k & 1) if i == 0 else 0))
    return _finish("worst%d" % d, cols, row)


def plan_of(p):
    order = list(range(p.ncols))
    return next(plan for _, plan in auto._plans(p, order))


def dp(p):
    """Exact minimum by tropidist's dense Rank DP in the given column order."""
    return auto.dp_distance(p, list(range(p.ncols)))[0]
