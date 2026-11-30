"""Theorem T4(a) and Proposition (placement census).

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
import sys

from common import (REPO, Report, admissible, canonical, canonical_placements, labelled_strings, legacy_pairs,
                    legacy_sequence, window)

# (shared gaps, which gap is shared, window relation, in the legacy space): number of canonical placements
EXPECTED_CLASSES = {
    (0, "-", "crossing", True): 126, (0, "-", "disjoint", True): 126, (0, "-", "nested", True): 126,
    (1, "chain", "crossing", True): 84, (1, "chain", "disjoint", True): 84,
    (1, "first", "crossing", True): 84, (1, "first", "nested", False): 84,
    (1, "last", "crossing", True): 84, (1, "last", "nested", False): 84,
    (2, "-", "crossing", False): 36, (2, "-", "nested", False): 36,
}


def gaps(seq: str, flag: str) -> tuple:
    """The gap of each event of ``flag``: the number of data events before it."""
    out = []
    n_data = 0
    for ch in seq:
        if ch == "D":
            n_data += 1
        elif ch == flag:
            out.append(n_data)
    return tuple(out)


def n_shared_gaps(seq: str) -> int:
    return len(set(gaps(seq, "1")) & set(gaps(seq, "2")))


def shared_gap_kind(seq: str) -> str:
    """Which gap the two flags share, for a string with exactly one shared gap; '-' otherwise."""
    if n_shared_gaps(seq) != 1:
        return "-"
    gaps1, gaps2 = gaps(seq, "1"), gaps(seq, "2")
    if gaps1[0] == gaps2[0]:
        return "first"
    return "last" if gaps1[1] == gaps2[1] else "chain"


def window_relation(seq: str) -> str:
    """Relation of the two flag windows as intervals of event positions."""
    start1, end1 = window(seq, "1")
    start2, end2 = window(seq, "2")
    if end1 < start2 or end2 < start1:
        return "disjoint"
    if start1 < start2 < end1 < end2 or start2 < start1 < end2 < end1:
        return "crossing"
    return "nested"


def check_counts(report: Report) -> None:
    strings = labelled_strings()
    admissible_strings = [seq for seq in strings if admissible(seq)]
    inadmissible_strings = [seq for seq in strings if not admissible(seq)]
    placements = canonical_placements()
    inadmissible_classes = {canonical(seq) for seq in inadmissible_strings}
    report.check("2970 labelled strings = C(12,4) * 6", len(strings) == 2970 == len(set(strings)) == 495 * 6)
    report.check("1908 admissible, 1062 inadmissible",
                 (len(admissible_strings), len(inadmissible_strings)) == (1908, 1062))
    report.check("954 canonical admissible, 531 canonical inadmissible",
                 (len(placements), len(inadmissible_classes)) == (954, 531))
    strings_of_gap_pairs = {}
    labelled_by_shared = {0: 0, 1: 0, 2: 0}
    for seq in admissible_strings:
        gaps1, gaps2 = gaps(seq, "1"), gaps(seq, "2")
        assert gaps1[0] < gaps1[1] and gaps2[0] < gaps2[1]
        strings_of_gap_pairs.setdefault((gaps1, gaps2), []).append(seq)
        labelled_by_shared[n_shared_gaps(seq)] += 1
    # two orders of the flag events in every shared gap
    multiplicities_ok = all(len(members) == 2 ** len(set(gaps1) & set(gaps2))
                            for (gaps1, gaps2), members in strings_of_gap_pairs.items())
    report.check("admissible strings <-> (gap pair 1, gap pair 2, orders in shared gaps)",
                 len(strings_of_gap_pairs) == 36 * 36 and multiplicities_ok,
                 f"{len(strings_of_gap_pairs)} gap-pair pairs")
    canonical_by_shared = {0: 0, 1: 0, 2: 0}
    for seq in placements:
        canonical_by_shared[n_shared_gaps(seq)] += 1
    report.check("labelled counts by shared gaps 756/1008/144", labelled_by_shared == {0: 756, 1: 1008, 2: 144},
                 str(labelled_by_shared))
    report.check("canonical counts by shared gaps 378/504/72", canonical_by_shared == {0: 378, 1: 504, 2: 72},
                 str(canonical_by_shared))


def check_legacy_space(report: Report, legacy: list) -> None:
    placements = canonical_placements()
    report.check("714 legacy sequences: distinct, canonical, admissible",
                 len(legacy) == 714 and len(set(legacy)) == 714
                 and all(canonical(seq) == seq and admissible(seq) for seq in legacy))
    report.check("legacy map is injective into the 954", set(legacy) <= set(placements))
    missing = sorted(set(placements) - set(legacy))
    missing_by_shared = {}
    for seq in missing:
        missing_by_shared[n_shared_gaps(seq)] = missing_by_shared.get(n_shared_gaps(seq), 0) + 1
    report.check("240 missing classes, all with a shared gap (168 one, 72 two)",
                 len(missing) == 240 and missing_by_shared == {1: 168, 2: 72}, str(missing_by_shared))
    twists = [twist for _, _, twist in legacy_pairs()]
    report.check("legacy rule: 630 unordered pairs of distinct gap pairs + 84 chained pairs with a twist",
                 sum(twist == -1 for twist in twists) == 630 and sum(twist != -1 for twist in twists) == 84)
    in_legacy = set(legacy)
    classes = {}
    for seq in placements:
        key = (n_shared_gaps(seq), shared_gap_kind(seq), window_relation(seq), seq in in_legacy)
        classes[key] = classes.get(key, 0) + 1
    report.check("legacy space = all classes except one shared first/last gap with nested windows (84 + 84) "
                 "and two shared gaps (36 nested + 36 crossing)", classes == EXPECTED_CLASSES,
                 str(sorted(classes.items())))


def compare_with_twoflag(report: Report, legacy: list) -> None:
    try:
        sys.path.insert(0, str(REPO))
        from twoflag.schedule import all_placements, legacy_to_canonical
        placements = canonical_placements()
        report.check("twoflag placement list equals ours (same ids)", tuple(all_placements()) == placements)
        report.check("twoflag legacy map equals ours", [placements[i] for i in legacy_to_canonical()] == legacy)
    except Exception as exc:  # pragma: no cover
        report.note("twoflag comparison", f"skipped ({exc!r})")


def main() -> int:
    report = Report("placement_census")
    legacy = [legacy_sequence(i) for i in range(len(legacy_pairs()))]
    check_counts(report)
    check_legacy_space(report, legacy)
    compare_with_twoflag(report, legacy)
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
