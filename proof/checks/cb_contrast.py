"""Proposition (contrast with Chamberland-Beverland): no two-flag weight-8 gadget
of our form (one ancilla, two flags each coupled exactly twice) is a CB
"2-flag circuit" (CB Def. 6 with t = 2), for any of the 2970 labelled event
strings and any CNOT order.

CB Def. 6: for every set of v <= t faults producing a data error E with
min(wt E, wt E X(S)) > v, some flag must fire.  It suffices to exhibit one
violating fault set; X-type faults suffice (a Z part only increases the
weights).  Single X-type faults of the gadget have effects: a location column
(suffix), a data unit vector, or a flag unit vector.  The property does not
depend on the CNOT order pi (relabelling preserves weights)."""
import itertools

from common import IDENTITY, Report, events, labelled_strings, suffix_columns


def violations(seq):
    """('v1', set()) if a single unflagged hook has reduced weight > 1, else
    ('v2', {types of violating fault pairs}) or ('none', set())."""
    loc = suffix_columns(events(IDENTITY, seq))
    red = lambda dm: min(dm.bit_count(), 8 - dm.bit_count())
    if any(fm == 0 and red(dm) > 1 for dm, fm in loc):
        return "v1", set()
    cols = ([("hook", c) for c in loc] + [("data", (1 << q, 0)) for q in range(8)]
            + [("flag", (0, 1)), ("flag", (0, 2))])
    found = set()
    for (ka, (da, fa)), (kb, (db, fb)) in itertools.combinations(cols, 2):
        if fa ^ fb == 0 and red(da ^ db) > 2:
            found.add("+".join(sorted((ka, kb))))
    return ("v2", found) if found else ("none", set())


def main() -> int:
    rep = Report("cb_contrast")
    n_v1 = n_none = 0
    has = {"hook+hook": 0, "flag+hook": 0}
    only = {}
    for s in labelled_strings():
        kind, found = violations(s)
        if kind == "v1":
            n_v1 += 1
        elif kind == "none":
            n_none += 1
        else:
            for f in found:
                has[f] = has.get(f, 0) + 1
            key = "+".join(sorted(found))
            only[key] = only.get(key, 0) + 1
    n = len(labelled_strings())
    rep.note("fail_v1", n_v1)
    rep.note("fail_v2_by_type_present", has)
    rep.note("fail_v2_by_type_combination", only)
    rep.check("no two-flag gadget is a CB 2-flag circuit", n_none == 0,
              f"{n} labelled strings: {n_v1} fail with one fault, {n - n_v1 - n_none} with two, {n_none} satisfy CB Def. 6")
    rep.check("counts consistent with the literature-review enumeration (2358 at v=1, 612 at v=2)",
              n_v1 == 2358 and n - n_v1 - n_none == 612, f"v1={n_v1} v2={n - n_v1 - n_none}")
    rep.check("v=2 violations: hook+flag-measurement in 512, hook+hook in 610 (both 510, only the first 2, "
              "only the second 100)",
              has == {"hook+hook": 610, "flag+hook": 512}
              and only == {"flag+hook+hook+hook": 510, "hook+hook": 100, "flag+hook": 2}, f"{has}; {only}")
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
