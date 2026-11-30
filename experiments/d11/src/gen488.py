"""Generator of the 4.8.8 triangular color-code family used in the repo (D3, D5, D7, D9) and its
continuation to any odd d (D11, D13, ...).

Infinite pattern.  Squares sq(k, j), k >= 0, 0 <= j <= k, centred at (1/2 - j, 1/2 - (k - j)) with
vertices R (right), T (top), B (bottom), L (left).  Octagons oct(a, b) centred at (-a, -b).
Layers of qubits:
  layer 0      : R, T, B, L of sq(0, 0)
  layer 2k - 1 : for j = 0..k:  R, T of sq(k, j)        (k >= 1, size 2k + 2)
  layer 2k     : for j = 0..k:  B, L of sq(k, j)        (k >= 1, size 2k + 2)
Code of distance d = 2t + 1: layers 0 .. 2t - 2 complete, and layer 2t - 1 with one corner qubit
removed: R of sq(t, 0) if t is even, T of sq(t, t) if t is odd.  Qubits are numbered layer by layer
in the order above.  Checks (each support listed in increasing qubit order):
  squares      sq(k, j),  k <= t - 1
  octagons     oct(a, b), a, b >= 0, a + b <= t - 2
  right half   octagons (1, -b),  b even, b <= t - 1:  R sq(b,0), B sq(b,0), T sq(b+1,0), R sq(b+1,0)
  top half     octagons (-a, 1),  a odd,  a <= t - 1:  T sq(a,a), L sq(a,a), R sq(a+1,a+1), T sq(a+1,a+1)
  hypotenuse   half octagons (-a, -b), a + b = t - 1:  B, L of sq(t-1, a), T of sq(t, a), R of sq(t, a+1)
The vertices of oct(a, b), s = a + b, are
  B sq(s,a), L sq(s,a), T sq(s+1,a), R sq(s+1,a+1), L sq(s+1,a), B sq(s+1,a+1), R sq(s+2,a+1), T sq(s+2,a+1).
"""
from __future__ import annotations
import sys


def build(d: int, row_order: str = "repo"):
    assert d % 2 == 1 and d >= 3
    t = (d - 1) // 2
    idx: dict[tuple[int, int, str], int] = {}
    n = 0

    def add(k, j, v):
        nonlocal n
        idx[(k, j, v)] = n
        n += 1

    for v in "RTBL":
        add(0, 0, v)
    for k in range(1, t):
        for j in range(k + 1):
            add(k, j, "R"); add(k, j, "T")
        for j in range(k + 1):
            add(k, j, "B"); add(k, j, "L")
    removed = (t, 0, "R") if t % 2 == 0 else (t, t, "T")
    for j in range(t + 1):
        for v in "RT":
            if (t, j, v) != removed:
                add(t, j, v)
    Q = lambda k, j, v: idx[(k, j, v)]
    rows = {}  # name -> support
    for k in range(t):
        for j in range(k + 1):
            rows[("sq", k, j)] = [Q(k, j, v) for v in "RTBL"]
    def octv(a, b):
        s = a + b
        return [(s, a, "B"), (s, a, "L"), (s + 1, a, "T"), (s + 1, a + 1, "R"),
                (s + 1, a, "L"), (s + 1, a + 1, "B"), (s + 2, a + 1, "R"), (s + 2, a + 1, "T")]
    for s in range(t - 1):
        for a in range(s + 1):
            rows[("oct", a, s - a)] = [Q(*v) for v in octv(a, s - a)]
    for b in range(0, t, 2):
        rows[("right", b)] = [Q(b, 0, "R"), Q(b, 0, "B"), Q(b + 1, 0, "T"), Q(b + 1, 0, "R")]
    for a in range(1, t, 2):
        rows[("top", a)] = [Q(a, a, "T"), Q(a, a, "L"), Q(a + 1, a + 1, "R"), Q(a + 1, a + 1, "T")]
    for a in range(t):
        b = t - 1 - a
        rows[("hyp", a, b)] = [Q(*v) for v in octv(a, b)[:4]]
    for k in rows:
        assert rows[k] == sorted(rows[k]) or k[0] in ("right", "top", "sq"), (k, rows[k])
        rows[k] = tuple(sorted(rows[k]))
    return n, rows, idx


# Row order.  The repo's row order is historical (hand-written in baseline/src/lib/flags.h) and is not
# monotone in any coordinate.  D11 keeps the D9 order for the 24 faces that D9 already has (the four D9
# hypotenuse half-octagons become full octagons in place, exactly as D7 -> D9 did) and appends the new
# faces: squares sq(4, j) (j ascending), the right half-octagon (1, -4), the hypotenuse halves (a ascending).
D9_ORDER = [("sq", 0, 0), ("right", 0), ("oct", 0, 0), ("sq", 1, 0), ("oct", 0, 1), ("sq", 1, 1), ("oct", 1, 0),
            ("top", 1), ("sq", 2, 1), ("sq", 2, 0), ("right", 2), ("sq", 2, 2), ("oct", 0, 2), ("oct", 1, 1),
            ("oct", 2, 0), ("sq", 3, 0), ("sq", 3, 2), ("sq", 3, 1), ("sq", 3, 3), ("hyp", 0, 3), ("hyp", 2, 1),
            ("hyp", 1, 2), ("hyp", 3, 0), ("top", 3)]


def d11_rows():
    n, rows, idx = build(11)
    order = []
    for name in D9_ORDER:
        if name[0] == "hyp":
            name = ("oct", name[1], name[2])
        order.append(name)
    order += [("sq", 4, j) for j in range(5)] + [("right", 4)] + [("hyp", a, 4 - a) for a in range(5)]
    assert sorted(order) == sorted(rows), "row order does not cover the faces"
    return n, [rows[k] for k in order], order


if __name__ == "__main__":
    sys.path.insert(0, sys.argv[1]) if len(sys.argv) > 1 else None
    from twoflag.codes import SUPPORTS
    for d in (3, 5, 7, 9):
        n, rows, _ = build(d)
        rn, rrows = SUPPORTS[d]
        same_set = sorted(rows.values()) == sorted(rrows)
        print(f"d={d}: n={n} (repo {rn}), faces={len(rows)} (repo {len(rrows)}), supports identical as a set of rows: {same_set}")
        assert n == rn and same_set
    n9, rows9, _ = build(9)
    assert [rows9[k] for k in D9_ORDER] == list(SUPPORTS[9][1]), "D9_ORDER does not reproduce the repo's D9 row order"
    print("D9_ORDER reproduces the repo's D9 rows in order: True")
    n, rows, order = d11_rows()
    print(f"d=11: n={n}, rows={len(rows)}, weight-8 rows={[i for i, r in enumerate(rows) if len(r) == 8]}")
    for i, (r, name) in enumerate(zip(rows, order)):
        print(i, name, r)
