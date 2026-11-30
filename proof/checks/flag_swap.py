"""Theorem T3(b) (flag swap): exchanging the labels of the two flags maps the
location columns to the columns with the two flag coordinates exchanged, so
kappa is unchanged pointwise.  Exhaustive over all 2970 labelled strings
(hence over the 1908 admissible ones), with pi = id and a random pi; also:
the swap is a fixed-point-free involution preserving admissibility, so the
1908 admissible strings fall into 954 classes of size exactly 2."""
import numpy as np

from common import (IDENTITY, Report, admissible, base_kappa, canonical, events, kappa_direct, labelled_strings, rng,
                    suffix_columns, swap_flags)

SEED = 47


def exchange_flag_bits(flag_mask: int) -> int:
    return ((flag_mask & 1) << 1) | ((flag_mask >> 1) & 1)


def main() -> int:
    report = Report("flag_swap")
    gen = rng(SEED)
    strings = labelled_strings()
    column_failures = table_failures = random_order_failures = 0
    for seq in strings:
        swapped = swap_flags(seq)
        columns = suffix_columns(events(IDENTITY, seq))
        swapped_columns = suffix_columns(events(IDENTITY, swapped))
        column_failures += swapped_columns != [(data, exchange_flag_bits(flags)) for data, flags in columns]
        table_failures += not np.array_equal(base_kappa(seq), base_kappa(swapped))
        pi = tuple(int(x) for x in gen.permutation(8))
        random_order_failures += not np.array_equal(kappa_direct(pi, seq), kappa_direct(pi, swapped))
    report.check("columns of swap(P) = columns of P with flag bits exchanged", column_failures == 0,
                 f"2970 strings, {column_failures} failures")
    report.check("kappa_{id,swap P} == kappa_{id,P} pointwise", table_failures == 0,
                 f"2970 strings, {table_failures} failures")
    report.check("kappa_{pi,swap P} == kappa_{pi,P} pointwise (random pi)", random_order_failures == 0,
                 f"{random_order_failures} failures")
    report.check("swap is a fixed-point-free involution",
                 all(swap_flags(swap_flags(seq)) == seq and swap_flags(seq) != seq for seq in strings))
    report.check("swap preserves admissibility", all(admissible(seq) == admissible(swap_flags(seq)) for seq in strings))
    admissible_strings = [seq for seq in strings if admissible(seq)]
    classes = {}
    for seq in admissible_strings:
        classes.setdefault(canonical(seq), set()).add(seq)
    report.check("1908 admissible strings form 954 swap classes of size 2",
                 len(admissible_strings) == 1908 and len(classes) == 954
                 and all(len(members) == 2 for members in classes.values()),
                 f"{len(admissible_strings)} admissible, {len(classes)} classes")
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
