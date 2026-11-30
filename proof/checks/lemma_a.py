"""Lemma A (an empty-window flag can be deleted): if no data event lies
between the two events of flag f, then kappa_S = kappa_{S minus f}.

Checked on all 1062 inadmissible labelled strings (uncapped, pi = id and a
random pi), for every empty-window flag; when both windows are empty also
kappa_S = kappa_bare.  The column-multiset identities used in the proof are
verified case by case (h = number of events of the other flag g inside the
window of f, sigma = column right after the window, 0 if none):
  h = 0:  cols(S) = cols(S - f) + {sigma, sigma + u_f}
  h = 1:  cols(S) = cols(S - f) + {sigma + u_f, sigma + u_f + u_g}
  h = 2:  cols(S) = cols(S - f - g) + {sigma, sigma + u_f, sigma + u_f, sigma + u_f + u_g}
The 9 single-flag strings with adjacent flag events reduce to the bare gadget."""
from collections import Counter

import numpy as np

from common import (IDENTITY, Report, admissible, delete_flag, events, flag_chars, kappa_from_columns, labelled_strings,
                    rng, single_flag_strings, suffix_columns, window)

SEED = 53
BARE = "D" * 8


def columns(seq: str, pi=IDENTITY) -> list:
    return suffix_columns(events(pi, seq))


def table(seq: str, pi=IDENTITY) -> np.ndarray:
    return kappa_from_columns(columns(seq, pi))


def window_is_empty(seq: str, flag: str) -> bool:
    """No data event between the two events of ``flag``."""
    first, second = window(seq, flag)
    return "D" not in seq[first:second]


def multiset_identity_holds(seq: str, flag: str, other: str, n_other_inside: int) -> bool:
    """The identity of the docstring for the empty-window flag ``flag`` (f) and h = ``n_other_inside``."""
    u_f = (0, 1 << (int(flag) - 1))
    u_fg = (0, u_f[1] | 1 << (int(other) - 1))
    all_columns = columns(seq)
    _, window_end = window(seq, flag)
    sigma = all_columns[window_end + 1] if window_end + 1 < len(all_columns) else (0, 0)

    def plus(column, unit):
        return column[0] ^ unit[0], column[1] ^ unit[1]

    without_flag = delete_flag(seq, flag)
    if n_other_inside == 0:
        reduced, extra = without_flag, [sigma, plus(sigma, u_f)]
    elif n_other_inside == 1:
        reduced, extra = without_flag, [plus(sigma, u_f), plus(sigma, u_fg)]
    else:
        reduced = delete_flag(without_flag, other)
        extra = [sigma, plus(sigma, u_f), plus(sigma, u_f), plus(sigma, u_fg)]
    return Counter(all_columns) == Counter(columns(reduced)) + Counter(extra)


def main() -> int:
    report = Report("lemma_a")
    gen = rng(SEED)
    bare = table(BARE)
    cases_by_h = Counter()
    table_failures = random_order_failures = multiset_failures = bare_failures = 0
    for seq in labelled_strings():
        if admissible(seq):
            continue
        for flag in flag_chars(seq):
            if not window_is_empty(seq, flag):
                continue
            other = "2" if flag == "1" else "1"
            first, second = window(seq, flag)
            n_other_inside = seq[first + 1:second].count(other)
            cases_by_h[n_other_inside] += 1
            without_flag = delete_flag(seq, flag)
            table_failures += not np.array_equal(table(seq), table(without_flag))
            pi = tuple(int(x) for x in gen.permutation(8))
            random_order_failures += not np.array_equal(table(seq, pi), table(without_flag, pi))
            multiset_failures += not multiset_identity_holds(seq, flag, other, n_other_inside)
        if all(window_is_empty(seq, flag) for flag in flag_chars(seq)):
            bare_failures += not np.array_equal(table(seq), bare)
    report.note("empty-window (string, flag) pairs by h", dict(sorted(cases_by_h.items())))
    report.check("kappa_S == kappa_(S - f), all inadmissible strings", table_failures == 0,
                 f"{sum(cases_by_h.values())} cases, {table_failures} failures")
    report.check("same with a random pi", random_order_failures == 0, f"{random_order_failures} failures")
    report.check("both windows empty: kappa_S == kappa_bare", bare_failures == 0)
    report.check("column-multiset identities for h = 0, 1, 2", multiset_failures == 0,
                 f"{multiset_failures} failures")
    adjacent = [seq for seq in single_flag_strings() if window_is_empty(seq, "F")]
    report.check("9 adjacent single-flag strings reduce to the bare gadget",
                 len(adjacent) == 9 and all(np.array_equal(table(seq), bare) for seq in adjacent))
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
