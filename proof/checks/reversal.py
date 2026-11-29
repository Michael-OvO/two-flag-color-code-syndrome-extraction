"""Theorem T3(a) (time reversal) and the steps of its proof.

Reversal maps the schedule (pi, P) to (pi o r, rev P), r(g) = 7 - g: the
event sequence is run backwards.  Checked:
(a) column relation: sigma'_0 = sigma_0 and sigma'_k = sigma_{m-k} + (1_8, 0)
    for 1 <= k < m, for all 2970 labelled strings (pi = id and a random pi);
(b) min(kappa', kappa' o c) = min(kappa, kappa o c), c(E) = E + 1_8, for all
    2970 labelled placements at pi = id (tables built directly from the
    columns).  By T2(a), kappa_{rev(pi,P)} = kappa_{rev(id,P)} o Pi_pi^{-1} and
    kappa_{pi,P} = kappa_{id,P} o Pi_pi^{-1}, and c commutes with Pi_pi^{-1},
    so this finite check covers every (pi, P); random (pi, P) corroborate;
(c) key_b(E + 1_8) = key_b(E) for every weight-8 block of D5, D7, D9;
(d) the per-key minima of kappa and kappa' agree on every block of D5, D7,
    D9 (all 954 placements, one random pi each; (b) and (c) already imply it
    for every pi, by the proof of T3(a));
(e) w* agrees on sampled D5, D7, D9 schedules;
(f) reversal is a fixed-point-free involution of the 954 x 8! schedules;
(g) the valid sets in twoflag/results are closed under reversal (if present).
It also reports how many placements have kappa' != kappa pointwise (915 of
954 at pi = id) and that kappa' = kappa o c never holds, which is why the
symmetry is stated for key minima and not for tables."""
import numpy as np

from common import (IDENTITY, REVERSAL, Code, Report, all_perms, canonical, canonical_placements, events,
                    kappa, kappa_direct, labelled_strings, load_valid, min_bad_weight, mu_table, per_key_min,
                    random_schedules, reverse_string, rng, suffix_columns)

FULL = 0xFF
COMP = np.arange(256) ^ FULL


def rev(pi, seq):
    return tuple(pi[7 - g] for g in range(8)), reverse_string(seq)


def main() -> int:
    rep = Report("reversal")
    g = rng(43)
    bad_ev = bad_col = 0
    for s in labelled_strings():
        for pi in (IDENTITY, tuple(int(x) for x in g.permutation(8))):
            pr, sr = rev(pi, s)
            ev, evr = events(pi, s), events(pr, sr)
            bad_ev += evr != ev[::-1]
            c, cr = suffix_columns(ev), suffix_columns(evr)
            m = len(c)
            ok = cr[0] == c[0] and all(cr[k] == (c[m - k][0] ^ FULL, c[m - k][1]) for k in range(1, m))
            bad_col += not ok
    rep.check("events of the reversed schedule = reversed events", bad_ev == 0, f"{bad_ev} failures")
    rep.check("sigma'_0 = sigma_0, sigma'_k = sigma_(m-k) + (1_8,0)", bad_col == 0,
              f"2970 strings x 2 orders, {bad_col} failures")
    P = canonical_placements()
    bad = 0
    for s in labelled_strings():
        K = kappa_direct(IDENTITY, s)
        Kr = kappa_direct(REVERSAL, reverse_string(s))
        bad += not np.array_equal(np.minimum(K, K[COMP]), np.minimum(Kr, Kr[COMP]))
    rep.check("min(kappa', kappa' o c) == min(kappa, kappa o c), all 2970 labelled placements (pi = id)", bad == 0,
              f"{bad} failures")
    differ = comp_eq = 0
    for s in P:
        K = kappa_direct(IDENTITY, s)
        Kr = kappa_direct(REVERSAL, reverse_string(s))
        differ += not np.array_equal(K, Kr)
        comp_eq += np.array_equal(Kr, K[COMP])
    rep.note("placements with kappa_{omega,P^R} != kappa_{id,P} pointwise", differ)
    rep.check("kappa_{omega,P^R} != kappa_{id,P} for 915 of the 954 P, and kappa_{omega,P^R} = kappa_{id,P} o c for none",
              differ == 915 and comp_eq == 0, f"{differ} differ, {comp_eq} equal to kappa o c")
    bad = 0
    for pi, s in random_schedules(400, g):
        pr, sr = rev(pi, s)
        K, Kr = kappa_direct(pi, s), kappa_direct(pr, sr)
        bad += not np.array_equal(np.minimum(K, K[COMP]), np.minimum(Kr, Kr[COMP]))
    rep.check("same identity for random (pi, P)", bad == 0, f"400 schedules, {bad} failures")
    for d in (5, 7, 9):
        code = Code(d)
        ok = all(np.array_equal(code.block_keys(row), code.block_keys(row)[COMP]) for row in code.w8)
        rep.check(f"D{d}: key_b(E + 1_8) == key_b(E) on all {len(code.w8)} blocks", ok)
    for d in (5, 7, 9):
        code = Code(d)
        bad = 0
        for s in P:
            pi = tuple(int(x) for x in g.permutation(8))
            pr, sr = rev(pi, s)
            K = kappa(pi, s, cap=d)
            Kr = kappa(pr, canonical(sr), cap=d)
            for row in code.w8:
                bk = code.block_keys(row)
                bad += per_key_min(K, bk) != per_key_min(Kr, bk)
        rep.check(f"D{d}: per-key minima of kappa and kappa' agree", bad == 0,
                  f"954 placements x {len(code.w8)} blocks, {bad} failures")
    for d, n in ((5, 1000), (7, 60), (9, 6)):
        code = Code(d)
        mu = mu_table(d, d)
        mism = 0
        vals = {}
        for pi, s in random_schedules(n, g):
            pr, sr = rev(pi, s)
            a = min_bad_weight(code, kappa(pi, s, cap=d), d, True, mu)
            b = min_bad_weight(code, kappa(pr, canonical(sr), cap=d), d, True, mu)
            mism += a != b
            vals[a] = vals.get(a, 0) + 1
        rep.check(f"D{d}: w*(S) == w*(rev S)", mism == 0, f"{n} schedules, {mism} mismatches, values {dict(sorted(vals.items()))}")
    index = {s: i for i, s in enumerate(P)}
    inv_ok = all(canonical(reverse_string(canonical(reverse_string(s)))) == s and canonical(reverse_string(s)) in index
                 for s in P)
    perms = all_perms()
    free = bool(np.all(np.any(perms[:, ::-1] != perms, axis=1)))
    rep.check("reversal is an involution of the 954 placements", inv_ok)
    rep.check("pi o r != pi for all 40320 pi (fixed-point free on schedules)", free)
    for d in (5, 7, 9):
        valid = load_valid(d)
        if valid is None:
            rep.note(f"D{d} valid set", "absent (skipped)")
            continue
        S = set(valid)
        img = {(index[canonical(reverse_string(P[pid]))], pi[::-1]) for pid, pi in valid}
        fixed = sum((index[canonical(reverse_string(P[pid]))], pi[::-1]) == (pid, pi) for pid, pi in valid)
        rep.check(f"D{d}: valid set closed under reversal, no fixed points", img == S and fixed == 0 and len(S) % 2 == 0,
                  f"{len(S)} valid, {len(S) // 2} reversal pairs")
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
