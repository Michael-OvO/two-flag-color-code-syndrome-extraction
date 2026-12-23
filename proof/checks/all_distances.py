"""Section "All distances" of report/proof (08_alldistances.tex): the finite checks of its proofs.

  1. The patches of d = 5, 7, 9, 11 are the listed codes.  Lemma (strips), base of the induction: the explicit labels and (L1)-(L6) for the six strips, 3 <= d <= 47
     (the proof needs 3 <= d <= 43), and even face overlaps.
  2. Lemma (charts) for every patch the proof uses, and the matching of the labels at d and d + 4 under the charts.
  3. The index diameter (at most 6) of the tiling faces that one local assertion can depend on.
  4. The tables T_0..T_3 and their identities.
  5. Theorem (octagon profiles), base d = 5, 7, 9, with the tripod property, from all 2^r logical representatives.
  6. No gadget with at most one flag has a toll table >= T_0.

The code of 1-5 was written from the definitions, without the scripts of experiments/beyond_d9 (mostly by a referee)."""
from itertools import combinations, product

import numpy as np

from certificate_summary import certcheck_supports
from common import (IDENTITY, REPO, SUPPORTS, Report, all_perms, events, kappa_from_columns, perm_pattern_matrix, single_flag_strings,
                    suffix_columns)

DMAX = 47

# ------------------------------------------------------------------ patches and strips from the definitions
OFF = ((5, 2), (2, 5), (5, -2), (-2, 5), (2, -5), (-5, 2), (-2, -5), (-5, -2))
def V(i,j,k): return (10*i+OFF[k][0], 10*j+OFF[k][1])
def faces(d, mirror=False, shift=(0,0)):
    L=(d-3)//2
    F={}
    for i in range(-L,1):
        for j in range(-L,1):
            s=i+j
            if s>=-(L-1): F[('oct',i,j)]=[V(i,j,k) for k in range(8)]
            if s==-L: F[('hyp',i,j)]=[V(i,j,k) for k in (0,1,2,3)]
            if s>=-L: F[('sq',i,j)]=[(10*i+2,10*j+5),(10*i+5,10*j+2),(10*i+8,10*j+5),(10*i+5,10*j+8)]
    for j in range(-L,1):
        if j%2==0: F[('rgt',1,j)]=[V(1,j,k) for k in (3,5,7,6)]
    for i in range(-L,0):
        if i%2==1: F[('top',i,1)]=[V(i,1,k) for k in (2,4,6,7)]
    out={}
    for (k,i,j),vs in F.items():
        if mirror:
            vs=[(y,x) for x,y in vs]; i,j=j,i
        vs=[(x+shift[0],y+shift[1]) for x,y in vs]
        out[(k,i,j)]=frozenset(vs)
    return out
SH={'H':(False,(0,0)),'T':(True,(0,-10)),'R':(True,(-10,0))}
def strip(d,side,bigmirror=False):
    m,sh=SH[side]
    if bigmirror: sh=(sh[1],sh[0])
    small=faces(d,m!=bigmirror,sh); big=faces(d+2,bigmirror)
    A=set().union(*small.values()); B=set().union(*big.values())
    return small,big,A,B


