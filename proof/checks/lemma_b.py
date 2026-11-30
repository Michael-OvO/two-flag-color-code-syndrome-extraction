"""Lemma B (adding a flag never lowers kappa): kappa_S >= kappa_{S minus f}
pointwise, for every string S and flag f (window empty or not).

Proof step checked: forgetting the f-coordinate maps the columns of S onto
the columns of S - f plus two extra vectors, each 0 or equal to a column of
S - f.  Exhaustive: all 2970 two-flag strings and both flags; all 45
single-flag strings against the bare gadget; consequence kappa_S >= kappa_bare
for all 2970 strings."""
from collections import Counter

import numpy as np

from common import (IDENTITY, Report, delete_flag, events, kappa_from_columns, labelled_strings, single_flag_strings,
                    suffix_columns)

BARE = "D" * 8


def columns(seq: str) -> list:
    return suffix_columns(events(IDENTITY, seq))


def table(seq: str) -> np.ndarray:
    return kappa_from_columns(columns(seq))


def projection_step_holds(seq: str, flag: str) -> bool:
    """Forgetting the coordinate of ``flag`` maps cols(S) onto cols(S - f) plus two
    vectors, each 0 or a column of S - f."""
    flag_bit = 1 << (int(flag) - 1)
    projected = Counter((data, flags & ~flag_bit) for data, flags in columns(seq))
    reduced = Counter(columns(delete_flag(seq, flag)))
    extra = projected - reduced
    return (sum(extra.values()) == 2 and projected - extra == reduced
            and all(column == (0, 0) or column in reduced for column in extra))


def main() -> int:
    report = Report("lemma_b")
    bare = table(BARE)
    monotonicity_failures = projection_failures = bare_failures = n_cases = 0
    for seq in labelled_strings():
        with_flags = table(seq)
        bare_failures += bool(np.any(with_flags < bare))
        for flag in "12":
            n_cases += 1
            monotonicity_failures += bool(np.any(with_flags < table(delete_flag(seq, flag))))
            projection_failures += not projection_step_holds(seq, flag)
    report.check("kappa_S >= kappa_(S - f), all 2970 strings, both flags", monotonicity_failures == 0,
                 f"{n_cases} cases, {monotonicity_failures} failures")
    report.check("projection: cols(S) -> cols(S - f) + two vectors in cols(S - f) or 0", projection_failures == 0,
                 f"{projection_failures} failures")
    report.check("kappa_S >= kappa_bare, all 2970 strings", bare_failures == 0)
    report.check("single-flag kappa >= kappa_bare, all 45 strings",
                 all(np.all(table(seq) >= bare) for seq in single_flag_strings()))
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
