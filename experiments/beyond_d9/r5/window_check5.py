"""Window lemma for the four-patch structure used in (L5): P subset P' (strip s), and the two bigger patches Q1 > P,
Q2 > P' attached along another side s'.  All faces are put in the coordinates of P' and tagged by their patch."""
import sys
from family import get
from strips import Strip, SHIFT
CAND = ((0, 0), (0, -20), (-20, 0))

def shift(st):
    S, B = st.small, st.big
    a = B.xy[st.phi[0]]; b = S.xy[0]
    return (a[0] - b[0], a[1] - b[1])

def faces_of(C, sh):
    return [frozenset((x + sh[0], y + sh[1]) for x, y in (C.xy[q] for q in c)) for c in C.checks]

def structures(d, s, bm):
    """yield, for each other side of P', (zone, star) of the 4-patch structure"""
    st = Strip(d, s, bm); P, Pp = st.small, st.big; a = shift(st)
    mP = SHIFT[s][0] != bm
    out = []
    for s2 in "HTR":            # side of P' (as a strip type for P' as small patch)
        bm2 = bm if s2 == "H" else (not bm)
        st2 = Strip(d + 2, s2, bm2); assert st2.small is Pp
        b2 = shift(st2)
        r0_2 = set(Pp.xy[q] for q in range(Pp.n) if st2.phi[q] in set(st2.r0))
        if r0_2 == set(Pp.xy[q] for q in st.new if True) & r0_2 and len(r0_2 & set(Pp.xy[q] for q in st.new)) > 2:
            continue            # this is the strip side itself (its row is the outer ladder row)
        for s1 in "HTR":        # matching side of P
            bm1 = mP if s1 == "H" else (not mP)
            st1 = Strip(d, s1, bm1); assert st1.small is P
            b1 = shift(st1)
            r0_1 = set((x + a[0], y + a[1]) for x, y in (P.xy[q] for q in range(P.n) if st1.phi[q] in set(st1.r0)))
            if not r0_1 <= r0_2: continue
            faces = [("P'", f) for f in faces_of(Pp, (0, 0))] + [("P", f) for f in faces_of(P, a)] \
                  + [("Q2", f) for f in faces_of(st2.big, (-b2[0], -b2[1]))] + [("Q1", f) for f in faces_of(st1.big, (a[0] - b1[0], a[1] - b1[1]))]
            zone = set(r0_1) | set(r0_2)
            zone |= set((x - b2[0], y - b2[1]) for x, y in (st2.big.xy[q] for q in st2.new))
            zone |= set((x + a[0] - b1[0], y + a[1] - b1[1]) for x, y in (st1.big.xy[q] for q in st1.new))
            star = {}
            for tag, f in faces:
                for p in f: star.setdefault(p, []).append((tag, f))
            out.append((s2, zone, star))
    assert len(out) == 2, (d, s, bm, [o[0] for o in out])
    return out

def rel(star, p, t):
    return frozenset((tag, frozenset((x - t[0], y - t[1]) for x, y in f)) for tag, f in star.get(p, []))

def ball2(star, z):
    out = {z}
    for _ in range(2):
        new = set(out)
        for p in out:
            for _, f in star.get(p, []): new |= f
        out = new
    return out

def check(d, s, bm):
    A = structures(d, s, bm); Bq = structures(d + 4, s, bm)
    for (s2, z0, s0), (s2b, z1, s1) in zip(A, Bq):
        assert s2 == s2b
        for z in z1:
            b = ball2(s1, z)
            if not any(all(((p[0] - t[0], p[1] - t[1]) in s0) and rel(s1, p, t) == rel(s0, (p[0] - t[0], p[1] - t[1]), (0, 0))
                           and ((p in z1) == ((p[0] - t[0], p[1] - t[1]) in z0)) for p in b) for t in CAND):
                return False
    return True

if __name__ == "__main__":
    lo, hi = int(sys.argv[1]), int(sys.argv[2])
    for s in "HTR":
        for bm in (False, True):
            res = [(d, check(d, s, bm)) for d in range(lo, hi + 1, 2)]
            print(s, "mirror", int(bm), "fails at", [d for d, ok in res if not ok], "tested", lo, "..", hi)
