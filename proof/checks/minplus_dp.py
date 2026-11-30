"""Lemma (per-key reduction and min-plus evaluation).

The minimum over all block-pattern tuples (E_b) in (F_2^8)^B of
sum_b kappa(E_b) + mu(sum_b key_b(E_b) + (0,1)) is evaluated literally
(all 256^B tuples, vectorised) and compared with the min-plus DP over
per-key minima, with and without dominance pruning.  D5 (B=1) and D7 (B=3);
for D9 (B=6) the DP with and without pruning are compared."""
import numpy as np

from common import (Code, Report, canonical_placements, kappa, load_valid, min_bad_weight, mu_table,
                    random_schedules, rng)


def literal_min(code, table, mu, d):
    t = np.minimum(table, d).astype(np.int64)
    keys = [code.block_keys(r) for r in code.w8]
    m = mu.astype(np.int64)
    if len(keys) == 1:
        return int(min(d, np.min(t + m[keys[0] ^ 1])))
    assert len(keys) == 3
    k46 = (keys[1][:, None] ^ keys[2][None, :]).ravel()
    t46 = (t[:, None] + t[None, :]).ravel()
    best = d
    for E2 in range(256):
        tot = t[E2] + t46 + m[(k46 ^ keys[0][E2]) ^ 1]
        best = min(best, int(tot.min()))
    return best


def main() -> int:
    rep = Report("minplus_dp")
    g = rng(29)
    P = canonical_placements()
    for d, n_rand, n_valid in ((5, 300, 60), (7, 25, 10)):
        code = Code(d)
        mu = mu_table(d, d)
        cases = random_schedules(n_rand, g)
        valid = load_valid(d)
        if valid:
            for i in g.choice(len(valid), n_valid, replace=False):
                pid, pi = valid[int(i)]
                cases.append((pi, P[pid]))
        mism = 0
        for pi, seq in cases:
            tab = kappa(pi, seq, cap=d)
            lit = literal_min(code, tab, mu, d)
            a = min_bad_weight(code, tab, d, prune=True, fixed_cost=mu)
            b = min_bad_weight(code, tab, d, prune=False, fixed_cost=mu)
            mism += not (lit == a == b)
        rep.check(f"D{d}: literal tuple minimum == DP (pruned) == DP (unpruned)", mism == 0,
                  f"{len(cases)} schedules, {mism} mismatches")
    code = Code(9)
    mu9 = mu_table(9, 9)
    cases = random_schedules(3, g)
    valid = load_valid(9)
    if valid:
        for i in g.choice(len(valid), 2, replace=False):
            pid, pi = valid[int(i)]
            cases.append((pi, P[pid]))
    mism = 0
    vals = []
    for pi, seq in cases:
        tab = kappa(pi, seq, cap=9)
        a = min_bad_weight(code, tab, 9, prune=True, fixed_cost=mu9)
        b = min_bad_weight(code, tab, 9, prune=False, fixed_cost=mu9)
        vals.append(a)
        mism += a != b
    rep.check("D9: DP pruned == unpruned", mism == 0, f"{len(cases)} schedules, values {vals}")
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
