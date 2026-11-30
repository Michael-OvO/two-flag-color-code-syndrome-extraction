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

from common import (IDENTITY, UNREACHABLE, W4_EVENTS, Report, events, kappa_from_columns, labelled_strings, rng,
                    single_flag_strings, suffix_columns)

SEED = 71
N_RANDOM = 400
BARE = "D" * 8


def extended_table(gadget_events, nbits: int = 8):
    """(min |V| over the subsets V of the extended family with data sum E and
    zero flag sum, for every E; whether in every such V the unit columns are
    exactly the flags that its location columns leave raised)."""
    location_columns = suffix_columns(gadget_events)
    flags_of_gadget = sorted({target for kind, target in gadget_events if kind == "f"})
    unit_columns = [(0, 1 << flag) for flag in flags_of_gadget]
    # one entry per subset V of the family, built up column by column
    data = np.zeros(1, dtype=np.int64)
    flags = np.zeros(1, dtype=np.int64)
    size = np.zeros(1, dtype=np.int64)
    location_flags = np.zeros(1, dtype=np.int64)        # flag sum of the location columns of V
    units = np.zeros(1, dtype=np.int64)                 # the unit columns of V, as a flag mask
    for data_mask, flag_mask in location_columns:
        data = np.concatenate([data, data ^ data_mask])
        flags = np.concatenate([flags, flags ^ flag_mask])
        size = np.concatenate([size, size + 1])
        location_flags = np.concatenate([location_flags, location_flags ^ flag_mask])
        units = np.concatenate([units, units])
    for _, flag_mask in unit_columns:
        data = np.concatenate([data, data])
        flags = np.concatenate([flags, flags ^ flag_mask])
        size = np.concatenate([size, size + 1])
        location_flags = np.concatenate([location_flags, location_flags])
        units = np.concatenate([units, units | flag_mask])
    flags_clear = flags == 0
    table = np.full(1 << nbits, UNREACHABLE, dtype=np.int64)
    np.minimum.at(table, data[flags_clear], size[flags_clear])
    return table, bool(np.all(units[flags_clear] == location_flags[flags_clear]))


def equals_kappa(gadget_events) -> bool:
    table, _ = extended_table(gadget_events)
    return np.array_equal(table, kappa_from_columns(suffix_columns(gadget_events)))


def main() -> int:
    report = Report("extended_columns")
    gen = rng(SEED)
    strings = labelled_strings()
    mismatches = structure_violations = 0
    for seq in strings:
        gadget_events = events(IDENTITY, seq)
        table, units_are_residual_flags = extended_table(gadget_events)
        mismatches += not np.array_equal(table, kappa_from_columns(suffix_columns(gadget_events)))
        structure_violations += not units_are_residual_flags
    report.check("extended-family minimum = kappa, all 2970 labelled placements, pi = id", mismatches == 0,
                 f"{len(strings)} placements, {mismatches} mismatches")
    report.check("zero flag sum: unit columns = residual flags of the location columns", structure_violations == 0,
                 f"{structure_violations} violations")
    mismatches = 0
    for _ in range(N_RANDOM):
        seq = strings[int(gen.integers(len(strings)))]
        pi = tuple(int(x) for x in gen.permutation(8))
        mismatches += not equals_kappa(events(pi, seq))
    report.check("extended-family minimum = kappa, random (P, pi)", mismatches == 0,
                 f"{N_RANDOM} samples, {mismatches} mismatches")
    single_flag = single_flag_strings()
    mismatches = sum(not equals_kappa(events(IDENTITY, seq)) for seq in single_flag + [BARE])
    report.check("extended-family minimum = kappa, 45 single-flag strings and the bare gadget",
                 mismatches == 0 and len(single_flag) == 45,
                 f"{len(single_flag)} single-flag strings, {mismatches} mismatches")
    table, units_are_residual_flags = extended_table(W4_EVENTS, nbits=4)
    report.check("extended-family minimum = kappa_4 (weight-4 gadget)",
                 np.array_equal(table, kappa_from_columns(suffix_columns(W4_EVENTS), 4)) and units_are_residual_flags,
                 f"table {table.tolist()}")
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
