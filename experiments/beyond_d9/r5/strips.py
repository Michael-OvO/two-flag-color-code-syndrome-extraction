"""The three ways a distance-d patch sits inside D_{d+2}.

  H: D_d itself (same coordinates); the strip lies along the hypotenuse.
  T: the mirror patch Dbar_d translated by (0, -1); the strip lies along the top leg.
  R: the mirror patch Dbar_d translated by (-1, 0); the strip lies along the right leg.
For each embedding: phi (small qubit -> big qubit), the image A, the boundary row r0 (image qubits that lie
in more faces of the big code than of the small one), the straddling faces, and the restriction map.
"""
from __future__ import annotations
import numpy as np
from family import get

SHIFT = {"H": (False, (0, 0)), "T": (True, (0, -10)), "R": (True, (-10, 0))}


class Strip:
    def __init__(self, d, side, big_mirror=False):
        mirror, (dx, dy) = SHIFT[side]
        self.d, self.side = d, side
        # big_mirror: the big code is the mirror patch Dbar_{d+2}; then everything is reflected
        self.small = get(d, mirror != big_mirror)
        self.big = get(d + 2, big_mirror)
        if big_mirror:
            dx, dy = dy, dx
        S, Bg = self.small, self.big
        self.phi = [Bg.index[(x + dx, y + dy)] for (x, y) in S.xy]   # KeyError if not a sub-patch
        self.A = sorted(self.phi)
        inA = set(self.A)
        self.new = [q for q in range(Bg.n) if q not in inA]
        img = lambda c: frozenset(self.phi[q] for q in c)
        small_faces = [img(c) for c in S.checks]
        big_faces = [frozenset(c) for c in Bg.checks]
        # every small face is a big face or the A-part of a big face
        self.face_of = []   # small face index -> big face index
        for sf in small_faces:
            cands = [t for t, bf in enumerate(big_faces) if sf <= bf and (bf & inA) == sf]
            assert len(cands) == 1, (d, side, sorted(sf), cands)
            self.face_of.append(cands[0])
        self.cut_small = [t for t, sf in enumerate(small_faces) if sf != big_faces[self.face_of[t]]]   # small faces that grow
        covered = set(self.face_of)
        # big faces not coming from a small face: entirely new, or straddling (they meet A)
        self.extra = [t for t in range(Bg.r) if t not in covered]
        self.straddle = [t for t in self.extra if big_faces[t] & inA]
        nb_small = {self.phi[q]: len(S.qfaces[q]) for q in range(S.n)}
        self.r0 = sorted(q for q in self.A if len(Bg.qfaces[q]) > nb_small[q])
        self.maskA = sum(1 << q for q in self.A)
        self.mask_r0 = sum(1 << q for q in self.r0)
        self.small_masks_big = [sum(1 << self.phi[q] for q in c) for c in S.checks]   # small checks in big numbering
        self.straddle_masks = [Bg.masks[t] for t in self.straddle]
        # path structure of r0: order along the side, consecutive qubits share exactly one small face
        r0set = set(self.r0)
        adj = {q: set() for q in self.r0}
        self.r0_faces = []
        for t, m in enumerate(self.small_masks_big):
            qs = [q for q in self.r0 if m >> q & 1]
            if qs:
                self.r0_faces.append((t, qs))
        self.path_ok = all(len(qs) == 2 for _, qs in self.r0_faces) and len(self.r0_faces) == len(self.r0) - 1

    # ---- on bitmask ints in big numbering
    def to_big(self, y_small: int) -> int:
        out = 0
        q = 0
        while y_small:
            if y_small & 1:
                out |= 1 << self.phi[q]
            y_small >>= 1
            q += 1
        return out

    def in_L_small(self, y: int) -> bool:
        return (y & ~self.maskA) == 0 and y.bit_count() % 2 == 1 and all((y & m).bit_count() % 2 == 0 for m in self.small_masks_big)

    def v(self, y: int) -> int:
        """number of straddling big faces violated by y (y supported on A)"""
        return sum((y & m).bit_count() & 1 for m in self.straddle_masks)

    def restrict(self, yp: int):
        """All y in L(small) (big numbering) that agree with yp on A minus r0."""
        a = yp & self.maskA & ~self.mask_r0
        sols = []
        r0 = self.r0
        for bits in range(1 << len(r0)):
            y = a
            for k, q in enumerate(r0):
                if bits >> k & 1:
                    y |= 1 << q
            if self.in_L_small(y):
                sols.append(y)
        return sols
