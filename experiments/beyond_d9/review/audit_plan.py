"""Independent semantic audit of an ft1 plan file against the referee's code and the referee's directly computed
profiles.  Does not import repo code.  usage: audit_plan.py d plan.txt [ctrl]"""
import sys
import numpy as np
from mycode import build
d = int(sys.argv[1]); path = sys.argv[2]; ctrl = len(sys.argv) > 3
C = build(d); n = C["n"]; r = len(C["checks"])
tab = {int(l.split()[0]): np.array(l.split()[1:], dtype=int) for l in open(f"tab_{d}_A.txt")}
toks = open(path).read().split(); raw = open(path).read()
assert raw.endswith("\n")
cap = int(toks[0]); assert cap == d + 1
i = 1; openl = []; nid = 0; Q = []; B = []; maxbits = 1; closed = 0; lifetime_items = {}
def ids(mask):
    assert mask >> (1 + len(openl)) == 0, "bit beyond open range"
    return frozenset(openl[p] for p in range(len(openl)) if mask >> (1 + p) & 1)
while i < len(toks):
    op = toks[i]; i += 1
    if op == "O":
        k = int(toks[i]); i += 1
        for _ in range(k): openl.append(nid); nid += 1
        maxbits = max(maxbits, 1 + len(openl))
    elif op == "Q":
        m = int(toks[i]); i += 1; assert m & 1; Q.append(ids(m))
    elif op == "B":
        m = int(toks[i]); i += 1; opts = {}
        for _ in range(m):
            k, c = int(toks[i]), int(toks[i + 1]); i += 2
            assert k != 0 and k not in opts and 0 <= c < cap
            opts[(k & 1, ids(k))] = c
        B.append((len(Q), opts))
    elif op == "C":
        m = int(toks[i]); i += 1; ps = [int(x) for x in toks[i:i + m]]; i += m
        assert ps == sorted(ps, reverse=True) and len(set(ps)) == m and all(1 <= p <= len(openl) for p in ps)
        for p in ps: del openl[p - 1]; closed += 1
    else: raise SystemExit("bad op " + op)
assert not openl and nid == r == closed, (nid, r, closed)
assert len(Q) == n and len(B) == len(C["blocks"])
# qubit items are in the order sorted by (x - y, x + y)
order = sorted(range(n), key=lambda q: (C["xy"][q][0] - C["xy"][q][1], C["xy"][q][0] + C["xy"][q][1]))
supp = {}
for j, s in enumerate(Q):
    for c in s: supp.setdefault(c, set()).add(order[j])
mine = {frozenset(c): t for t, c in enumerate(C["checks"])}
assert len(mine) == r
cid = {}
for c, s in supp.items():
    assert frozenset(s) in mine, "plan check support is not a check of D_d"
    cid[c] = mine[frozenset(s)]
assert len(set(cid.values())) == r == len(cid)
# every Q item toggles exactly the checks containing that qubit
for j, s in enumerate(Q):
    assert {cid[c] for c in s} == {t for t, c in enumerate(C["checks"]) if order[j] in c}
pc = lambda x: bin(x).count("1")
masks = [set(c) for c in C["checks"]]
def expected(t, table, prune):
    out = {}
    for E in range(1, 256):
        c = int(table[E])
        if prune and c >= min(pc(E), 8 - pc(E)): continue
        qs = {q for k, q in enumerate(C["checks"][t]) if E >> k & 1}
        key = (pc(E) & 1, frozenset(tt for tt in range(r) if len(qs & masks[tt]) & 1))
        if key == (0, frozenset()): continue
        out[key] = min(out.get(key, 99), c)
    return out
seen = set(); diffs = []; nopt = 0; prune = "_all" not in path
for after, opts in B:
    o2 = {(p, frozenset(cid[c] for c in s)): c for (p, s), c in opts.items()}
    nopt += len(o2)
    # identify the block: the octagon whose own check is toggled by odd patterns => own check appears in keys with parity 1
    cands = [t for t in C["blocks"] if t not in seen and set().union(*[s for _, s in o2]) <= {tt for q in C["checks"][t] for tt in range(r) if q in masks[tt]}
             and t in set().union(*[s for _, s in o2])]
    hit = None
    for t in cands:
        ex = expected(t, tab[t], prune)
        if set(ex) == set(o2) or ctrl and set(ex) <= set(o2):
            hit = t; break
    assert hit is not None, "block item matches no octagon"
    seen.add(hit); ex = expected(hit, tab[hit], prune)
    for k in set(ex) | set(o2):
        if ex.get(k) != o2.get(k): diffs.append((C["centres"][hit], k[0], sorted(k[1]), ex.get(k), o2.get(k)))
    # the block item sits after exactly `after` qubit items: all its 8 qubits' checks must be open -> guaranteed by ids()
assert len(seen) == len(C["blocks"])
print(f"d={d} {path.split('/')[-1]}: Q={len(Q)} B={len(B)} checks={r} state_bits={maxbits} options={nopt} "
      f"differences_from_referee_tables={len(diffs)}" + ("" if not diffs else " " + str(diffs)))
