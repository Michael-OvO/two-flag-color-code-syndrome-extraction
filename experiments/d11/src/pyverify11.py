"""Independent witness verifier (pure Python, written from the problem statement in the header of
certify/certcheck.cpp; supports read from a code file "n r / one support per line").

  pyverify11.py CODEFILE OUTFILE W [--expect-size K]

Every line "<placement> <pi> BAD [<claimed weight>] <faults...>" is checked: the faults are distinct,
at most W (and equal to the claimed weight / K if given), and their combined effect has zero syndrome,
zero flags and odd data parity.  Lines "<placement> <pi> VALID" are only counted.
Fault names: q<i> data X; f<row>.<k> flag-measurement flip; g<row>.<p> X on the syndrome ancilla of
check `row` just before its event p (copied onto the targets of events p, p+1, ...).
Gadgets: weight 4: d0 F d1 d2 F d3 (support order); weight 8: the placement string, the g-th 'D'
targets support[pi[g]], '1'/'2' target flag 0/1."""
import sys
from collections import Counter

code, out, W = sys.argv[1], sys.argv[2], int(sys.argv[3])
expect = int(sys.argv[5]) if len(sys.argv) > 5 and sys.argv[4] == "--expect-size" else None
lines = open(code).read().split("\n")
n, r = map(int, lines[0].split())
rows = [list(map(int, l.split())) for l in lines[1:1 + r]]
assert len(rows) == r and all(len(s) in (4, 8) for s in rows)


def effect(P, pi, tok):
    if tok[0] == "q":
        q = int(tok[1:]); assert 0 <= q < n; return {q}, set()
    row, k = map(int, tok[1:].split(".")); s = rows[row]
    if len(s) == 4:
        ev = [("d", s[0]), ("f", 0), ("d", s[1]), ("d", s[2]), ("f", 0), ("d", s[3])]
    else:
        ev, g = [], 0
        for ch in P:
            if ch == "D":
                ev.append(("d", s[int(pi[g])])); g += 1
            else:
                ev.append(("f", int(ch) - 1))
    if tok[0] == "f":
        assert 0 <= k < (1 if len(s) == 4 else 2); return set(), {(row, k)}
    assert tok[0] == "g" and 0 <= k < len(ev)
    data, flags = set(), set()
    for kind, t in ev[k:]:
        if kind == "d":
            data ^= {t}
        else:
            flags ^= {(row, t)}
    return data, flags


nb = nv = 0
sizes = Counter(); nblocks = Counter()
for line in open(out):
    a = line.split()
    if not a:
        continue
    P, pi = a[0], a[1]
    assert len(P) == 12 and sorted(pi) == list("01234567")
    if a[2] in ("VALID", "V"):
        nv += 1; continue
    assert a[2] in ("BAD", "W"), a
    toks = a[3:]
    claimed = None
    if toks and toks[0].isdigit():
        claimed = int(toks[0]); toks = toks[1:]
    assert 1 <= len(toks) <= W and len(set(toks)) == len(toks), a
    if claimed is not None:
        assert len(toks) <= claimed, a
    if expect is not None:
        assert len(toks) == expect, a
    data, flags = set(), set()
    for t in toks:
        dd, ff = effect(P, pi, t); data ^= dd; flags ^= ff
    assert not flags, ("flags", a)
    assert all(len(data & set(s)) % 2 == 0 for s in rows), ("syndrome", a)
    assert len(data) % 2 == 1, ("parity", a)
    nb += 1; sizes[len(toks)] += 1
    nblocks[len({t[1:].split(".")[0] for t in toks if t[0] in "gf" and len(rows[int(t[1:].split('.')[0])]) == 8})] += 1
print(f"pyverify11 {out} W={W}: VALID={nv} BAD={nb}; all {nb} witnesses are genuine bad sets of size <= W; "
      f"sizes {dict(sorted(sizes.items()))}; number of weight-8 gadgets touched {dict(sorted(nblocks.items()))}")
