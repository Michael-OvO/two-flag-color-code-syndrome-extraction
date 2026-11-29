"""Lemma (lifting) and the nesting results of T8.

With eta_d(E; b) = mu_d(key_b(E) + (0,1)) for a local pattern E on block b:
(a) eta_7(E; D7 row 2) <= eta_5(E; D5 row 7) + 2 for all 256 E (it fails
    for D7 rows 4 and 6, also checked);
(b) eta_9(E; D9 row 2) <= eta_5(E; D5 row 7) + 4 for all 256 E;
hence a D5 violation kappa(E) + eta_5(E) <= 4 gives a D7 (resp. D9) bad set
of size <= 6 (resp. <= 8): D7-valid <= D5-valid and D9-valid <= D5-valid.
(c) single-block D7 -> D9 lifting: eta_9(E; row b) <= eta_7(E; row b) + 2 for
    the rows b = 2, 4, 6 (D9 rows 0-11 are the D7 rows 0-11), all 256 E; with
    the single-block sufficiency of single_block.py this gives D9 <= D7;
(d) the multi-block analogue mu_9(l + sum_b key9_b(E_b)) <= mu_7(l + sum_b
    key7_b(E_b)) + 2 over all pattern tuples (E_b) on the block subsets
    {2,4}, {2,6}, {4,6}, {2,4,6}: the numbers of violating tuples are
    counted (it holds only on {2,4});
(e) the inclusions on the results sets (if present)."""
import numpy as np

from common import Code, Report, load_valid, mu_table


def m_table(d, row, cap):
    code = Code(d)
    mu = mu_table(d, cap).astype(np.int64)
    return mu[code.block_keys(row) ^ 1]


def main() -> int:
    rep = Report("lifting")
    m5 = m_table(5, 7, 8)
    m7 = m_table(7, 2, 10)
    m9 = m_table(9, 2, 12)
    rep.check("eta_7(E; D7 row 2) <= eta_5(E; D5 row 7) + 2, all 256 E", bool(np.all(m7 <= m5 + 2)),
              f"max slack {int((m5 + 2 - m7).max())}, equality on {int((m7 == m5 + 2).sum())} patterns")
    rep.check("eta_9(E; D9 row 2) <= eta_5(E; D5 row 7) + 4, all 256 E", bool(np.all(m9 <= m5 + 4)),
              f"equality on {int((m9 == m5 + 4).sum())} patterns")
    rep.check("equality in both inequalities on 220 patterns",
              int((m7 == m5 + 2).sum()) == 220 and int((m9 == m5 + 4).sum()) == 220)
    c7, c9 = Code(7), Code(9)
    rep.check("D9 rows 0-11 have the supports of D7 rows 0-11", c9.checks[:12] == c7.checks[:12])
    ok = True
    for row in (2, 4, 6):
        a = m_table(7, row, 10)
        b = m_table(9, row, 12)
        ok &= bool(np.all(b <= a + 2))
    rep.check("single-block D7 -> D9 lifting eta_9(E;b) <= eta_7(E;b) + 2 on rows 2, 4, 6", ok)
    other = {row: bool(np.all(m_table(7, row, 10) <= m5 + 2)) for row in (4, 6)}
    rep.check("D5 -> D7 lifting fails on D7 rows 4 and 6 (the row choice in (a) matters)",
              other == {4: False, 6: False}, str(other))
    mu7 = mu_table(7, 10).astype(np.int64)
    mu9 = mu_table(9, 12).astype(np.int64)
    viol = {}
    for blocks in ((2, 4), (2, 6), (4, 6), (2, 4, 6)):
        k7 = np.zeros(1, dtype=np.int64)
        k9 = np.zeros(1, dtype=np.int64)
        for row in blocks:
            k7 = (k7[:, None] ^ c7.block_keys(row)[None, :]).ravel()
            k9 = (k9[:, None] ^ c9.block_keys(row)[None, :]).ravel()
        viol["+".join(map(str, blocks))] = int(np.sum(mu9[k9 ^ 1] > mu7[k7 ^ 1] + 2))
    rep.note("multi-block D7 -> D9 lifting: violating pattern tuples", viol)
    rep.check("multi-block lifting violations 0 / 16 / 976 / 75,776 on {2,4} / {2,6} / {4,6} / {2,4,6}",
              viol == {"2+4": 0, "2+6": 16, "4+6": 976, "2+4+6": 75776}, str(viol))
    V = {d: load_valid(d) for d in (5, 7, 9)}
    if all(v is not None for v in V.values()):
        S = {d: set(v) for d, v in V.items()}
        rep.check("results: D7-valid <= D5-valid and D9-valid <= D5-valid (theorem)", S[7] <= S[5] and S[9] <= S[5])
        rep.check("results: D9-valid <= D7-valid", S[9] <= S[7], f"{len(S[7] - S[9])} in D7 only")
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
