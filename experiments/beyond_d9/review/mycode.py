"""Referee's own generator of the triangular 4.8.8 patch D_d, written from the text of
experiments/beyond_d9/README.md section 1 (not importing repo code)."""
O = {0: (5, 2), 1: (2, 5), 2: (5, -2), 3: (-2, 5), 4: (2, -5), 5: (-5, 2), 6: (-2, -5), 7: (-5, -2)}

def octv(i, j, k):
    return (10 * i + O[k][0], 10 * j + O[k][1])

def build(d):
    assert d % 2 == 1 and d >= 3
    L = (d - 3) // 2
    F = []   # (kind, centre, vertex list)
    for i in range(-L, 1):
        for j in range(-L, 1):
            row = -(i + j)
            if row <= L - 1:
                F.append(("oct", (i, j), [octv(i, j, k) for k in range(8)]))
            if row == L:
                F.append(("hyp", (i, j), [octv(i, j, k) for k in (0, 1, 2, 3)]))
            if row <= L:
                c = (10 * i + 5, 10 * j + 5)
                F.append(("sq", (i, j), [(c[0], c[1] - 3), (c[0] - 3, c[1]), (c[0] + 3, c[1]), (c[0], c[1] + 3)]))
    for j in range(-L, 1):
        if j % 2 == 0:
            F.append(("rgt", (1, j), [octv(1, j, k) for k in (3, 5, 7, 6)]))
    for i in range(-L, 0):
        if i % 2 == 1:
            F.append(("top", (i, 1), [octv(i, 1, k) for k in (2, 4, 6, 7)]))
    pts = sorted({v for _, _, vs in F for v in vs}, key=lambda p: (-(p[0] + p[1]), -p[0]))
    idx = {p: q for q, p in enumerate(pts)}
    checks = [tuple(idx[v] for v in vs) for _, _, vs in F]
    return dict(d=d, L=L, xy=pts, faces=F, checks=checks, kinds=[f[0] for f in F], centres=[f[1] for f in F],
                n=len(pts), blocks=[t for t, f in enumerate(F) if f[0] == "oct"])

def rank2(rows):
    piv = {}
    for v in rows:
        while v:
            h = v.bit_length() - 1
            if h in piv: v ^= piv[h]
            else: piv[h] = v; break
    return len(piv)

def write(C, path, order_key):
    """dump for the C++ tools; qubits renumbered by order_key(x,y)."""
    perm = sorted(range(C["n"]), key=lambda q: order_key(C["xy"][q]))
    rk = {q: i for i, q in enumerate(perm)}
    with open(path, "w") as f:
        f.write(f"{C['d']} {C['n']} {len(C['checks'])}\n")
        for c, k in zip(C["checks"], C["kinds"]):
            f.write(f"{1 if k == 'oct' else 0} {len(c)} " + " ".join(str(rk[q]) for q in c) + "\n")
    return perm
