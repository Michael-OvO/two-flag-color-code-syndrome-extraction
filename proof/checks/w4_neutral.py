"""Lemma (the weight-4 gadgets are distance-neutral): M_d = mu_d.

(a) kappa_w4(E) >= min(|E|, 4 - |E|) for all 16 patterns of the gadget
    d0 F d1 d2 F d3 (table printed);
(b) hence every weight-4 move is dominated by a data move:
    mu_d(key_j(E)) <= kappa_w4(E) for every weight-4 check j of every code;
(c) M_d computed literally (BFS over syndrome, weight-4 flags and parity with
    every fixed column; d = 3, 5) and in the Cayley-graph form (d = 3, 5, 7)
    equals mu_d (all capped at d + 2);
(d) contrast: the bare weight-4 gadget d0 d1 d2 d3 violates (a)."""
import numpy as np

from common import Code, Report, kappa_from_columns, m_table_explicit, m_table_w4, mu_table, suffix_columns, w4_kappa

BARE_W4_EVENTS = (("d", 0), ("d", 1), ("d", 2), ("d", 3))
M_CAP_MARGIN = 2            # M_d and mu_d are compared capped at d + 2


def main() -> int:
    report = Report("w4_neutral")
    toll = w4_kappa()
    reduced_weight = np.array([min(E.bit_count(), 4 - E.bit_count()) for E in range(16)])
    report.note("kappa_w4", {format(E, "04b")[::-1]: int(toll[E]) for E in range(16)})
    report.check("kappa_w4(E) >= reduced weight min(|E|,4-|E|)", bool(np.all(toll >= reduced_weight)),
                 f"slack {[int(x) for x in toll - reduced_weight]}")
    for d in (3, 5, 7, 9):
        code = Code(d)
        mu = mu_table(d, d + 1)
        violations = sum(int(mu[int(code.block_keys(row)[E])]) > int(toll[E]) for row in code.w4 for E in range(16))
        report.check(f"D{d}: every weight-4 move dominated by data columns", violations == 0,
                     f"{len(code.w4)} weight-4 checks x 16 patterns, {violations} violations")
    for d in (3, 5):
        cap = d + M_CAP_MARGIN
        literal = m_table_explicit(Code(d), cap)
        mu = mu_table(d, cap)
        report.check(f"D{d}: literal M_d == mu_d (cap {cap})",
                     all(int(mu[key]) == literal.get(key, cap) for key in range(len(mu))))
    for d in (3, 5, 7):
        cap = d + M_CAP_MARGIN
        report.check(f"D{d}: Cayley-graph M_d == mu_d (cap {cap})",
                     bool(np.array_equal(m_table_w4(Code(d), cap), mu_table(d, cap).astype(np.int64))))
    bare_toll = kappa_from_columns(suffix_columns(BARE_W4_EVENTS), 4)
    report.check("bare weight-4 gadget is not neutral (contrast)", bool(np.any(bare_toll < reduced_weight)),
                 f"bare kappa {[int(x) for x in bare_toll]}")
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
