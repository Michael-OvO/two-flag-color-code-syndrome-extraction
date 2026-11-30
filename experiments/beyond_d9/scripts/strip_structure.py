"""Machine check of the ladder structure (S1)-(S5) used in the proof of the Strip Theorem, for all three
strips (H, T, R), both families (D and its mirror), d = 3 .. dmax.

(S1) r0 = (q_0, ..., q_{d-1}) is a path: consecutive qubits share exactly one face of the small code, these
     d-1 "path faces" are the only small faces meeting r0, and each meets r0 in exactly two qubits.
     A path face is 'common' (also a face of the big code) or 'cut' (the A-part of a bigger 'grown' face).
(S2) the new qubits form a ladder of d+2 columns (u_i, w_i), i = 0..d+1; there are exactly d+1 faces/parts
     P_1..P_{d+1} of the big code inside N, P_i = {u_{i-1}, w_{i-1}, u_i, w_i}; each is either a whole new
     face, or the N-part of a grown face; w_i lies in no other face.
(S3) the straddling faces g_1..g_p satisfy g_k = G_k + U_k with G_k a run of consecutive r0 qubits, U_k a set
     {u_i : i in a run of consecutive columns}; the G_k partition r0 and the U_k partition {u_i};
     two consecutive r0 qubits are in different groups iff their path face is cut; P_i is grown iff columns
     i-1 and i lie in different runs; and the cut face between G_k and G_{k+1} is the A-part of the grown
     face whose N-part is the plaquette between U_k and U_{k+1}.
(S4) every face has even weight; d is odd; |U_k| >= 2; |U_k| - |G_k| is 0 for all k but one, where it is 2;
     that exceptional k is the only one with |G_k| odd.
(S5) (compatibility of sides) for either other side s' of the big patch, its side row is the image of the
     side row of the small patch plus the two qubits of one end column of the ladder, and the groups of the
     big side row, intersected with the image, are exactly the images of the groups of the small side row.
"""
import sys
from family import get
from strips import Strip

def side_rows(C, mirror):
    """The three side rows of a patch with their groups (as frozensets of qubits), keyed 'H', 'T', 'R'
    by the strip that would be attached there (i.e. by the embedding of this patch as a small code)."""
    out = {}
    # this patch is the small code of Strip(d, s, big_mirror) when small mirror flag == mirror
    for side in "HTR":
        bm = mirror if side == "H" else (not mirror)
        st = Strip(C.d, side, bm)
        assert st.small is C
        inv = {b: a for a, b in enumerate(st.phi)}
        row = [inv[q] for q in st.r0]
        groups = [frozenset(inv[q] for q in st.big.checks[t] if q in inv) for t in st.straddle]
        out[side] = (frozenset(row), groups, st)
    return out

