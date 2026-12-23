import sys, itertools
sys.path.insert(0, "../../../..")
from mycode import build, rank2, O
from twoflag import codes
for d in (3, 5, 7, 9, 11):
    C = build(d); n, rows = codes.SUPPORTS[d]
    mine8 = sorted(c for c in C["checks"] if len(c) == 8); ref8 = sorted(tuple(r) for r in rows if len(r) == 8)
    mine4 = sorted(tuple(sorted(c)) for c in C["checks"] if len(c) == 4); ref4 = sorted(tuple(sorted(r)) for r in rows if len(r) == 4)
    print(d, "n", C["n"], n, "w8 exact tuples equal", mine8 == ref8, "w4 sets equal", mine4 == ref4, len(mine8), len(mine4))
for d in range(3, 35, 2):
    C = build(d); n = C["n"]; L = C["L"]
    masks = [sum(1 << q for q in c) for c in C["checks"]]
    assert all(len(set(c)) == len(c) for c in C["checks"])
    comm = all((a & b).bit_count() % 2 == 0 for a in masks for b in masks)
    r = rank2(masks)
    deg = [0] * n
    for c in C["checks"]:
        for q in c: deg[q] += 1
    # region characterisation: Q = tiling vertices with x<10, y<10, x+y>-10L
    reg = set()
    for i in range(-L - 2, 3):
        for j in range(-L - 2, 3):
            for k in range(8):
                x, y = 10 * i + O[k][0], 10 * j + O[k][1]
                if x < 10 and y < 10 and x + y > -10 * L: reg.add((x, y))
    # every qubit in exactly 1 block-or-nothing? count octagon (block) memberships
    bl = [0] * n
    for t in C["blocks"]:
        for q in C["checks"][t]: bl[q] += 1
    from collections import Counter
    print(f"d={d} n={n} formula={(d*d+2*d-1)//2} r={len(masks)} rank={r} k={n-2*r} commute={comm} "
          f"deg={dict(Counter(deg))} region_ok={reg == set(C['xy'])} blocks={len(C['blocks'])} blockdeg={dict(Counter(bl))} "
          f"w={dict(Counter(len(c) for c in C['checks']))}")
