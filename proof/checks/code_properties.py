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
from common import SUPPORTS, Code, Report, exact_code_distance, gf2_rank

# The local indices of a weight-8 check, in the order in which they go around the octagon.
OCTAGON_CYCLE = (0, 1, 3, 5, 7, 6, 4, 2)
OCTAGON_EDGES = {tuple(sorted((OCTAGON_CYCLE[i], OCTAGON_CYCLE[(i + 1) % 8]))) for i in range(8)}
SQUARE_EDGES = {(0, 1), (2, 4), (3, 5), (6, 7)}             # edges shared with a weight-4 check
# The edge shared by two weight-8 checks, as the pair {local indices in one, local indices in the other}.
OCTAGON_OCTAGON_EDGES = ({(4, 6), (1, 3)}, {(5, 7), (0, 2)})
EXPECTED_SIZES = {3: (7, 3, 0), 5: (17, 8, 1), 7: (31, 15, 3), 9: (49, 24, 6)}      # d: (n, r, weight-8 checks)


def labelling_uniform(code: Code) -> tuple[bool, str]:
    """(Assumption as:uniform holds, the first few violations)."""
    violations = []
    for block in code.w8:
        support = code.checks[block]
        for row, other in enumerate(code.checks):
            if row == block:
                continue
            shared = tuple(i for i, q in enumerate(support) if q in other)       # local indices in the block
            if not shared:
                continue
            if len(shared) != 2 or shared not in OCTAGON_EDGES or (shared in SQUARE_EDGES and len(other) != 4):
                violations.append((block, row, shared))
            if len(other) == 8:
                shared_in_other = tuple(i for i, q in enumerate(other) if q in support)
                if {shared, shared_in_other} not in OCTAGON_OCTAGON_EDGES:
                    violations.append((block, row, shared, shared_in_other))
    return not violations, str(violations[:4])


def check_code(report: Report, d: int) -> None:
    code = Code(d)
    sizes = (code.n, code.r, len(code.w8))
    report.check(f"D{d} sizes", sizes == EXPECTED_SIZES[d], f"n={code.n} r={code.r} #w8={len(code.w8)}")
    report.check(f"D{d} even overlaps (commutation)",
                 all((a & b).bit_count() % 2 == 0 for a in code.masks for b in code.masks))
    weights = sorted({len(support) for support in code.checks})
    report.check(f"D{d} check weights in {{4,8}}", set(weights) <= {4, 8}, f"weights={weights}")
    report.check(f"D{d} n odd", code.n % 2 == 1)
    rank = gf2_rank(code.masks)
    report.check(f"D{d} full row rank, k=1", rank == code.r == (code.n - 1) // 2 and code.n - 2 * rank == 1,
                 f"rank={rank}")
    report.check(f"D{d} every qubit checked",
                 all(any(q in support for support in code.checks) for q in range(code.n)))
    distance = exact_code_distance(code)
    report.check(f"D{d} exact distance", distance == d, f"distance={distance}")
    report.note(f"D{d}_weight8_rows", list(code.w8))
    if code.w8:
        uniform, violations = labelling_uniform(code)
        report.check(f"D{d} local labelling of the weight-8 checks is translation-consistent", uniform, violations)


def compare_with_twoflag(report: Report) -> None:
    """The supports of the proof must be the supports that the verifier package uses."""
    try:
        from twoflag.codes import SUPPORTS as TWOFLAG_SUPPORTS
    except ImportError as exc:
        report.check("SUPPORTS cross-check importable", False, str(exc))
        return
    for d in EXPECTED_SIZES:
        report.check(f"D{d} common.SUPPORTS == twoflag.codes.SUPPORTS", SUPPORTS[d] == TWOFLAG_SUPPORTS[d])


def main() -> int:
    report = Report("code_properties")
    for d in EXPECTED_SIZES:
        check_code(report, d)
    compare_with_twoflag(report)
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