def check(d,side,bigmirror=False,verbose=False):
    m,sh=SH[side]
    if bigmirror: sh=(sh[1],sh[0])
    small=faces(d,m!=bigmirror,sh); big=faces(d+2,bigmirror)
    A=set().union(*small.values()); B=set().union(*big.values())
    assert A<=B and len(A)==(d*d+2*d-1)//2 and len(B)==((d+2)**2+2*(d+2)-1)//2
    N=B-A; assert len(N)==2*(d+2)
    bigset={f:n for n,f in big.items()}; assert len(bigset)==len(big)
    smallset={f:n for n,f in small.items()}
    common=[f for f in small.values() if f in bigset]
    cut={}  # small face -> grown big face
    for f in small.values():
        if f in bigset: continue
        c=[g for g in big.values() if g&A==f and not g<=A]
        assert len(c)==1,(d,side,sorted(f)); cut[f]=c[0]
    grown=set(cut.values()); assert len(grown)==len(cut)
    others=[g for g in big.values() if g not in smallset and g not in grown]
    new=[g for g in others if not g&A]; strad=[g for g in others if g&A]
    assert all(g-A for g in strad)
    assert len(common)+len(cut)==len(small) and len(common)+len(cut)+len(new)+len(strad)==len(big)
    r0={p for g in strad for p in g&A}
    cnt=lambda F,p: sum(p in f for f in F.values())
    assert r0=={p for p in A if cnt(big,p)>cnt(small,p)}
    # ---- L1
    assert len(r0)==d
    Fr=[f for f in small.values() if f&r0]
    assert len(Fr)==d-1 and all(len(f&r0)==2 for f in Fr)
    adj={p:[] for p in r0}
    for f in Fr:
        a,b=f&r0; adj[a].append((b,f)); adj[b].append((a,f))
    ends=[p for p in r0 if len(adj[p])==1]
    assert all(len(adj[p]) in (1,2) for p in r0)
    if d>1: assert len(ends)==2
    q=[min(ends)]; Fi=[None]
    while True:
        nx=[(b,f) for b,f in adj[q[-1]] if len(q)<2 or b!=q[-2]]
        if not nx: break
        assert len(nx)==1; q.append(nx[0][0]); Fi.append(nx[0][1])
    assert len(q)==d and len(set(q))==d   # single path
    assert all(f in Fr for f in cut)      # every cut face is an F_i
    # r0 is a side row of P: all r0 qubits are boundary qubits of P (<=2 faces), ends are corners (1 face)... 
    assert all(cnt(small,p)<=2 for p in r0)
    assert all(cnt(small,p)==1 for p in ends) if d>3 else True
    # r0 is a logical of P: every face meets it evenly, weight odd (so in ker, odd)
    assert all(len(f&r0)%2==0 for f in small.values())
    # ---- L2
    U={p for g in strad for p in g&N}; W=N-U
    assert len(U)==d+2 and len(W)==d+2
    plaq=[g for g in new]+[g-A for g in grown]
    assert len(plaq)==d+1 and all(len(p)==4 and len(p&U)==2 and len(p&W)==2 and p<=N for p in plaq)
    assert len(set(plaq))==d+1
    # columns: pairs {u,w} = intersections of plaquettes or ends
    padj={i:[] for i in range(len(plaq))}
    for i in range(len(plaq)):
        for j in range(i+1,len(plaq)):
            x=plaq[i]&plaq[j]
            if x:
                assert len(x)==2 and len(x&U)==1; padj[i].append(j); padj[j].append(i)
    pe=[i for i in padj if len(padj[i])==1]
    assert len(pe)==2 and all(len(padj[i])<=2 for i in padj)
    # order plaquettes so that it starts at the end nearest q[0]
    def chain(s):
        o=[s]
        while True:
            nx=[j for j in padj[o[-1]] if len(o)<2 or j!=o[-2]]
            if not nx: return o
            o.append(nx[0])
    o=chain(pe[0]); assert len(o)==d+1
    cols=[]
    P=[plaq[i] for i in o]
    cols.append(P[0]-P[1])
    for i in range(d): cols.append(P[i]&P[i+1])
    cols.append(P[d]-P[d-1])
    assert all(len(c)==2 and len(c&U)==1 and len(c&W)==1 for c in cols) and len(set().union(*cols))==2*(d+2)
    u=[next(iter(c&U)) for c in cols]; w=[next(iter(c&W)) for c in cols]
    # faces of P' containing w_i: exactly those of P_i,P_{i+1}; u_i: those plus exactly one straddling
    bigplaq=[]  # big face of plaquette P_i (i=1..d+1) -> index i-1
    for p in P:
        c=[g for g in big.values() if g-A==p and (g in new or g in grown)] if True else None
        assert len(c)==1; bigplaq.append(c[0])
    for i in range(d+2):
        exp={bigplaq[j] for j in (i-1,i) if 0<=j<=d}
        fw={g for g in big.values() if w[i] in g}; fu={g for g in big.values() if u[i] in g}
        assert fw==exp,(d,side,i)
        assert exp<=fu and len(fu-exp)==1 and (fu-exp).pop() in strad
    # orientation: make column order agree with q order: group containing q[0] should contain smallest u indices
    g0=[g for g in strad if q[0] in g]; assert len(g0)==1
    if min(u.index(p) for p in g0[0]&U)!=0:
        u.reverse(); w.reverse(); P.reverse(); bigplaq.reverse()
    # ---- L3
    qi={p:i for i,p in enumerate(q)}; ui={p:i for i,p in enumerate(u)}
    grp=[]
    for g in strad:
        assert g&A<=r0 and g&N<=U
        I=sorted(qi[p] for p in g&A); J=sorted(ui[p] for p in g&N)
        assert I==list(range(I[0],I[-1]+1)) and J==list(range(J[0],J[-1]+1))
        grp.append((I,J,g))
    grp.sort(key=lambda t:t[0][0])
    assert sum((I for I,J,g in grp),[])==list(range(d)) and sum((J for I,J,g in grp),[])==list(range(d+2))
    gq={}; gu={}
    for k,(I,J,g) in enumerate(grp):
        for i in I: gq[i]=k
        for j in J: gu[j]=k
    for i in range(1,d):
        assert (Fi[i] in cut)==(gq[i-1]!=gq[i])
    for i in range(1,d+2):
        isg=bigplaq[i-1] in grown
        assert isg==(gu[i-1]!=gu[i])
        if isg:
            k=gu[i-1]; # cut face between G_k,G_{k+1}
            j=grp[k][0][-1]+1; F=Fi[j]; assert gq[j-1]==k and gq[j]==k+1
            assert bigplaq[i-1]==F|P[i-1] and cut[F]==bigplaq[i-1]
    # ---- L4
    exc=[k for k,(I,J,g) in enumerate(grp) if len(I)!=len(J)]
    assert all(len(J)>=2 for I,J,g in grp)
    assert len(exc)==1 and len(grp[exc[0]][1])==len(grp[exc[0]][0])+2 and len(grp[exc[0]][0])%2==1
    assert all(len(I)%2==0 for k,(I,J,g) in enumerate(grp) if k!=exc[0])
    sizes=[len(I) for I,J,g in grp]
    return dict(q=q,u=u,w=w,grp=[(I,J,smallset.get(g,bigset[g])) for I,J,g in grp],sizes=sizes,Fi=[smallset[f] if f else None for f in Fi],
                P=[bigset[b] for b in bigplaq],small=small,big=big,A=A,N=N,r0=r0,strad=strad)


