"""Lemma B (adding a flag never lowers kappa): kappa_S >= kappa_{S minus f}
pointwise, for every string S and flag f (window empty or not).

Proof step checked: forgetting the f-coordinate maps the columns of S onto
the columns of S - f plus two extra vectors, each 0 or equal to a column of
S - f.  Exhaustive: all 2970 two-flag strings and both flags; all 45
single-flag strings against the bare gadget; consequence kappa_S >= kappa_bare
for all 2970 strings."""
import itertools
from collections import Counter

import numpy as np

from common import IDENTITY, Report, delete_flag, events, kappa_from_columns, labelled_strings, suffix_columns


def cols(seq):
    return suffix_columns(events(IDENTITY, seq))


def tab(seq):
    return kappa_from_columns(cols(seq))


def main() -> int:
    rep = Report("lemma_b")
    bare = tab("D" * 8)
    bad_mono = bad_proj = bad_bare = 0
    n = 0
    for s in labelled_strings():
        T = tab(s)
        bad_bare += bool(np.any(T < bare))
        for f in "12":
            n += 1
            red = delete_flag(s, f)
            bad_mono += bool(np.any(T < tab(red)))
            fb = 1 << (int(f) - 1)
            proj = Counter((dm, fm & ~fb) for dm, fm in cols(s))
            base = Counter(cols(red))
            extra = proj - base
            ok = sum(extra.values()) == 2 and (proj - extra) == base and all(v == (0, 0) or v in base for v in extra)
            bad_proj += not ok
    rep.check("kappa_S >= kappa_(S - f), all 2970 strings, both flags", bad_mono == 0, f"{n} cases, {bad_mono} failures")
    rep.check("projection: cols(S) -> cols(S - f) + two vectors in cols(S - f) or 0", bad_proj == 0, f"{bad_proj} failures")
    rep.check("kappa_S >= kappa_bare, all 2970 strings", bad_bare == 0)
    singles = ["".join("F" if i in (x, y) else "D" for i in range(10)) for x, y in itertools.combinations(range(10), 2)]
    rep.check("single-flag kappa >= kappa_bare, all 45 strings", all(np.all(tab(s) >= bare) for s in singles))
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