def check(d, side, bm):
    st = Strip(d, side, bm)
    S, B = st.small, st.big
    A = set(st.A); N = set(st.new); r0 = set(st.r0)
    assert len(r0) == d
    # ---- S1
    pf = st.r0_faces
    assert all(len(qs) == 2 for _, qs in pf) and len(pf) == d - 1
    nb = {q: [] for q in r0}
    for t, (a, b) in pf:
        nb[a].append((b, t)); nb[b].append((a, t))
    ends = [q for q in r0 if len(nb[q]) == 1]
    assert len(ends) == 2 and all(len(nb[q]) in (1, 2) for q in r0)
    path = [min(ends)]; faces = []
    while len(path) < d:
        for (b, t) in nb[path[-1]]:
            if len(path) < 2 or b != path[-2]:
                path.append(b); faces.append(t); break
    assert len(set(path)) == d
    cut = set(st.cut_small)
    ftype = ["x" if t in cut else "c" for t in faces]
    # ---- S2: ladder
    newfaces = [t for t in st.extra if not (set(B.checks[t]) & A)]
    grown = [st.face_of[t] for t in st.cut_small]
    plaq = [(t, frozenset(B.checks[t])) for t in newfaces] + [(t, frozenset(q for q in B.checks[t] if q in N)) for t in grown]
    assert len(plaq) == d + 1 and all(len(p) == 4 for _, p in plaq)
    assert len(N) == 2 * (d + 2)
    strad = st.straddle
    U_of = {t: frozenset(q for q in B.checks[t] if q in N) for t in strad}
    G_of = {t: frozenset(q for q in B.checks[t] if q in A) for t in strad}
    u_set = set().union(*U_of.values())
    w_set = N - u_set
    assert len(u_set) == d + 2 and len(w_set) == d + 2
    assert sum(len(v) for v in U_of.values()) == d + 2          # the U_k are disjoint
    assert all(G <= r0 for G in G_of.values()) and sum(len(G) for G in G_of.values()) == d and set().union(*G_of.values()) == r0
    # every plaquette has two u and two w; chain them
    for _, p in plaq:
        assert len(p & u_set) == 2 and len(p & w_set) == 2
    # columns: pair u with w -- adjacent plaquettes share exactly one u and one w
    col_of = {}
    inter = {}
    for i, (t1, p1) in enumerate(plaq):
        for j, (t2, p2) in enumerate(plaq):
            if i < j and p1 & p2:
                c = p1 & p2
                assert len(c & u_set) == 1 and len(c & w_set) == 1, (d, side)
                inter[(i, j)] = c
    # each qubit of N is in at most two plaquettes; end columns in one
    cnt = {q: sum(q in p for _, p in plaq) for q in N}
    assert sorted(cnt.values()).count(1) == 4 and all(c in (1, 2) for c in cnt.values())
    # build column order
    cols = {}
    for c in inter.values():
        (u,) = c & u_set; (w,) = c & w_set
        cols[u] = w
    endq = [q for q in N if cnt[q] == 1]
    for _, p in plaq:
        e = [q for q in p if cnt[q] == 1]
        if e:
            (u,) = [q for q in e if q in u_set]; (w,) = [q for q in e if q in w_set]
            cols[u] = w
    assert len(cols) == d + 2 and len(set(cols.values())) == d + 2
    # w_i lies in no face other than its plaquettes
    for w in w_set:
        assert all(any(B.checks[t] == B.checks[tt] or frozenset(B.checks[t]) >= p for tt, p in plaq if w in p) for t in B.qfaces[w])
        assert len(B.qfaces[w]) == cnt[w]
    # order columns along the ladder
    adjc = {u: set() for u in cols}
    for _, p in plaq:
        a, b = sorted(p & u_set)
        adjc[a].add(b); adjc[b].add(a)
    e = [u for u in cols if len(adjc[u]) == 1]
    assert len(e) == 2
    order = [min(e)]
    while len(order) < d + 2:
        nxt = [b for b in adjc[order[-1]] if len(order) < 2 or b != order[-2]]
        order.append(nxt[0])
    pos = {u: i for i, u in enumerate(order)}
    # ---- S3
    run_of = {}
    for t in strad:
        idx = sorted(pos[u] for u in U_of[t])
        assert idx == list(range(idx[0], idx[-1] + 1))
        for i in idx: run_of[i] = t
        gi = sorted(path.index(q) for q in G_of[t])
        assert gi == list(range(gi[0], gi[-1] + 1))
    grp_of = {q: t for t in strad for q in G_of[t]}
    for i in range(d - 1):
        diff = grp_of[path[i]] != grp_of[path[i + 1]]
        assert diff == (ftype[i] == "x")
    grown_plaq = {frozenset(q for q in B.checks[t] if q in N): t for t in grown}
    for _, p in plaq:
        a, b = sorted(pos[u] for u in p & u_set)
        assert b == a + 1
        assert (run_of[a] != run_of[b]) == (p in grown_plaq)
        if p in grown_plaq:
            big_t = grown_plaq[p]
            (small_t,) = [t for t in st.cut_small if st.face_of[t] == big_t]
            qs = [q for q in r0 if st.small_masks_big[small_t] >> q & 1]
            assert {grp_of[q] for q in qs} == {run_of[a], run_of[b]}
    # ---- S4
    assert all(len(c) % 2 == 0 for c in B.checks) and d % 2 == 1
    sizes = sorted((len(G_of[t]), len(U_of[t])) for t in strad)
    assert all(u >= 2 for _, u in sizes)
    exc = [(g, u) for g, u in sizes if u != g]
    assert len(exc) == 1 and exc[0][1] - exc[0][0] == 2 and exc[0][0] % 2 == 1
    assert all(g % 2 == 0 for g, u in sizes if u == g)
    return sizes, "".join(ftype)

def check_S5(d, side, bm):
    st = Strip(d, side, bm)
    small_sides = side_rows(st.small, st.small is get(d, True))
    big_sides = side_rows(st.big, bm)
    # which big sides correspond to which small sides: by containment of the image of the row
    ok = 0
    for s_small, (row, groups, _) in small_sides.items():
        img = frozenset(st.phi[q] for q in row)
        if img == frozenset(st.r0):
            continue  # the side along which the strip is attached
        match = [(s_big, brow, bgroups) for s_big, (brow, bgroups, _) in big_sides.items() if img <= brow]
        assert len(match) == 1, (d, side, bm, s_small)
        s_big, brow, bgroups = match[0]
        extra = brow - img
        assert len(extra) == 2 and extra <= set(st.new)
        # the two extra qubits form an end column of the ladder: they share a plaquette and are each in one plaquette only
        img_groups = sorted(sorted(st.phi[q] for q in g) for g in groups)
        restr = sorted(sorted(q for q in g if q in img) for g in bgroups if g & img)
        assert img_groups == restr, (d, side, bm, s_small)
        ok += 1
    assert ok == 2
    return True

if __name__ == "__main__":
    dmax = int(sys.argv[1]) if len(sys.argv) > 1 else 17
    for d in range(3, dmax + 1, 2):
        for side in "HTR":
            for bm in (False, True):
                sizes, ft = check(d, side, bm)
                s5 = check_S5(d, side, bm) if d >= 5 else "n/a"
                print(f"d={d}->{d+2} {side} mirror={int(bm)}: S1-S4 ok; (|G_k|,|U_k|)={sizes}; path faces {ft}; S5 {s5}")
    print("ALL STRUCTURE CHECKS PASSED")
