"""Proposition (contrast with Chamberland-Beverland): no two-flag weight-8 gadget
of our form (one ancilla, two flags each coupled exactly twice) is a CB
"2-flag circuit" (CB Def. 6 with t = 2), for any of the 2970 labelled event
strings and any CNOT order.

CB Def. 6: for every set of v <= t faults producing a data error E with
min(wt E, wt E X(S)) > v, some flag must fire.  It suffices to exhibit one
violating fault set; X-type faults suffice (a Z part only increases the
weights).  Single X-type faults of the gadget have effects: a location column
(a "hook"), a data unit vector, or a flag unit vector (a flag measurement
fault).  The property does not depend on the CNOT order pi (relabelling
preserves weights)."""
import itertools

from common import IDENTITY, Report, events, labelled_strings, suffix_columns

WEIGHT = 8          # weight of the check: E and E X(S) have weights |E| and 8 - |E|


def reduced_weight(data_mask: int) -> int:
    """min(wt E, wt E X(S)): the weight of E up to the stabilizer X(S)."""
    return min(data_mask.bit_count(), WEIGHT - data_mask.bit_count())


def violations(seq: str):
    """How the gadget violates CB Def. 6: ('v1', set()) if a single unflagged
    hook has reduced weight > 1; else ('v2', {kinds of violating fault pairs});
    ('none', set()) if neither."""
    hooks = suffix_columns(events(IDENTITY, seq))
    if any(flags == 0 and reduced_weight(data) > 1 for data, flags in hooks):
        return "v1", set()
    faults = ([("hook", column) for column in hooks] + [("data", (1 << q, 0)) for q in range(WEIGHT)]
              + [("flag", (0, 1)), ("flag", (0, 2))])
    pair_kinds = set()
    for (kind_a, (data_a, flags_a)), (kind_b, (data_b, flags_b)) in itertools.combinations(faults, 2):
        if flags_a == flags_b and reduced_weight(data_a ^ data_b) > 2:
            pair_kinds.add("+".join(sorted((kind_a, kind_b))))
    return ("v2", pair_kinds) if pair_kinds else ("none", set())


def main() -> int:
    report = Report("cb_contrast")
    strings = labelled_strings()
    n_one_fault = n_satisfying = 0
    strings_with_kind = {"hook+hook": 0, "flag+hook": 0}        # pair kind -> strings with such a violating pair
    strings_with_kinds = {}                                     # the set of all its pair kinds -> strings
    for seq in strings:
        level, pair_kinds = violations(seq)
        if level == "v1":
            n_one_fault += 1
        elif level == "none":
            n_satisfying += 1
        else:
            for kind in pair_kinds:
                strings_with_kind[kind] = strings_with_kind.get(kind, 0) + 1
            kinds = "+".join(sorted(pair_kinds))
            strings_with_kinds[kinds] = strings_with_kinds.get(kinds, 0) + 1
    n_two_faults = len(strings) - n_one_fault - n_satisfying
    report.note("fail_v1", n_one_fault)
    report.note("fail_v2_by_type_present", strings_with_kind)
    report.note("fail_v2_by_type_combination", strings_with_kinds)
    report.check("no two-flag gadget is a CB 2-flag circuit", n_satisfying == 0,
                 f"{len(strings)} labelled strings: {n_one_fault} fail with one fault, {n_two_faults} with two, "
                 f"{n_satisfying} satisfy CB Def. 6")
    report.check("counts consistent with the literature-review enumeration (2358 at v=1, 612 at v=2)",
                 n_one_fault == 2358 and n_two_faults == 612, f"v1={n_one_fault} v2={n_two_faults}")
    report.check("v=2 violations: hook+flag-measurement in 512, hook+hook in 610 (both 510, only the first 2, "
                 "only the second 100)",
                 strings_with_kind == {"hook+hook": 610, "flag+hook": 512}
                 and strings_with_kinds == {"flag+hook+hook+hook": 510, "hook+hook": 100, "flag+hook": 2},
                 f"{strings_with_kind}; {strings_with_kinds}")
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
