"""Lemma (dominance): if kappa(E) >= M_d(key_b(E)) then replacing E_b = E
by E_b = 0 in any block-pattern tuple does not increase
Phi(E_1..E_B) = sum_b kappa(E_b) + M_d(sum_b key_b(E_b) + (0,1)).

Checked literally on random tuples (with a dominated component) for D5, D7
and D9, and through the verdict: the DP with and without pruning agree."""
from common import LOGICAL_KEY, Code, Report, kappa, min_bad_weight, mu_table, random_schedules, rng

SEED = 41
TUPLE_SAMPLES = ((5, 200, 50), (7, 80, 200), (9, 20, 400))      # (d, schedules, pattern tuples per schedule)
VERDICT_SAMPLES = ((5, 300), (7, 60))                           # (d, schedules)
MU_CAP_MARGIN = 4       # the tuple check uses uncapped tolls and mu capped at d + 4


def objective(code: Code, table, mu, patterns) -> int:
    """Phi for one pattern per block."""
    state = 0
    tolls = 0
    for row, E in zip(code.w8, patterns):
        state ^= int(code.block_keys(row)[E])
        tolls += int(table[E])
    return tolls + int(mu[state ^ LOGICAL_KEY])


def check_tuples(report: Report, gen, d: int, n_schedules: int, n_tuples: int) -> None:
    code = Code(d)
    mu = mu_table(d, d + MU_CAP_MARGIN)
    n_blocks = len(code.w8)
    tested = violations = 0
    for pi, seq in random_schedules(n_schedules, gen):
        table = kappa(pi, seq)
        for _ in range(n_tuples):
            patterns = [int(E) for E in gen.integers(0, 256, n_blocks)]
            block = int(gen.integers(n_blocks))
            E = patterns[block]
            if table[E] < mu[int(code.block_keys(code.w8[block])[E])]:
                continue                            # not dominated
            tested += 1
            zeroed = list(patterns)
            zeroed[block] = 0
            violations += objective(code, table, mu, zeroed) > objective(code, table, mu, patterns)
    report.check(f"D{d}: zeroing a dominated component never increases the objective",
                 violations == 0 and tested > 0, f"{tested} dominated tuples tested, {violations} violations")


def check_verdict(report: Report, gen, d: int, n_schedules: int) -> None:
    code = Code(d)
    mu = mu_table(d, d)
    mismatches = 0
    for pi, seq in random_schedules(n_schedules, gen):
        table = kappa(pi, seq, cap=d)
        mismatches += min_bad_weight(code, table, d, True, mu) != min_bad_weight(code, table, d, False, mu)
    report.check(f"D{d}: verdict with pruning == without", mismatches == 0,
                 f"{n_schedules} schedules, {mismatches} mismatches")


def main() -> int:
    report = Report("dominance")
    gen = rng(SEED)
    for d, n_schedules, n_tuples in TUPLE_SAMPLES:
        check_tuples(report, gen, d, n_schedules, n_tuples)
    for d, n_schedules in VERDICT_SAMPLES:
        check_verdict(report, gen, d, n_schedules)
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
