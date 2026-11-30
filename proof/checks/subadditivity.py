"""Lemma (subadditivity): kappa(E + E') <= kappa(E) + kappa(E') for every
gadget table and mu_d(s + s') <= mu_d(s) + mu_d(s') for the code tables;
also kappa(0) = 0 and mu(0) = 0.

Exhaustive over all pattern pairs for all 954 canonical base tables, the
36 admissible single-flag tables, the bare table and the weight-4 table;
exhaustive over all state pairs for mu_3, mu_5; random state pairs for mu_7,
mu_9 (capped tables are checked, which is what the verifier uses)."""
import numpy as np

from common import (IDENTITY, Report, admissible, base_kappa, canonical_placements, events, kappa_from_columns,
                    mu_table, rng, single_flag_strings, suffix_columns, w4_kappa)

SEED = 37
BARE = "D" * 8
N_RANDOM_PAIRS = 2_000_000


def subadditive(table: np.ndarray) -> bool:
    """table[a ^ b] <= table[a] + table[b] for all index pairs, and table[0] == 0."""
    index = np.arange(len(table))
    return bool(np.all(table[index[:, None] ^ index[None, :]] <= table[:, None] + table[None, :])) and table[0] == 0


def main() -> int:
    report = Report("subadditivity")
    failures = sum(not subadditive(base_kappa(seq)) for seq in canonical_placements())
    report.check("kappa subadditive, all 954 two-flag base tables", failures == 0, f"{failures} failures")
    single_flag = [seq for seq in single_flag_strings() if admissible(seq)]
    tables = [kappa_from_columns(suffix_columns(events(IDENTITY, seq))) for seq in single_flag + [BARE]]
    failures = sum(not subadditive(table) for table in tables)
    report.check("kappa subadditive, 36 single-flag and the bare table", failures == 0 and len(single_flag) == 36,
                 f"{len(single_flag)} single-flag strings, {failures} failures")
    report.check("kappa subadditive, weight-4 table", subadditive(w4_kappa()))
    gen = rng(SEED)
    for d in (3, 5):
        mu = mu_table(d, d).astype(np.int64)
        report.check(f"mu_{d} (capped at {d}) subadditive, all state pairs", subadditive(mu), f"{len(mu)} states")
    for d in (7, 9):
        mu = mu_table(d, d).astype(np.int64)
        a = gen.integers(0, len(mu), N_RANDOM_PAIRS)
        b = gen.integers(0, len(mu), N_RANDOM_PAIRS)
        report.check(f"mu_{d} (capped at {d}) subadditive, random pairs",
                     bool(np.all(mu[a ^ b] <= mu[a] + mu[b])) and mu[0] == 0, f"{N_RANDOM_PAIRS} pairs")
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