def add(c,o): return (10*c[0]+o[0],10*c[1]+o[1])
def formulas(d,s):
    L=(d-3)//2; M=L+1
    if s=='H':   # index runs from the right-leg end to the top-leg end
        c=lambda m:(-m,-M+m); b=lambda m:(-m,-L+m)
        cols=[]
        if L%2==1: cols.append(((8,-10*M+5),(8,-10*M-5)))
        for m in range(M+1):
            cols.append((add(c(m),(5,2)),add(c(m),(5,-2)))); cols.append((add(c(m),(2,5)),add(c(m),(-2,5))))
        if L%2==0: cols.append(((-10*M+5,8),(-10*M-5,8)))
        q=[]
        if L%2==0: q.append((8,-10*L-5))
        for m in range(L+1): q+= [add(b(m),(5,-2)),add(b(m),(-2,5))]
        if L%2==1: q.append((-10*L-5,8))
        # groups: straddling sq(c_m), m=0..M ; e=1 if L odd (column offset), q offset 1 if L even
        grp=[]
        for m in range(M+1):
            if L%2==0:
                I=[2*m,2*m+1] if m<M else [d-1]
                J=[2*m,2*m+1]+([2*M+2] if m==M else [])
            else:
                I=[0] if m==0 else [2*m-1,2*m]
                J=([0] if m==0 else [])+[2*m+1,2*m+2]
            grp.append((I,J,('sq',)+c(m)))
    elif s=='T':  # index runs from the right-angle corner to the hypotenuse end
        cols=[((8,5),(5,8))]
        for a in range(0,-M-1,-1):
            if a%2==0: cols+=[(add((a,0),(5,2)),add((a,0),(2,5))),(add((a,0),(-5,2)),add((a,0),(-2,5)))]
            else: cols+=[(add((a,0),(2,5)),add((a,0),(5,8))),(add((a,0),(-2,5)),add((a,0),(-5,8)))]
        if M%2==0: cols[-1]=(add((-M,0),(5,-2)),add((-M,0),(-2,5)))
        q=[(8,-5),(5,-2)]
        for a in range(-1,-L-1,-2):
            q+=[add((a,0),o) for o in ((5,-2),(2,-5),(-2,-5),(-5,-2))]
        if L%2==1: q.pop()
        else: q.append(add((-L,0),(-5,-2)))
        grp=[([0,1],[0,1],('rgt',1,0))]
        for a in range(-1,-L-1,-2):
            I=[-2*a+k for k in range(4)]; J=[-2*a+k for k in range(4)]
            if a==-L: I.pop(); J.append(J[-1]+1)
            grp.append((I,J,('oct',a,0)))
        if L%2==0: grp.append(([d-1],[d-1,d,d+1],('hyp',-M,0)))
    else:        # R: index runs from the right-angle corner to the hypotenuse end
        cols=[((2,5),(5,8))]
        for b in range(0,-M-1,-1):
            if b%2==0: cols+=[(add((0,b),(5,2)),add((0,b),(8,5))),(add((0,b),(5,-2)),add((0,b),(8,-5)))]
            else: cols+=[(add((0,b),(2,5)),add((0,b),(5,2))),(add((0,b),(2,-5)),add((0,b),(5,-2)))]
        if M%2==1: cols[-1]=(add((0,-M),(-2,5)),add((0,-M),(5,-2)))
        q=[]
        for b in range(0,-L-1,-2):
            q+=[add((0,b),o) for o in ((-2,5),(-5,2),(-5,-2),(-2,-5))]
        if L%2==0: q.pop()
        else: q.append(add((0,-M),(-2,5)))
        grp=[]
        for b in range(0,-L-1,-2):
            I=[-2*b+k for k in range(4)]; J=[-2*b+k for k in range(4)]
            if b==-L: I.pop(); J.append(J[-1]+1)
            grp.append((I,J,('oct',0,b)))
        if L%2==1: grp.append(([d-1],[d-1,d,d+1],('hyp',0,-M)))
    return q,[c[0] for c in cols],[c[1] for c in cols],grp


