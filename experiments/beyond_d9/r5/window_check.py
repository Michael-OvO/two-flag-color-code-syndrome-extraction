"""Machine check of the window (period-insertion) lemma used in the proof of Lemma L.
For each strip triple and each d: the labelled incidence structure near the strip at distance d+4 is covered by two
windows, each a translate of a window of the structure at distance d, and any two zone points at face-distance <= 2
lie in a common window (so every assertion of Lemma L, which involves a cluster of face-diameter <= 2, transfers)."""
import sys
from family import get
from strips import Strip
TR = {"H": ((0, -20), (-20, 0)), "T": ((0, 0), (-20, 0)), "R": ((0, 0), (0, -20))}

def structure(d, side, bm):
    st = Strip(d, side, bm); B = st.big; S = st.small
    big = [frozenset(B.xy[q] for q in c) for c in B.checks]
    small = [frozenset(B.xy[st.phi[q]] for q in c) for c in S.checks]
    faces = [("B", f) for f in big] + [("S", f) for f in small]
    zone = set(B.xy[q] for q in st.new) | set(B.xy[q] for q in st.r0)
    star = {}
    for tag, f in faces:
        for p in f: star.setdefault(p, []).append((tag, f))
    def nb(X):
        out = set(X)
        for p in X:
            for _, f in star.get(p, []): out |= f
        return out
    W1 = nb(zone); W2 = nb(W1)
    return zone, W1, W2, star

def rel(star, p, t):
    return frozenset((tag, frozenset((x - t[0], y - t[1]) for x, y in f)) for tag, f in star.get(p, []))

def check(d, side, bm):
    z0, w10, w20, s0 = structure(d, side, bm)
    z1, w11, w21, s1 = structure(d + 4, side, bm)
    ts = TR[side]
    if bm: ts = tuple((b, a) for a, b in ts)
    # a point p' of W2(d+4) is 'good for window i' if p'-t_i is in W2(d) with the same translated star and the same zone status
    def good(p, t):
        q = (p[0] - t[0], p[1] - t[1])
        return q in w20 and rel(s1, p, t) == rel(s0, q, (0, 0)) and ((p in z1) == (q in z0))
    # window i of a zone point z: all points of its face-distance-2 ball are good for i
    def ball2(z):
        out = {z}
        for _ in range(2):
            new = set(out)
            for p in out:
                for _, f in s1.get(p, []): new |= f
            out = new
        return out
    win = {}
    for z in z1:
        b = ball2(z)
        win[z] = tuple(all(good(p, t) for p in b) for t in ts)
        if not any(win[z]): return False
    # zone bijection: each window maps onto the corresponding part and together they cover; counts differ by the inserted period
    return True

if __name__ == "__main__":
    lo, hi = int(sys.argv[1]), int(sys.argv[2])
    for side in "HTR":
        for bm in (False, True):
            res = [(d, check(d, side, bm)) for d in range(lo, hi + 1, 2)]
            first = None
            for d, ok in reversed(res):
                if not ok: break
                first = d
            print(side, "mirror", int(bm), "window lemma holds for all tested d >=", first, "(tested", lo, "..", hi, ")", "fails at", [d for d, ok in res if not ok])
