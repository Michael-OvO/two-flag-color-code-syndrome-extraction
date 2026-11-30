"""Lemma (per-key evaluation): reduction to per-key minima and the min-plus DP.

The minimum over all block-pattern tuples (E_b) in (F_2^8)^B of
sum_b kappa(E_b) + mu(sum_b key_b(E_b) + (0,1)) is evaluated literally
(all 256^B tuples, vectorised) and compared with the min-plus DP over
per-key minima, with and without dominance pruning.  D5 (B=1) and D7 (B=3);
for D9 (B=6) the DP with and without pruning are compared."""
import numpy as np

from common import (LOGICAL_KEY, Code, Report, canonical_placements, kappa, load_valid, min_bad_weight, mu_table,
                    random_schedules, rng)

SEED = 29
LITERAL_SAMPLES = ((5, 300, 60), (7, 25, 10))       # (d, random schedules, listed valid schedules)
D9_SAMPLES = (3, 2)                                 # (random schedules, listed valid schedules)


def literal_minimum(code: Code, table: np.ndarray, mu: np.ndarray, d: int) -> int:
    """The minimum over every pattern tuple, capped at d; for codes with one or three blocks."""
    tolls = np.minimum(table, d).astype(np.int64)
    keys = [code.block_keys(row) for row in code.w8]
    fixed_cost = mu.astype(np.int64)
    if len(keys) == 1:
        return int(min(d, np.min(tolls + fixed_cost[keys[0] ^ LOGICAL_KEY])))
    assert len(keys) == 3
    # the 256^2 pattern pairs of the last two blocks as arrays, the pattern of the first block in a loop
    pair_keys = (keys[1][:, None] ^ keys[2][None, :]).ravel()
    pair_tolls = (tolls[:, None] + tolls[None, :]).ravel()
    best = d
    for E in range(256):
        totals = tolls[E] + pair_tolls + fixed_cost[pair_keys ^ keys[0][E] ^ LOGICAL_KEY]
        best = min(best, int(totals.min()))
    return best


def sample_schedules(gen, d: int, n_random: int, n_valid: int) -> list[tuple]:
    """Random schedules followed by listed valid schedules of D_d, as (pi, seq)."""
    placements = canonical_placements()
    cases = random_schedules(n_random, gen)
    valid = load_valid(d)
    if valid:
        for i in gen.choice(len(valid), n_valid, replace=False):
            placement_id, pi = valid[int(i)]
            cases.append((pi, placements[placement_id]))
    return cases


def main() -> int:
    report = Report("minplus_dp")
    gen = rng(SEED)
    for d, n_random, n_valid in LITERAL_SAMPLES:
        code = Code(d)
        mu = mu_table(d, d)
        cases = sample_schedules(gen, d, n_random, n_valid)
        mismatches = 0
        for pi, seq in cases:
            table = kappa(pi, seq, cap=d)
            literal = literal_minimum(code, table, mu, d)
            pruned = min_bad_weight(code, table, d, prune=True, fixed_cost=mu)
            unpruned = min_bad_weight(code, table, d, prune=False, fixed_cost=mu)
            mismatches += not (literal == pruned == unpruned)
        report.check(f"D{d}: literal tuple minimum == DP (pruned) == DP (unpruned)", mismatches == 0,
                     f"{len(cases)} schedules, {mismatches} mismatches")
    code = Code(9)
    mu = mu_table(9, 9)
    cases = sample_schedules(gen, 9, *D9_SAMPLES)
    mismatches = 0
    values = []
    for pi, seq in cases:
        table = kappa(pi, seq, cap=9)
        pruned = min_bad_weight(code, table, 9, prune=True, fixed_cost=mu)
        unpruned = min_bad_weight(code, table, 9, prune=False, fixed_cost=mu)
        values.append(pruned)
        mismatches += pruned != unpruned
    report.check("D9: DP pruned == unpruned", mismatches == 0, f"{len(cases)} schedules, values {values}")
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
