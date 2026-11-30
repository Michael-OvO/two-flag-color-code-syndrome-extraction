"""Check that family.Code(d) reproduces twoflag.codes for d = 5, 7, 9 up to qubit renumbering,
with identical listed local order on every weight-8 check, and basic code properties for d <= 15."""
import sys, itertools
from family import get, gf2_rank
from twoflag.codes import SUPPORTS

def iso(d):
    C = get(d)
    n, rows = SUPPORTS[d]
    assert C.n == n and C.r == len(rows), (d, C.n, n, C.r, len(rows))
    mine_oct = [C.checks[t] for t in C.blocks]
    repo_oct_idx = [i for i, r in enumerate(rows) if len(r) == 8]
    repo4_idx = [i for i, r in enumerate(rows) if len(r) == 4]
    mine4_idx = [t for t in range(C.r) if len(C.checks[t]) == 4]
    repo_faces_of = [frozenset(i for i, r in enumerate(rows) if q in r) for q in range(n)]
    for perm in itertools.permutations(range(len(repo_oct_idx))):
        f = {}
        ok = True
        for a, pb in zip(mine_oct, perm):
            for x, y in zip(a, rows[repo_oct_idx[pb]]):
                if f.get(x, y) != y:
                    ok = False; break
                f[x] = y
            if not ok: break
        if not ok or len(set(f.values())) != len(f):
            continue
        face_map = {t: repo_oct_idx[pb] for t, pb in zip(C.blocks, perm)}
        # iterate: match weight-4 faces by known images, then qubits by face signatures
        g = dict(f)
        changed = True
        while changed:
            changed = False
            for t in mine4_idx:
                if t in face_map: continue
                known = {g[q] for q in C.checks[t] if q in g}
                cands = [i for i in repo4_idx if known <= set(rows[i]) and i not in face_map.values()]
                if known and len(cands) == 1:
                    face_map[t] = cands[0]; changed = True
            for q in range(n):
                if q in g: continue
                sig = frozenset(face_map[t] for t in C.qfaces[q] if t in face_map)
                if sig:
                    cands = [y for y in range(n) if repo_faces_of[y] >= sig and len(repo_faces_of[y]) == len(C.qfaces[q])
                             and y not in g.values()]
                    if len(cands) == 1:
                        g[q] = cands[0]; changed = True
        if len(g) != n or len(face_map) != C.r:
            continue
        if all(set(g[q] for q in C.checks[t]) == set(rows[face_map[t]]) for t in range(C.r)):
            return g, face_map
    return None

