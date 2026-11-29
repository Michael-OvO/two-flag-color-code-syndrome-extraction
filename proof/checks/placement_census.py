"""Theorem T4(a) (placement census).

Counts: 2970 labelled event strings (8 'D', two '1', two '2'); 1908
admissible (each flag window contains a data event); 954 swap classes; 1062
inadmissible (531 classes).  Gap description: an admissible string is
determined by the gap pairs of the two flags (gap g = between data events
g-1 and g, g = 0..8) and the order of the flag events inside shared gaps;
the canonical counts by number of shared gaps are 378 / 504 / 72.
Legacy space (Definition legacy): 630 ordered pairs A < B of distinct gap
pairs (lexicographic; flag 1 on A; in every gap the flag events are written
start 1, end 1, start 2, end 2) and 84 chained pairs A = (a,b), B = (b,c)
with a twist at gap b (order start 1, start 2, end 2, end 1 there).  The 714
legacy sequences are distinct canonical admissible strings.  Classified by
the number s of shared gaps, by which gaps are shared (the first gap of both
flags, the last gap of both, or the end gap of one and the start gap of the
other, "chain") and by the relation of the two windows as position
intervals (disjoint, crossing, nested), the legacy space contains every
class except the 168 nested classes with one shared first or last gap
(84 + 84) and the 72 classes with two shared gaps (36 nested, 36 crossing).
If the twoflag package is importable, its placement list is compared
read-only."""
import itertools
import sys

from common import REPO, Report, admissible, canonical, canonical_placements, labelled_strings, legacy_pairs, legacy_sequence


def gaps(seq, f):
    """Gap index of each event of flag f (number of data events before it)."""
    out = []
    nd = 0
    for ch in seq:
        if ch == "D":
            nd += 1
        elif ch == f:
            out.append(nd)
    return tuple(out)


def relation(seq):
    """Relation of the two flag windows as position intervals."""
    a1 = seq.index("1")
    b1 = seq.index("1", a1 + 1)
    a2 = seq.index("2")
    b2 = seq.index("2", a2 + 1)
    if b1 < a2 or b2 < a1:
        return "disjoint"
    if a1 < a2 < b1 < b2 or a2 < a1 < b2 < b1:
        return "crossing"
    return "nested"


def main() -> int:
    rep = Report("placement_census")
    L = labelled_strings()
    A = [s for s in L if admissible(s)]
    I = [s for s in L if not admissible(s)]
    C = canonical_placements()
    CI = sorted({canonical(s) for s in I})
    rep.check("2970 labelled strings = C(12,4) * 6", len(L) == 2970 == len(set(L)) == 495 * 6)
    rep.check("1908 admissible, 1062 inadmissible", (len(A), len(I)) == (1908, 1062))
    rep.check("954 canonical admissible, 531 canonical inadmissible", (len(C), len(CI)) == (954, 531))
    desc = {}
    by_shared_lab = {0: 0, 1: 0, 2: 0}
    for s in A:
        g1, g2 = gaps(s, "1"), gaps(s, "2")
        assert g1[0] < g1[1] and g2[0] < g2[1]
        desc.setdefault((g1, g2), []).append(s)
        by_shared_lab[len(set(g1) & set(g2))] += 1
    mult_ok = all(len(v) == 2 ** len(set(k[0]) & set(k[1])) for k, v in desc.items())
    rep.check("admissible strings <-> (gap pair 1, gap pair 2, orders in shared gaps)",
              len(desc) == 36 * 36 and mult_ok, f"{len(desc)} gap-pair pairs")
    by_shared = {0: 0, 1: 0, 2: 0}
    for s in C:
        by_shared[len(set(gaps(s, "1")) & set(gaps(s, "2")))] += 1
    rep.check("labelled counts by shared gaps 756/1008/144", by_shared_lab == {0: 756, 1: 1008, 2: 144}, str(by_shared_lab))
    rep.check("canonical counts by shared gaps 378/504/72", by_shared == {0: 378, 1: 504, 2: 72}, str(by_shared))
    leg = [legacy_sequence(i) for i in range(len(legacy_pairs()))]
    Cset = set(C)
    rep.check("714 legacy sequences: distinct, canonical, admissible",
              len(leg) == 714 and len(set(leg)) == 714 and all(canonical(s) == s and admissible(s) for s in leg))
    rep.check("legacy map is injective into the 954", set(leg) <= Cset)
    miss = sorted(Cset - set(leg))
    sh = {}
    for s in miss:
        k = len(set(gaps(s, "1")) & set(gaps(s, "2")))
        sh[k] = sh.get(k, 0) + 1
    rep.check("240 missing classes, all with a shared gap (168 one, 72 two)", len(miss) == 240 and sh == {1: 168, 2: 72},
              str(sh))
    pairs = legacy_pairs()
    rep.check("legacy rule: 630 unordered pairs of distinct gap pairs + 84 chained pairs with a twist",
              sum(t == -1 for _, _, t in pairs) == 630 and sum(t != -1 for _, _, t in pairs) == 84)
    legset = set(leg)
    table = {}
    for s in C:
        g1, g2 = gaps(s, "1"), gaps(s, "2")
        k = len(set(g1) & set(g2))
        kind = "-" if k != 1 else ("first" if g1[0] == g2[0] else "last" if g1[1] == g2[1] else "chain")
        key = (k, kind, relation(s), s in legset)
        table[key] = table.get(key, 0) + 1
    expected = {(0, "-", "crossing", True): 126, (0, "-", "disjoint", True): 126, (0, "-", "nested", True): 126,
                (1, "chain", "crossing", True): 84, (1, "chain", "disjoint", True): 84,
                (1, "first", "crossing", True): 84, (1, "first", "nested", False): 84,
                (1, "last", "crossing", True): 84, (1, "last", "nested", False): 84,
                (2, "-", "crossing", False): 36, (2, "-", "nested", False): 36}
    rep.check("legacy space = all classes except one shared first/last gap with nested windows (84 + 84) "
              "and two shared gaps (36 nested + 36 crossing)", table == expected, str(sorted(table.items())))
    try:
        sys.path.insert(0, str(REPO))
        from twoflag.schedule import all_placements, legacy_to_canonical
        tp = tuple(all_placements())
        ltc = legacy_to_canonical()
        rep.check("twoflag placement list equals ours (same ids)", tp == C)
        rep.check("twoflag legacy map equals ours", [C[i] for i in ltc] == leg)
    except Exception as exc:  # pragma: no cover
        rep.note("twoflag comparison", f"skipped ({exc!r})")
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
