"""Theorem T2 (relabelling): kappa_{pi,P}(E) = kappa_{id,P}(pi^{-1} E), where
(pi^{-1} E) has time bit g equal to local bit pi(g) of E.  The table computed
directly from the columns of (pi, P) is compared with the base table read
through pi; the push-forward is a group action (Pi_{pi o sigma} = Pi_pi Pi_sigma);
and the location columns of (pi, P) are the images of those of (id, P) under
the permutation of local indices."""
import numpy as np

from common import (IDENTITY, Report, base_kappa, canonical_placements, events, kappa_direct, labelled_strings,
                    rng, suffix_columns, time_index)

SEED = 31
N_CANONICAL = 1500
N_OTHER = 500               # samples of each of the other three checks


def push(table: np.ndarray, pi) -> np.ndarray:
    """The table E -> table[pi^{-1} E]."""
    return table[time_index(pi)]


def random_order(gen) -> tuple:
    return tuple(int(x) for x in gen.permutation(8))


def count_table_mismatches(gen, strings, n_samples: int) -> int:
    """Samples with kappa_{pi,P} != push(kappa_{id,P}, pi), P drawn from ``strings``."""
    mismatches = 0
    for _ in range(n_samples):
        seq = strings[int(gen.integers(len(strings)))]
        pi = random_order(gen)
        mismatches += not np.array_equal(kappa_direct(pi, seq), push(base_kappa(seq), pi))
    return mismatches


def apply_order(pi, time_pattern: int) -> int:
    """The local pattern pi T of a time pattern T."""
    return sum(1 << pi[g] for g in range(8) if time_pattern >> g & 1)


def main() -> int:
    report = Report("relabeling")
    gen = rng(SEED)
    placements = canonical_placements()
    mismatches = count_table_mismatches(gen, placements, N_CANONICAL)
    report.check("kappa_{pi,P} == kappa_{id,P} o pi^{-1} (canonical placements)", mismatches == 0,
                 f"{N_CANONICAL} cases, {mismatches} mismatches")
    mismatches = count_table_mismatches(gen, labelled_strings(), N_OTHER)
    report.check("same identity on arbitrary labelled strings (incl. empty windows)", mismatches == 0,
                 f"{N_OTHER} cases, {mismatches} mismatches")
    mismatches = 0
    for _ in range(N_OTHER):
        table = gen.integers(0, 9, 256)
        a, b = random_order(gen), random_order(gen)
        a_after_b = tuple(a[b[i]] for i in range(8))
        mismatches += not np.array_equal(push(table, a_after_b), push(push(table, b), a))
    report.check("push-forward is a group action", mismatches == 0, f"{N_OTHER} cases, {mismatches} mismatches")
    mismatches = 0
    for _ in range(N_OTHER):
        seq = placements[int(gen.integers(len(placements)))]
        pi = random_order(gen)
        base_columns = suffix_columns(events(IDENTITY, seq))
        columns = suffix_columns(events(pi, seq))
        for (base_data, base_flags), (data, flags) in zip(base_columns, columns):
            mismatches += apply_order(pi, base_data) != data or base_flags != flags
    report.check("columns of (pi,P) = Pi(columns of (id,P))", mismatches == 0, f"{mismatches} mismatching columns")
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
