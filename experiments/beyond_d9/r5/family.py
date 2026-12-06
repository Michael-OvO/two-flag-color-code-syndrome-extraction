"""General triangular 4.8.8 colour code D_d (d odd >= 3), built from the tiling.

Octagons are centred at integer points (i, j); vertex k (local index k) of the
octagon (i, j) is at 10*(i, j) + OFF[k].  Faces of D_d, with L = (d - 3) / 2:
  oct(i,j)   i,j <= 0, i+j >= -(L-1)   all eight vertices, in local order 0..7
  hyp(i,j)   i,j <= 0, i+j == -L       vertices 0,1,2,3      (hypotenuse half octagons)
  sq(i,j)    i,j <= 0, i+j >= -L       square centred at 10*(i,j)+(5,5)
  rgt(1,j)   j even, -L <= j <= 0      vertices 3,5,7,6 of oct (1,j)   (right leg)
  top(i,1)   i odd,  -L <= i <  0      vertices 2,4,6,7 of oct (i,1)   (top leg)
Qubits are numbered by anti-diagonal rows (x+y descending, then x descending).
"""
from __future__ import annotations
from functools import lru_cache

OFF = ((5, 2), (2, 5), (5, -2), (-2, 5), (2, -5), (-5, 2), (-2, -5), (-5, -2))


def vert(i, j, k):
    return (10 * i + OFF[k][0], 10 * j + OFF[k][1])


class Code:
    def __init__(self, d, mirror=False):
        assert d % 2 == 1 and d >= 3
        self.d = d
        L = (d - 3) // 2
        self.L = L
        faces = []  # (kind, (i,j), [vertex coords in listed order])
        for i in range(0, -L - 1, -1):
            for j in range(0, -L - 1, -1):
                s = i + j
                if s >= -(L - 1):
                    faces.append(("oct", (i, j), [vert(i, j, k) for k in range(8)]))
                elif s == -L:
                    faces.append(("hyp", (i, j), [vert(i, j, k) for k in (0, 1, 2, 3)]))
                if s >= -L:
                    faces.append(("sq", (i, j), [vert(i, j, 0), vert(i, j, 1), vert(i + 1, j, 3), vert(i, j + 1, 2)]))
        for j in range(0, -L - 1, -2):
            faces.append(("rgt", (1, j), [vert(1, j, k) for k in (3, 5, 7, 6)]))
        for i in range(-1, -L - 1, -2):
            faces.append(("top", (i, 1), [vert(i, 1, k) for k in (2, 4, 6, 7)]))
        if mirror:  # reflect (x, y) -> (y, x): a different patch of the same tiling (legs swapped)
            # local index map under the reflection: vertex offset (a, b) -> (b, a)
            refl = {OFF[k]: k for k in range(8)}
            rl = [refl[(OFF[k][1], OFF[k][0])] for k in range(8)]  # rl[k] = local index of the image of k
            self.refl_local = rl
            new = []
            for kind, (i, j), vs in faces:
                vs2 = [(y, x) for (x, y) in vs]
                if kind == "oct":  # relist in the local order of the image octagon (j, i)
                    vs2 = [vert(j, i, k) for k in range(8)]
                new.append((kind, (j, i), vs2))
            faces = new
        pts = sorted({v for _, _, vs in faces for v in vs}, key=lambda p: (-(p[0] + p[1]), -p[0]))
        self.xy = pts
        self.index = {p: q for q, p in enumerate(pts)}
        self.n = len(pts)
        self.faces = faces
        self.checks = [tuple(self.index[v] for v in vs) for _, _, vs in faces]
        self.kinds = [k for k, _, _ in faces]
        self.centers = [c for _, c, _ in faces]
        self.r = len(self.checks)
        self.masks = [sum(1 << q for q in c) for c in self.checks]
        self.blocks = [t for t, k in enumerate(self.kinds) if k == "oct"]
        self.block_pos = {self.centers[t]: t for t in self.blocks}
        self.qfaces = [[] for _ in range(self.n)]
        for t, c in enumerate(self.checks):
            for q in c:
                self.qfaces[q].append(t)

    def syndrome(self, x: int) -> int:
        s = 0
        for t, m in enumerate(self.masks):
            s |= ((x & m).bit_count() & 1) << t
        return s

    def embed(self, check: int, E: int) -> int:
        out = 0
        for k, q in enumerate(self.checks[check]):
            if E >> k & 1:
                out |= 1 << q
        return out

    def sides(self):
        """Boundary qubits (in exactly two faces, or one = corner)."""
        return [q for q in range(self.n) if len(self.qfaces[q]) <= 2]


@lru_cache(maxsize=None)
def get(d, mirror=False):
    return Code(d, mirror)


def gf2_rank(rows):
    basis = {}
    for v in rows:
        while v:
            h = v.bit_length() - 1
            if h in basis:
                v ^= basis[h]
            else:
                basis[h] = v
                break
    return len(basis)
