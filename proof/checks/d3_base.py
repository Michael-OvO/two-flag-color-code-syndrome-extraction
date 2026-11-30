"""Theorem T0 (base case d = 3).

D3 has no weight-8 check, so w* = M_3(0, 1) = mu_3(0, 1) = 3 (by the
weight-4 neutrality lemma); checked by the code table, by the DP, by the
independent meet in the middle over all columns, and on the physical
one-round circuit with the full Pauli fault set (both sectors, XZ and ZX).
Contrast: with bare (unflagged) weight-4 gadgets the value drops to 2."""
from common import LOGICAL_KEY, Code, Report, column_keys, column_list, min_bad_weight, mitm_min_bad, mu_table
from sector_reduction import physical_keys, physical_min

BARE_W4_EVENTS = (("d", 0), ("d", 1), ("d", 2), ("d", 3))
SEARCH_BOUND = 3


def main() -> int:
    report = Report("d3_base")
    code = Code(3)
    report.check("D3 has no weight-8 checks", code.w8 == () and len(code.w4) == 3)
    report.check("mu_3(0,1) = 3", int(mu_table(3, 5)[LOGICAL_KEY]) == 3)
    report.check("reduction theorem: w* = 3", min_bad_weight(code, None, 3) == 3)
    report.check("independent MITM over all columns: w* = 3", mitm_min_bad(column_keys(code), SEARCH_BOUND) == 3)
    for order in ("XZ", "ZX"):
        report.check(f"physical one-round circuit, full Pauli faults ({order}): D = 3",
                     physical_min(physical_keys(code, None, None, order), SEARCH_BOUND) == 3)
    report.check("bare weight-4 gadgets: w* = 2",
                 mitm_min_bad(column_keys(code, w4_events=BARE_W4_EVENTS), SEARCH_BOUND) == 2)
    # An explicit bad pair: check 0 has support (0,1,2,3); the X fault before its third CNOT spreads to
    # q2, q3 (location column 2), and a data error on q4 completes it to the logical X on {2,3,4}.
    column = {label: (data, flags) for label, data, flags in column_list(code, w4_events=BARE_W4_EVENTS)}
    hook_data, hook_flags = column["w4[0]loc2"]
    error = hook_data ^ column["data4"][0]
    report.check("witness {sigma_(0,2), data q4}: X on {2,3,4}, zero syndrome, odd weight, no flags",
                 hook_data == 0b1100 and hook_flags == 0 and error == 0b11100 and code.syndrome(error) == 0
                 and error.bit_count() == 3)
    bad_columns = [label for label, (data, flags) in column.items()
                   if flags == 0 and code.syndrome(data) == 0 and data.bit_count() % 2]
    report.check("no single column of the bare-gadget model is bad (so w* = 2 exactly)", not bad_columns,
                 str(bad_columns))
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
