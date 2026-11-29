"""Lemma (code properties): for d in {3,5,7,9} the supports define a self-dual
CSS code: checks pairwise overlap evenly, every check has even weight
(4 or 8), n is odd, H has full row rank r = (n-1)/2 (so k = n - 2r = 1),
every qubit lies in at least one check, and the exact distance is d.
Also: the weight-8 rows and counts used in the paper, and the geometric
uniformity of the listing convention (Assumption as:uniform): in every
weight-8 check of D5, D7, D9 every other check meets it in 0 or 2 qubits, the
local index pairs that occur are edges of the 8-cycle 0-1-3-5-7-6-4-2, the
"square" edges (0,1), (2,4), (3,5), (6,7) are shared only with weight-4
checks, and two overlapping weight-8 checks share the edge (4,6) | (1,3) or
(5,7) | (0,2) (seen from the two sides), as a translation requires."""
from common import Code, Report, exact_code_distance, gf2_rank

CYCLE = (0, 1, 3, 5, 7, 6, 4, 2)
EDGES = {tuple(sorted((CYCLE[i], CYCLE[(i + 1) % 8]))) for i in range(8)}
SQUARE = {(0, 1), (2, 4), (3, 5), (6, 7)}
PAIRED = ({(4, 6), (1, 3)}, {(5, 7), (0, 2)})


def labelling_uniform(c) -> tuple[bool, str]:
    bad = []
    for b in c.w8:
        sup = c.checks[b]
        for j, s in enumerate(c.checks):
            if j == b:
                continue
            ov = tuple(i for i, q in enumerate(sup) if q in s)
            if not ov:
                continue
            if len(ov) != 2 or ov not in EDGES or (ov in SQUARE and len(s) != 4):
                bad.append((b, j, ov))
            if len(s) == 8:
                other = tuple(i for i, q in enumerate(s) if q in sup)
                if {ov, other} not in PAIRED:
                    bad.append((b, j, ov, other))
    return not bad, str(bad[:4])

EXPECT = {3: (7, 3, 0), 5: (17, 8, 1), 7: (31, 15, 3), 9: (49, 24, 6)}


def main() -> int:
    rep = Report("code_properties")
    for d, (n, r, nw8) in EXPECT.items():
        c = Code(d)
        commute = all((a & b).bit_count() % 2 == 0 for a in c.masks for b in c.masks)
        weights = sorted(set(len(s) for s in c.checks))
        rank = gf2_rank(c.masks)
        covered = all(any(q in s for s in c.checks) for q in range(c.n))
        dist = exact_code_distance(c)
        rep.check(f"D{d} sizes", (c.n, c.r, len(c.w8)) == (n, r, nw8), f"n={c.n} r={c.r} #w8={len(c.w8)}")
        rep.check(f"D{d} even overlaps (commutation)", commute)
        rep.check(f"D{d} check weights in {{4,8}}", set(weights) <= {4, 8}, f"weights={weights}")
        rep.check(f"D{d} n odd", c.n % 2 == 1)
        rep.check(f"D{d} full row rank, k=1", rank == c.r == (c.n - 1) // 2 and c.n - 2 * rank == 1,
                  f"rank={rank}")
        rep.check(f"D{d} every qubit checked", covered)
        rep.check(f"D{d} exact distance", dist == d, f"distance={dist}")
        rep.note(f"D{d}_weight8_rows", list(c.w8))
        if c.w8:
            ok, info = labelling_uniform(c)
            rep.check(f"D{d} local labelling of the weight-8 checks is translation-consistent", ok, info)
    try:  # the proof's supports must equal the verifier package's supports
        from twoflag.codes import SUPPORTS as TF_SUPPORTS
        from common import SUPPORTS as PF_SUPPORTS
        for d in EXPECT:
            rep.check(f"D{d} common.SUPPORTS == twoflag.codes.SUPPORTS",
                      PF_SUPPORTS[d] == TF_SUPPORTS[d])
    except ImportError as exc:
        rep.check("SUPPORTS cross-check importable", False, str(exc))
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
