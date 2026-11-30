"""Lemma (extended columns): with C+(S) = {sigma_k : k in [12]} plus the unit
flag columns u_f = (0, e_f),

    kappa_S(E) = min{ |V| : V subset of C+(S), sum V = (E, 0) }.

The right-hand side is evaluated by enumerating all subsets of the extended
family (2^14 for two flags) and compared with the defining minimisation of
|Y| + |phi(Y)| over the subsets Y of location columns: exhaustively for all
2970 labelled placements at pi = id, for random (P, pi), for all 45
single-flag strings and the bare gadget, and for the weight-4 gadget.  It is
also checked, for every subset V with zero flag sum, that the unit columns in
V are exactly the flags left unbalanced by its location columns (the first
step of the proof)."""
import numpy as np

from common import (UNREACHABLE, IDENTITY, W4_EVENTS, Report, events, kappa_from_columns, labelled_strings, rng,
                    suffix_columns)


def flag_bits(evs):
    return sorted({x for kind, x in evs if kind == "f"})


def extended_table(evs, nbits=8, structure=False):
    """min |V| over subsets V of the extended family with zero flag sum.

    With structure=True also verifies, for every subset V with zero flag sum,
    that its unit columns equal the residual flags of its location columns."""
    cols = suffix_columns(evs)
    fb = flag_bits(evs)
    fam = list(cols) + [(0, 1 << f) for f in fb]
    m = len(cols)
    data = np.zeros(1, dtype=np.int64)
    flags = np.zeros(1, dtype=np.int64)
    size = np.zeros(1, dtype=np.int64)
    loc_flags = np.zeros(1, dtype=np.int64)   # flag sum of the location columns only
    units = np.zeros(1, dtype=np.int64)       # mask of unit columns used
    for i, (dm, fm) in enumerate(fam):
        data = np.concatenate([data, data ^ dm])
        flags = np.concatenate([flags, flags ^ fm])
        size = np.concatenate([size, size + 1])
        if i < m:
            loc_flags = np.concatenate([loc_flags, loc_flags ^ fm])
            units = np.concatenate([units, units])
        else:
            loc_flags = np.concatenate([loc_flags, loc_flags])
            units = np.concatenate([units, units | fm])
    sel = flags == 0
    t = np.full(1 << nbits, UNREACHABLE, dtype=np.int64)
    np.minimum.at(t, data[sel], size[sel])
    ok_struct = True
    if structure:
        ok_struct = bool(np.all(units[sel] == loc_flags[sel]))
    return t, ok_struct


def main() -> int:
    rep = Report("extended_columns")
    g = rng(71)
    L = labelled_strings()
    bad = bad_struct = 0
    for s in L:
        evs = events(IDENTITY, s)
        ext, ok = extended_table(evs, structure=True)
        bad += not np.array_equal(ext, kappa_from_columns(suffix_columns(evs)))
        bad_struct += not ok
    rep.check("extended-family minimum = kappa, all 2970 labelled placements, pi = id", bad == 0,
              f"{len(L)} placements, {bad} mismatches")
    rep.check("zero flag sum: unit columns = residual flags of the location columns", bad_struct == 0,
              f"{bad_struct} violations")
    bad = 0
    n = 400
    for _ in range(n):
        s = L[int(g.integers(len(L)))]
        pi = tuple(int(x) for x in g.permutation(8))
        evs = events(pi, s)
        ext, _ = extended_table(evs)
        bad += not np.array_equal(ext, kappa_from_columns(suffix_columns(evs)))
    rep.check("extended-family minimum = kappa, random (P, pi)", bad == 0, f"{n} samples, {bad} mismatches")
    singles = ["".join("F" if i in (a, b) else "D" for i in range(10)) for a in range(10) for b in range(a + 1, 10)]
    bad = 0
    for s in singles + ["D" * 8]:
        evs = events(IDENTITY, s)
        ext, _ = extended_table(evs)
        bad += not np.array_equal(ext, kappa_from_columns(suffix_columns(evs)))
    rep.check("extended-family minimum = kappa, 45 single-flag strings and the bare gadget",
              bad == 0 and len(singles) == 45, f"{len(singles)} single-flag strings, {bad} mismatches")
    ext, ok = extended_table(W4_EVENTS, nbits=4, structure=True)
    rep.check("extended-family minimum = kappa_4 (weight-4 gadget)",
              np.array_equal(ext, kappa_from_columns(suffix_columns(W4_EVENTS), 4)) and ok, f"table {ext.tolist()}")
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