def by_tile(F):
    """faces indexed by the tiling face that contains them"""
    out = {}
    for (kind, i, j), f in F.items():
        t = ("S" if kind == "sq" else "O", i, j)
        assert t not in out
        out[t] = f
    return out


def moved(f, t):
    return frozenset((x + 10 * t[0], y + 10 * t[1]) for x, y in f)


def patch(d, mirror=False, s=(0, 0)):
    """D_d or its mirror image, translated by 10 s, indexed by tiling faces"""
    return by_tile({(k, i + s[0], j + s[1]): moved(f, s) for (k, i, j), f in faces(d, mirror).items()})


def side_row(small, big):
    """{tiling face: group} of the row r_0 of the strip small in big"""
    A, own = set().union(*small.values()), set(small.values())
    return {t: f & A for t, f in big.items() if f & A and f & A not in own}


# Table "siderows": strip -> P, outer patches of the row {w_i}, and (outer patch for P', outer patch for P) at both ends;
# a patch is (distance minus d, mirrored, translation)
SIDE_ROWS = {
    "H": ((0, 0, (0, 0)), (4, 0, (0, 0)), ((4, 1, (1, 0)), (2, 1, (1, 0))), ((4, 1, (0, 1)), (2, 1, (0, 1)))),
    "T": ((0, 1, (0, -1)), (4, 1, (0, 1)), ((4, 1, (1, 0)), (2, 0, (1, -1))), ((4, 0, (0, 0)), (2, 1, (0, -1)))),
    "R": ((0, 1, (-1, 0)), (4, 1, (1, 0)), ((4, 1, (0, 1)), (2, 0, (-1, 1))), ((4, 0, (0, 0)), (2, 1, (-1, 0)))),
}


def l5(d, s):
    at = lambda c, mirror, shift: patch(d + c, bool(mirror), shift)
    P, big = at(*SIDE_ROWS[s][0]), patch(d + 2)
    A = set().union(*P.values())
    q, u, w, _ = formulas(d, s)
    union = lambda row: set().union(*row.values())
    assert union(side_row(P, big)) == set(q)
    assert union(side_row(big, at(*SIDE_ROWS[s][1]))) == set(w)
    for (outer, inner), end in zip(SIDE_ROWS[s][2:], (0, d + 1)):
        row, r = side_row(big, at(*outer)), side_row(P, at(*inner))
        assert union(r) != set(q) and union(row) == union(r) | {u[end], w[end]}, (d, s, end)
        assert all(not g & A or g & A == r[t] for t, g in row.items()), (d, s, end)
        assert {g & A for g in row.values() if g & A} == set(r.values())


