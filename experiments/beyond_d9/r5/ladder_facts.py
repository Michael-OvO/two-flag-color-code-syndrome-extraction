"""Base facts used in the gluing argument for Lemma L (strips H,T,R into D_{d+2}), for lo <= d <= hi:
 (a) the path q_0..q_{d-1} of r0 is strictly monotone in the side coordinate c;
 (b) the chain of plaquettes P_1..P_{d+1} is strictly monotone in the centroid coordinate;
 (c) the middle window M (H: -20 < c <= 20; T,R: 20 < c <= 40) contains exactly 4 points of r0 and 4 points u;
 (d) the two ends of the path, the four end qubits of the ladder and the exceptional straddling face lie entirely in
     c < lower end of the closed middle range or entirely in c > upper end (so they are seen by exactly one window)."""
import sys
from strips import Strip
from strip_exhaustive import ladder
COORD = {"H": lambda p: p[1] - p[0], "T": lambda p: -p[0], "R": lambda p: -p[1]}
MID = {"H": (-20, 20), "T": (20, 40), "R": (20, 40)}
def facts(d, side):
    st = Strip(d, side, False); B = st.big; c = lambda q: COORD[side](B.xy[q]); lo, hi = MID[side]
    # (a)
    nb = {q: [] for q in st.r0}
    for t, (a, b) in st.r0_faces: nb[a].append(b); nb[b].append(a)
    ends = [q for q in st.r0 if len(nb[q]) == 1]; assert len(ends) == 2
    path = [min(ends, key=c)]
    while len(path) < d:
        path.append([b for b in nb[path[-1]] if len(path) < 2 or b != path[-2]][0])
    assert all(c(path[i]) < c(path[i + 1]) for i in range(d - 1)), "a"
    # (b)
    U, G, col, end_us = ladder(st); N = set(st.new); A = set(st.A)
    plaq = [set(B.checks[t]) for t in st.extra if not (set(B.checks[t]) & A)] + [set(q for q in B.checks[st.face_of[t]] if q in N) for t in st.cut_small]
    cen = sorted(sum(c(q) for q in p) for p in plaq)
    assert len(set(cen)) == len(cen) == d + 1, "b"
    order = sorted(plaq, key=lambda p: sum(c(q) for q in p))
    assert all(len(order[i] & order[i + 1]) == 2 for i in range(d)) and all(not (order[i] & order[j]) for i in range(d + 1) for j in range(i + 2, d + 1)), "b2"
    # (c)
    assert sum(1 for q in st.r0 if lo < c(q) <= hi) == 4, "c1"
    assert sum(1 for u in col if lo < c(u) <= hi) == 4, "c2"
    # (d)
    exc = [(Uk, Gk) for Uk, Gk in zip(U, G) if len(Uk) != len(Gk)]; assert len(exc) == 1
    special = [[ends[0]], [ends[1]]] + [[q] for q in N if sum(q in p for p in plaq) == 1] + [exc[0][0] + exc[0][1]]
    for S in special:
        cs = [c(q) for q in S]
        assert max(cs) < lo or min(cs) > hi, ("d", S)
    return True
lo, hi = int(sys.argv[1]), int(sys.argv[2])
for side in "HTR":
    bad = []
    for d in range(lo, hi + 1, 2):
        try: facts(d, side)
        except AssertionError as e: bad.append((d, str(e)))
    print(side, "facts (a)-(d) fail at", bad, "tested", lo, "..", hi)
