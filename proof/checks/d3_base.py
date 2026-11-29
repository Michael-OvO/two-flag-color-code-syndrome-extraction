"""Theorem T0 (base case d = 3).

D3 has no weight-8 check, so w* = M_3(0, 1) = mu_3(0, 1) = 3 (by the
weight-4 neutrality lemma); checked by the code table, by the DP, by the
independent meet-in-the-middle over all columns, and on the physical
one-round circuit with the full Pauli fault set (both sectors, XZ and ZX).
Contrast: with bare (unflagged) weight-4 gadgets the value drops to 2."""
from common import Code, Report, column_keys, column_list, min_bad_weight, mitm_min_bad, mu_table
from sector_reduction import physical_keys, physical_min


def main() -> int:
    rep = Report("d3_base")
    code = Code(3)
    rep.check("D3 has no weight-8 checks", code.w8 == () and len(code.w4) == 3)
    rep.check("mu_3(0,1) = 3", int(mu_table(3, 5)[1]) == 3)
    rep.check("reduction theorem: w* = 3", min_bad_weight(code, None, 3) == 3)
    rep.check("independent MITM over all columns: w* = 3", mitm_min_bad(column_keys(code), 3) == 3)
    for order in ("XZ", "ZX"):
        rep.check(f"physical one-round circuit, full Pauli faults ({order}): D = 3",
                  physical_min(physical_keys(code, None, None, order), 3) == 3)
    bare = (("d", 0), ("d", 1), ("d", 2), ("d", 3))
    rep.check("bare weight-4 gadgets: w* = 2", mitm_min_bad(column_keys(code, w4_events=bare), 3) == 2)
    # explicit witness: bare gadget of row 0 = (0,1,2,3), location column k = 2 (X on q2, q3) plus data column q4
    cols = {lab: (dm, fm) for lab, dm, fm in column_list(code, w4_events=bare)}
    dm, fm = cols["w4[0]loc2"]
    x = dm ^ cols["data4"][0]
    rep.check("witness {sigma_(0,2), data q4}: X on {2,3,4}, zero syndrome, odd weight, no flags",
              dm == 0b1100 and fm == 0 and x == 0b11100 and code.syndrome(x) == 0 and x.bit_count() == 3)
    single_bad = [lab for lab, (dm, fm) in cols.items() if fm == 0 and code.syndrome(dm) == 0 and dm.bit_count() % 2]
    rep.check("no single column of the bare-gadget model is bad (so w* = 2 exactly)", not single_bad, str(single_bad))
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