def three_rows(d):
    """groups of the three side rows of D_d"""
    outer = ((2, False, (0, 0)), (2, True, (1, 0)), (2, True, (0, 1)))
    return [list(side_row(patch(d), patch(d + c, m, s)).values()) for c, m, s in outer]


# ------------------------------------------------------------------ 1. strips
def strips_at(d):
    """Labels computed from the definitions = the closed formulas; (L1)-(L4) inside check(); (L5); (L6)."""
    L = (d - 3) // 2
    blocks = {(a, b) for a in range(-L - 1, 1) for b in range(-L - 1, 1) if a + b >= -L}
    for s in "HTR":
        check(d, s, True)
        r = check(d, s)
        Q, U, W, G = r["q"], r["u"], r["w"], r["grp"]
        q, u, w, grp = formulas(d, s)
        if Q[0] != q[0]:                    # the path has no preferred direction
            Q, U, W = Q[::-1], U[::-1], W[::-1]
            G = [([d - 1 - i for i in I][::-1], [d + 1 - j for j in J][::-1], g) for I, J, g in G][::-1]
        assert (Q, U, W, G) == (q, u, w, grp), (d, s)
        octs = {f for n, f in r["small"].items() if n[0] == "oct"}
        image = {n[1:] for n, f in r["big"].items() if n[0] == "oct" and f in octs}
        touch = {n[1:] for n, f in r["big"].items() if n[0] == "oct" and f in octs and f & r["r0"]}
        inside, meets = {"H": (lambda a, b: a + b >= -(L - 1), lambda a, b: a + b == -(L - 1)),
                         "T": (lambda a, b: b <= -1, lambda a, b: b == -1 and a % 2 == 1),
                         "R": (lambda a, b: a <= -1, lambda a, b: a == -1 and b % 2 == 0)}[s]
        assert image == {x for x in blocks if inside(*x)} and touch == {x for x in image if meets(*x)}, (d, s)
        l5(d, s)
    F = list(faces(d).values())
    assert all(len(f) in (4, 8) for f in F) and all(len(f & g) in (0, 2) for f, g in combinations(F, 2))
    n = len(set().union(*F))
    assert n == (d * d + 2 * d - 1) // 2 and len(F) == (n - 1) // 2


