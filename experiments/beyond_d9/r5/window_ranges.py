import sys
from window_check import structure, rel, TR
COORD = {"H": lambda p: p[1] - p[0], "T": lambda p: -p[0], "R": lambda p: -p[1]}
def ranges(d, side):
    z0, w10, w20, s0 = structure(d, side, False); z1, w11, w21, s1 = structure(d + 4, side, False)
    c = COORD[side]; out = []
    def ball2(z):
        o = {z}
        for _ in range(2):
            n = set(o)
            for p in o:
                for _, f in s1.get(p, []): n |= f
            o = n
        return o
    for t in TR[side]:
        ok = {}
        for z in z1:
            ok[z] = all(((p[0]-t[0], p[1]-t[1]) in w20) and rel(s1, p, t) == rel(s0, (p[0]-t[0], p[1]-t[1]), (0, 0)) and ((p in z1) == ((p[0]-t[0], p[1]-t[1]) in z0)) for p in ball2(z))
        good = sorted(c(z) for z in z1 if ok[z]); badc = sorted(c(z) for z in z1 if not ok[z])
        out.append((t, good[0], good[-1], badc[0] if badc else None, badc[-1] if badc else None))
    allc = sorted(c(z) for z in z1)
    return allc[0], allc[-1], out
for side in "HTR":
    for d in (15, 17, 19, 21, 29):
        print(side, d, "L=%d" % ((d - 3) // 2), ranges(d, side))
