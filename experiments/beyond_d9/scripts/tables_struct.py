import numpy as np, itertools
T = np.load("T.npy").astype(np.int64)
E = np.arange(256)
pc = np.array([bin(x).count("1") for x in range(256)])
def act(sigma):
    out = np.zeros(256, dtype=np.int64)
    for i, s in enumerate(sigma):
        out |= ((E >> i) & 1) << s
    return out
def stab(A):
    return [p for p in itertools.permutations(range(8)) if np.array_equal(A[act(p)], A)]
def orbits(G):
    seen = set(); out = []
    for i in range(8):
        if i in seen: continue
        o = sorted({g[i] for g in G}); out.append(o); seen |= set(o)
    return out
CYC = (0, 1, 3, 5, 7, 6, 4, 2)   # N..: local labels around the octagon
names = {0: "E+", 2: "E-", 1: "N+", 3: "N-", 5: "W+", 7: "W-", 4: "S+", 6: "S-"}
for ty in (0, 1):
    G = stab(T[ty])
    print(f"T{ty}: stabiliser order {len(G)}, point orbits {orbits(G)}")
    # try: s is a function of (|E ∩ O| for point orbits O)?
    O = orbits(G)
    sig = {}
    ok = True
    for X in range(256):
        key = tuple(sum(X >> i & 1 for i in o) for o in O)
        if sig.setdefault(key, T[ty][X]) != T[ty][X]: ok = False
    print("   function of orbit intersection sizes only:", ok)
    # orbits of patterns mod complement
    seen = np.zeros(256, bool); rows = []
    acts = [act(g) for g in G]
    for X in range(256):
        if seen[X]: continue
        orb = set(int(a[X]) for a in acts); orb |= {255 - x for x in orb}
        for x in orb: seen[x] = True
        rep = min(orb, key=lambda x: (pc[x], x))
        rows.append((pc[rep], int(T[ty][rep]), len(orb), rep))
    rows.sort()
    print("   pattern orbits (under stabiliser and complement): |E|, savings, orbit size, representative (local indices)")
    for w, s, sz, rep in rows:
        print(f"     |E|={w} s={s} size={sz:3d} rep={[i for i in range(8) if rep >> i & 1]}")
# explicit small-weight structure: which pairs/triples/quads have which savings in T1
for ty in (0, 1, 3):
    print(f"T{ty}: weight-3 patterns with savings 1 (bad triples): {sum(1 for X in range(256) if pc[X]==3 and T[ty][X]==1)} of 56; "
          f"weight-4 with savings 4: {sum(1 for X in range(256) if pc[X]==4 and T[ty][X]==4)}, savings 2: {sum(1 for X in range(256) if pc[X]==4 and T[ty][X]==2)} of 70; "
          f"weight-2 savings: {sorted(set(int(T[ty][X]) for X in range(256) if pc[X]==2))}; weight-1: {sorted(set(int(T[ty][X]) for X in range(256) if pc[X]==1))}")
    print("    savings-4 quadruples:", [[i for i in range(8) if X >> i & 1] for X in range(256) if pc[X] == 4 and T[ty][X] == 4 and X < 255 - X])
