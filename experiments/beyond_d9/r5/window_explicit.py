"""Explicit windows: H: c=y-x, W1={c<=0} via (0,-20), W2={c>=0} via (-20,0);  T: c=-x, W1={c<=40} via (0,0), W2={c>=40} via (-20,0);
R: c=-y, W1={c<=40} via (0,0), W2={c>=40} via (0,-20).  For every zone point of the (d+4)-structure in W_i, the whole face-distance-2 ball
is the t_i-translate of the corresponding ball of the d-structure (faces of P' and of P, zone status).  Also the converse (surjectivity):
every zone point p of the d-structure with c(p)<=thr-c(t1) has p+t1 in the zone of d+4, and likewise for t2."""
import sys
from window_check import structure, rel, TR
COORD = {"H": lambda p: p[1] - p[0], "T": lambda p: -p[0], "R": lambda p: -p[1]}
THR = {"H": 0, "T": 40, "R": 40}
def run(d, side):
    z0, w10, w20, s0 = structure(d, side, False); z1, w11, w21, s1 = structure(d + 4, side, False)
    c = COORD[side]; thr = THR[side]; t1, t2 = TR[side]
    def ball2(z):
        o = {z}
        for _ in range(2):
            n = set(o)
            for p in o:
                for _, f in s1.get(p, []): n |= f
            o = n
        return o
    def ok(z, t):
        return all(((p[0]-t[0], p[1]-t[1]) in w20) and rel(s1, p, t) == rel(s0, (p[0]-t[0], p[1]-t[1]), (0, 0)) and ((p in z1) == ((p[0]-t[0], p[1]-t[1]) in z0)) for p in ball2(z))
    for z in z1:
        if c(z) <= thr and not ok(z, t1): return False
        if c(z) >= thr and not ok(z, t2): return False
    for p in z0:
        if c(p) + c(t1) <= thr and (p[0]+t1[0], p[1]+t1[1]) not in z1: return False
        if c(p) + c(t2) >= thr and (p[0]+t2[0], p[1]+t2[1]) not in z1: return False
    return True
lo, hi = int(sys.argv[1]), int(sys.argv[2])
for side in "HTR":
    print(side, "explicit windows fail at", [d for d in range(lo, hi + 1, 2) if not run(d, side)], "tested", lo, "..", hi)
