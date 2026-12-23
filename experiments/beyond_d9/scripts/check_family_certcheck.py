"""The tiling construction family.Code(d) reproduces the face supports printed in the paper
(Table tab:supports, i.e. those of certify/certcheck.cpp) for d = 5, 7, 9, 11: there is a
bijection of the qubits that maps faces to faces and keeps the listed (local) order of every octagon.

    PYTHONPATH=<repo>:. python check_family_certcheck.py
"""
import re
from pathlib import Path

from family import get

ROOT = Path(__file__).resolve().parents[3]


def supports(d):
    """Rows of the face table of D_d in paper/values.tex, which is parsed from certcheck.cpp."""
    tex = (ROOT / "paper/values.tex").read_text()
    body = tex.split(f"code.{d}.table}}", 1)[1].split("\\valdef", 1)[0]
    rows = {}
    for number, qubits in re.findall(r"(\d+)[^&\d]*&[^&\d]*(\d+(?:[, ~$\\]+\d+)+)", body):
        rows[int(number)] = tuple(map(int, re.findall(r"\d+", qubits)))
    assert sorted(rows) == list(range(len(rows)))
    return [rows[k] for k in range(len(rows))]


def isomorphism(C, rows):
    octs = [r for r in rows if len(r) == 8]
    faces = {frozenset(r) for r in rows}
    for start in octs:                       # image of octagon (0, 0); everything else is forced
        g = dict(zip(C.checks[C.block_pos[0, 0]], start))
        size = 0
        while len(g) > size:
            size = len(g)
            for c in C.checks:
                known = [(k, g[q]) for k, q in enumerate(c) if q in g]
                if len(known) < 2:
                    continue
                if len(c) == 8:              # labelled match
                    cand = [r for r in octs if all(r[k] == y for k, y in known)]
                    if len(cand) == 1:
                        g.update(zip(c, cand[0]))
                elif len(known) == 3:        # the fourth qubit of a weight-4 face
                    have = {y for _, y in known}
                    cand = [f for f in faces if len(f) == 4 and have <= f]
                    if len(cand) == 1:
                        q = next(q for q in c if q not in g)
                        g[q] = next(iter(cand[0] - have))
                else:                        # two known qubits: match by face incidence
                    have = {y for _, y in known}
                    cand = [f for f in faces if len(f) == 4 and have <= f]
                    if len(cand) == 1:
                        deg = lambda y: sum(y in f for f in faces)
                        free = [q for q in c if q not in g]
                        im = sorted(cand[0] - have, key=deg)
                        free.sort(key=lambda q: len(C.qfaces[q]))
                        if len({deg(y) for y in im}) == 2:
                            g.update(zip(free, im))
        if len(g) == C.n == len(set(g.values())) \
                and {frozenset(g[q] for q in c) for c in C.checks} == faces \
                and {tuple(g[q] for q in C.checks[t]) for t in C.blocks} == set(octs):
            return g
    return None


if __name__ == "__main__":
    for d in (5, 7, 9, 11):
        C, rows = get(d), supports(d)
        assert (C.n, C.r) == ((d * d + 2 * d - 1) // 2, len(rows)), (d, C.n, len(rows))
        assert isomorphism(C, rows) is not None, d
        print(f"d={d}: n={C.n}, {C.r} faces: isomorphic to the printed supports, octagon order kept")
