"""Lemma (dominance pruning): if kappa(E) >= M_d(key_b(E)) then replacing E_b = E
by E_b = 0 in any block-pattern tuple does not increase
Phi(E_1..E_B) = sum_b kappa(E_b) + M_d(sum_b key_b(E_b) + (0,1)).

Checked literally on random tuples (with a dominated component) for D5, D7
and D9, and through the verdict: the DP with and without pruning agree."""
import numpy as np

from common import Code, Report, kappa, min_bad_weight, mu_table, random_schedules, rng


def objective(code, table, mu, Es):
    s = 0
    tot = 0
    for row, E in zip(code.w8, Es):
        s ^= int(code.block_keys(row)[E])
        tot += int(table[E])
    return tot + int(mu[s ^ 1])


def main() -> int:
    rep = Report("dominance")
    g = rng(41)
    for d, n_sched, n_tuples in ((5, 200, 50), (7, 80, 200), (9, 20, 400)):
        code = Code(d)
        mu = mu_table(d, d + 4)
        tested = viol = 0
        for pi, seq in random_schedules(n_sched, g):
            tab = kappa(pi, seq)
            for _ in range(n_tuples):
                Es = [int(x) for x in g.integers(0, 256, len(code.w8))]
                b = int(g.integers(len(code.w8)))
                row = code.w8[b]
                if tab[Es[b]] < mu[int(code.block_keys(row)[Es[b]])]:
                    continue
                tested += 1
                Ez = list(Es)
                Ez[b] = 0
                if objective(code, tab, mu, Ez) > objective(code, tab, mu, Es):
                    viol += 1
        rep.check(f"D{d}: zeroing a dominated component never increases the objective", viol == 0 and tested > 0,
                  f"{tested} dominated tuples tested, {viol} violations")
    for d, n in ((5, 300), (7, 60)):
        code = Code(d)
        mu = mu_table(d, d)
        mism = sum(min_bad_weight(code, kappa(pi, s, cap=d), d, True, mu) != min_bad_weight(code, kappa(pi, s, cap=d), d, False, mu)
                   for pi, s in random_schedules(n, g))
        rep.check(f"D{d}: verdict with pruning == without", mism == 0, f"{n} schedules, {mism} mismatches")
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