# ------------------------------------------------------------------ 2. charts
PATCHES = [(c, m, s) for c in (0, 2, 4) for m in (False, True) for s in product(range(-2, 4), repeat=2)
           if sum(s) <= c // 2]


def charts_at(d):
    L = (d - 3) // 2
    none = frozenset()
    for c, m, s in PATCHES:
        A, B = patch(d + c, m, s), patch(d + c + 4, m, s)
        for kind, i, j in product("OS", range(-L - 12, 7), range(-L - 12, 7)):
            a = A.get((kind, i, j), none)
            assert i + j < -L + 1 or B.get((kind, i, j), none) == a
            assert j > -2 or B.get((kind, i, j - 2), none) == moved(a, (0, -2))
            assert i > -2 or B.get((kind, i - 2, j), none) == moved(a, (-2, 0))


def tiles(p):
    """the three tiling faces through a vertex"""
    out = []
    for i, j in product(range(p[0] // 10 - 1, p[0] // 10 + 3), range(p[1] // 10 - 1, p[1] // 10 + 3)):
        if p in {V(i, j, k) for k in range(8)}:
            out.append((i, j))
        if (p[0] - 10 * i, p[1] - 10 * j) in {(2, 5), (5, 2), (8, 5), (5, 8)}:
            out.append((i, j))
    assert len(out) == 3
    return out


def labels_at(d):
    """A labelled point of the strip at d + 4 whose three tiling faces lie in the image of a chart is the translate
    of the point at d with the same label (first end) or the label minus 4 (other end), and conversely."""
    L = (d - 3) // 2
    zero = ((0, 0), lambda i, j: i + j >= -L + 1)
    right = ((0, -2), lambda i, j: j <= -4)
    top = ((-2, 0), lambda i, j: i <= -4)
    for s, near, far in (("H", right, top), ("T", zero, top), ("R", zero, right)):
        for small, big in list(zip(formulas(d, s), formulas(d + 4, s)))[:3]:
            here, there = {p: i for i, p in enumerate(small)}, {p: i for i, p in enumerate(big)}
            for ((a, b), inside), step in ((near, 0), (far, 4)):
                image = {p for p in there if all(inside(*t) for t in tiles(p))}
                source = {(x + 10 * a, y + 10 * b): i for (x, y), i in here.items()}
                source = {p: i for p, i in source.items() if all(inside(*t) for t in tiles(p))}
                assert image == set(source) and all(there[p] == source[p] + step for p in image), (d, s)
        here, there = ({tile(g): (I, J) for I, J, g in formulas(e, s)[3]} for e in (d, d + 4))
        for ((a, b), inside), step in ((near, 0), (far, 4)):       # straddling faces with their intervals
            image = {t: v for t, v in there.items() if inside(*t[1:])}
            source = {(k, i + a, j + b): ([x + step for x in I], [x + step for x in J])
                      for (k, i, j), (I, J) in here.items() if inside(i + a, j + b)}
            assert image == source, (d, s, "straddling")


def tile(name):
    return ("S" if name[0] == "sq" else "O", *name[1:])


def listed_order(d):
    """D_d of the tiling is the code of lib/codes.py (d = 11: of certify/certcheck.cpp), with local index = position
    in the listed order of each octagon"""
    F = faces(d)
    rows = SUPPORTS[d][1] if d in SUPPORTS else certcheck_supports((REPO / "certify" / "certcheck.cpp").read_text())[d]
    rows = [tuple(r) for r in rows]
    n = 1 + max(max(r) for r in rows)
    octs, target = [r for r in rows if len(r) == 8], {frozenset(r) for r in rows}
    mine = {(i, j): [V(i, j, k) for k in range(8)] for kind, i, j in F if kind == "oct"}
    points = set().union(*F.values())
    incident = lambda x, fs: sorted(len(f) for f in fs if x in f)

    def extend(g, todo):                                    # place the octagons one by one, then the other qubits
        if todo:
            vs = mine[todo[0]]
            return any(extend({**g, **dict(zip(vs, r))}, todo[1:]) for r in octs
                       if all(g.get(v, y) == y for v, y in zip(vs, r)))
        if len(set(g.values())) != len(g):
            return False
        if len(g) == len(points):
            return {frozenset(g[v] for v in f) for f in F.values()} == target
        used, best = set(g.values()), None
        for v in points - set(g):
            options = [y for y in range(n) if y not in used and incident(v, F.values()) == incident(y, target)
                       and all(any({g[x] for x in f if x in g} | {y} <= t and len(t) == len(f) for t in target)
                               for f in F.values() if v in f)]
            if best is None or len(options) < len(best[1]):
                best = (v, options)
        return any(extend({**g, best[0]: y}, []) for y in best[1])

    assert extend({}, sorted(mine, reverse=True)), d


# ------------------------------------------------------------------ 3. locality
def locality():
    rng = range(-9, 10)
    square = ((2, 5), (5, 2), (8, 5), (5, 8))
    F = {("O", i, j): [V(i, j, k) for k in range(8)] for i, j in product(rng, rng)}
    F.update({("S", i, j): [(10 * i + a, 10 * j + b) for a, b in square] for i, j in product(rng, rng)})
    through = {}
    for t, vs in F.items():
        for p in vs:
            through.setdefault(p, set()).add(t)

    def around(ts):                                         # all tiling faces that share a vertex with one of ts
        return set().union(*(through[p] for t in ts for p in F[t]))

    out = []
    for kind in "OS":
        ts = {(kind, 0, 0)}
        for _ in range(3):                                  # see the proof: three steps cover every assertion
            ts = around(ts)
        out.append(max(max(t[k] for t in ts) - min(t[k] for t in ts) for k in (1, 2)))
    return max(out)


# ------------------------------------------------------------------ 4. tables
def tables():
    full = frozenset(range(8))
    rho = lambda S: frozenset(k ^ 1 for k in S)
    tau = lambda S: frozenset({6: 7, 7: 6}.get(k, k) for k in S)
    Y0 = {frozenset(c) for c in combinations((0, 1, 2, 4, 6), 4)}
    Y0 |= {full - y for y in Y0}
    Y1 = Y0 | {tau(y) for y in Y0}
    shapes = [Y0, Y1, {rho(y) for y in Y0}, {rho(y) for y in Y1}]
    pattern = [frozenset(k for k in range(8) if e >> k & 1) for e in range(256)]
    T = np.array([[max(2 * len(y & E) - len(E) for y in Y) for E in pattern] for Y in shapes])
    code = {E: e for e, E in enumerate(pattern)}
    r = [code[rho(E)] for E in pattern]
    t = [code[tau(E)] for E in pattern]
    ok = (T[2] == T[0][r]).all() and (T[3] == T[1][r]).all() and (T[1] == np.maximum(T[0], T[0][t])).all() \
        and [len(y) for y in shapes] == [10, 18, 10, 18]
    return T, bool(ok)


# ------------------------------------------------------------------ 5. profiles, base
def profiles_at(d, T):
    F, L = faces(d), (d - 3) // 2
    pts = sorted(set().union(*F.values()))
    index = {p: i for i, p in enumerate(pts)}
    mask = lambda S: np.uint64(sum(1 << index[p] for p in S))
    ys = np.array([(1 << len(pts)) - 1], dtype=np.uint64)   # all odd kernel vectors: 1 + row space
    for f in F.values():
        ys = np.concatenate([ys, ys ^ mask(f)])
    weight = np.bitwise_count(ys).astype(np.int16)
    assert weight.min() == d and (weight % 2 == 1).all()
    tripod = np.ones(len(ys), bool)
    for groups in three_rows(d):
        ends = sum((np.bitwise_count(ys & mask(g)) & 1).astype(np.int8) for g in groups)
        assert (ends % 2 == 1).all()
        tripod &= ends == 1
    distance = np.array([[(a ^ b).bit_count() for b in range(256)] for a in range(256)])
    for kind, i, j in F:
        if kind != "oct":
            continue
        x = np.zeros(len(ys), np.uint8)
        for k in range(8):
            x |= ((ys >> np.uint64(index[V(i, j, k)])) & np.uint64(1)).astype(np.uint8) << k
        outside = weight - np.bitwise_count(x)
        eta = []
        for select in (slice(None), tripod):
            best = np.full(256, 99)
            np.minimum.at(best, x[select], outside[select])
            eta.append((best[:, None] + distance).min(axis=0))
        row = -(i + j)
        m = 2 * (row % 2) + (row < L - 1)
        assert (d - eta[0] == T[m]).all() and (eta[0] == eta[1]).all(), (d, i, j)


def runs(report, label, f, args, detail):
    try:
        for a in args:
            f(a)
        report.check(label, True, detail)
    except AssertionError as error:
        report.check(label, False, f"failed at {error}")


def main() -> int:
    report = Report("all_distances")
    odd = range(3, DMAX + 1, 2)
    runs(report, "strips: explicit labels, (L1)-(L6), even overlaps", strips_at, odd, f"six strips, odd d = 3..{DMAX}")
    runs(report, "patches are the listed codes, octagons in listed order", listed_order, (5, 7, 9, 11), "d = 5, 7, 9, 11")
    runs(report, "charts for every patch used", charts_at, (3, 5, 7, 9, 41, 43),
         f"{len(PATCHES)} patches, d = 3..9, 41, 43")
    runs(report, "labels and straddling faces at d and d + 4 match under the charts", labels_at, range(9, DMAX + 1, 2), f"odd d = 9..{DMAX}")
    diameter = locality()
    report.check("index diameter of a local assertion <= 6", diameter <= 6, f"diameter {diameter}")
    T, ok = tables()
    report.check("tables T_0..T_3: identities", ok and (T[0] <= T[1]).all() and (T[2] <= T[3]).all(), "256 patterns")
    runs(report, "octagon profiles and tripod minimisers", lambda d: profiles_at(d, T), (5, 7, 9),
         "every octagon and pattern, all 2^r logicals, d = 5, 7, 9")
    patterns = perm_pattern_matrix(all_perms())
    gadgets = single_flag_strings() + ["D" * 8]
    passing = sum(int((kappa_from_columns(suffix_columns(events(IDENTITY, g)))[None, :] >= T[0][patterns])
                      .all(axis=1).sum()) for g in gadgets)
    report.check("no toll table of a gadget with at most one flag is >= T_0", passing == 0,
                 f"{len(gadgets)} gadgets x 40320 orders")
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
