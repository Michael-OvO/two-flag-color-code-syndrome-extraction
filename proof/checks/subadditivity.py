"""Lemma (subadditivity): kappa(E + E') <= kappa(E) + kappa(E') for every
gadget table and mu_d(s + s') <= mu_d(s) + mu_d(s') for the code tables;
also kappa(0) = 0 and mu(0) = 0.

Exhaustive over all pattern pairs for all 954 canonical base tables, the
36 admissible single-flag tables, the bare table and the weight-4 table;
exhaustive over all state pairs for mu_3, mu_5; random state pairs for mu_7,
mu_9 (capped tables are checked, which is what the verifier uses)."""
import itertools

import numpy as np

from common import IDENTITY, Report, base_kappa, canonical_placements, events, kappa_from_columns, mu_table, rng, suffix_columns, w4_kappa


def subadditive(T):
    n = len(T)
    E = np.arange(n)
    lhs = T[E[:, None] ^ E[None, :]]
    rhs = T[:, None] + T[None, :]
    return bool(np.all(lhs <= rhs)) and T[0] == 0


def main() -> int:
    rep = Report("subadditivity")
    P = canonical_placements()
    bad = sum(not subadditive(base_kappa(s)) for s in P)
    rep.check("kappa subadditive, all 954 two-flag base tables", bad == 0, f"{bad} failures")
    singles = ["".join("F" if i in (a, b) else "D" for i in range(10)) for a, b in itertools.combinations(range(10), 2)]
    singles = [s for s in singles if "D" in s[s.index("F"):s.rindex("F")]]
    tabs = [kappa_from_columns(suffix_columns(events(IDENTITY, s))) for s in singles]
    tabs.append(kappa_from_columns(suffix_columns(events(IDENTITY, "D" * 8))))
    bad = sum(not subadditive(t) for t in tabs)
    rep.check("kappa subadditive, 36 single-flag and the bare table", bad == 0 and len(singles) == 36,
              f"{len(singles)} single-flag strings, {bad} failures")
    rep.check("kappa subadditive, weight-4 table", subadditive(w4_kappa()))
    g = rng(37)
    for d in (3, 5):
        mu = mu_table(d, d).astype(np.int64)
        rep.check(f"mu_{d} (capped at {d}) subadditive, all state pairs", subadditive(mu), f"{len(mu)} states")
    for d, k in ((7, 2_000_000), (9, 2_000_000)):
        mu = mu_table(d, d).astype(np.int64)
        a = g.integers(0, len(mu), k)
        b = g.integers(0, len(mu), k)
        ok = bool(np.all(mu[a ^ b] <= mu[a] + mu[b])) and mu[0] == 0
        rep.check(f"mu_{d} (capped at {d}) subadditive, random pairs", ok, f"{k} pairs")
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
