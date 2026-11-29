"""Theorem T3(b) (flag swap): exchanging the labels of the two flags maps the
location columns to the columns with the two flag coordinates exchanged, so
kappa is unchanged pointwise.  Exhaustive over all 2970 labelled strings
(hence over the 1908 admissible ones), with pi = id and a random pi; also:
the swap is a fixed-point-free involution preserving admissibility, so the
1908 admissible strings fall into 954 classes of size exactly 2."""
import numpy as np

from common import IDENTITY, Report, admissible, base_kappa, canonical, events, kappa_direct, labelled_strings, rng, suffix_columns, swap_flags


def swap_bits(fm):
    return ((fm & 1) << 1) | ((fm >> 1) & 1)


def main() -> int:
    rep = Report("flag_swap")
    g = rng(47)
    L = labelled_strings()
    bad_cols = bad_tab = bad_rand = 0
    for s in L:
        t = swap_flags(s)
        c, ct = suffix_columns(events(IDENTITY, s)), suffix_columns(events(IDENTITY, t))
        bad_cols += ct != [(dm, swap_bits(fm)) for dm, fm in c]
        bad_tab += not np.array_equal(base_kappa(s), base_kappa(t))
        pi = tuple(int(x) for x in g.permutation(8))
        bad_rand += not np.array_equal(kappa_direct(pi, s), kappa_direct(pi, t))
    rep.check("columns of swap(P) = columns of P with flag bits exchanged", bad_cols == 0, f"2970 strings, {bad_cols} failures")
    rep.check("kappa_{id,swap P} == kappa_{id,P} pointwise", bad_tab == 0, f"2970 strings, {bad_tab} failures")
    rep.check("kappa_{pi,swap P} == kappa_{pi,P} pointwise (random pi)", bad_rand == 0, f"{bad_rand} failures")
    inv = all(swap_flags(swap_flags(s)) == s and swap_flags(s) != s for s in L)
    adm = all(admissible(s) == admissible(swap_flags(s)) for s in L)
    rep.check("swap is a fixed-point-free involution", inv)
    rep.check("swap preserves admissibility", adm)
    A = [s for s in L if admissible(s)]
    classes = {}
    for s in A:
        classes.setdefault(canonical(s), set()).add(s)
    rep.check("1908 admissible strings form 954 swap classes of size 2",
              len(A) == 1908 and len(classes) == 954 and all(len(v) == 2 for v in classes.values()),
              f"{len(A)} admissible, {len(classes)} classes")
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
