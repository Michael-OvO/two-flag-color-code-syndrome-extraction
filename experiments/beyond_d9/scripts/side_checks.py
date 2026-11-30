"""Side rows: (i) the three side rows of a patch have d qubits each and pairwise share exactly one qubit
(a corner, a qubit lying in a single face); each side row is a logical (even overlap with every face, odd size);
(ii) for every strip triple the side row of the big patch on the strip side is exactly the outer row {w_i}
of the ladder, and a non-end column exists in every run."""
import sys
from family import get
from strips import Strip
from strip_structure import side_rows
from strip_exhaustive import ladder
dmax = int(sys.argv[1]) if len(sys.argv) > 1 else 21
for d in range(3, dmax + 1, 2):
    for mirror in (False, True):
        C = get(d, mirror)
        if d >= 5 or True:
            rows = {s: side_rows(C, mirror)[s][0] for s in "HTR"}
            for s in "HTR":
                assert len(rows[s]) == d
                m = sum(1 << q for q in rows[s])
                assert all((m & f).bit_count() % 2 == 0 for f in C.masks)
            for a, b in (("H", "T"), ("H", "R"), ("T", "R")):
                common = rows[a] & rows[b]
                assert len(common) == 1 and len(C.qfaces[next(iter(common))]) == 1
        for side in "HTR":
            st = Strip(d, side, mirror)
            U, G, col, end_us = ladder(st)
            wset = frozenset(col.values())
            big_rows = side_rows(st.big, mirror)
            assert sum(1 for s in "HTR" if big_rows[s][0] == wset) == 1, (d, side, mirror)
            assert len(end_us) == 2 and all(any(u not in end_us for u in Uk) for Uk in U)
print(f"side-row checks passed for 3 <= d <= {dmax}, both orientations, all strips")
