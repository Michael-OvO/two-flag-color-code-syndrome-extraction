"""Lemma (orbit expansion, used by the C++ sweep) and the table counts of T5.

push(T, s) = T o s^{-1} (= T[time_index(s)]) is an action of S_8 on tables.
For the base table B_P of a placement let R_P be the lexicographically least
table of its orbit and tau_P the permutation with B_P = push(R_P, tau_P).
Then kappa_{pi,P} = push(B_P, pi) = push(R_P, pi o tau_P), so one canonical
representative per orbit and one tau per placement generate every schedule
table.  Checked on random (pi, P).

Counts (compared with twoflag/results/d5_summary.json): 547 distinct base
tables among the 954 placements (471 among the legacy 714; the tables include
location column 0; without it there are 588, and modulo E ~ E + 1_8, the
coarsest invariant the verdict depends on, 508); 470 orbits
(409); the number of distinct tables over all 954 x 8! schedules,
sum over orbits of 8!/|Stab(R)|, is 16,944,480 (14,908,320); the numbers of
distinct tables among the valid schedules are 524,520 / 12,336 / 10,048 for
d = 5 / 7 / 9, capped at d or not (T5, last row)."""
import numpy as np

from common import (IDENTITY, REPO, Report, all_perms, base_kappa, canonical_placements, events, kappa,
                    kappa_from_columns, legacy_pairs, legacy_sequence, load_valid, rng, suffix_columns, time_index,
                    time_index_matrix)


def lexmin(M):
    """Indices of all rows equal to the lexicographically least row of M."""
    cand = np.arange(len(M))
    for col in range(M.shape[1]):
        v = M[cand, col]
        cand = cand[v == v.min()]
        if len(cand) == 1:
            break
    return cand


def compose(a, b):
    return tuple(a[b[i]] for i in range(8))


def inverse(a):
    out = [0] * 8
    for i, x in enumerate(a):
        out[x] = i
    return tuple(out)


def distinct_rows(rows: np.ndarray) -> int:
    v = np.ascontiguousarray(rows.astype(np.int8)).view(np.dtype((np.void, rows.shape[1])))
    return len(np.unique(v))


def main() -> int:
    rep = Report("orbit_expansion")
    g = rng(61)
    P = canonical_placements()
    perms = all_perms()
    TI = time_index_matrix(perms)
    tabs = {s: base_kappa(s).astype(np.int8) for s in P}
    distinct = {}
    for s in P:
        distinct.setdefault(tabs[s].tobytes(), []).append(s)
    R_of, tau_of, orbit = {}, {}, {}
    for key, members in distinct.items():
        B = np.frombuffer(key, dtype=np.int8)
        M = B[TI]
        cand = lexmin(M)
        R = M[cand[0]].copy()
        sigma = tuple(int(x) for x in perms[cand[0]])
        tau = inverse(sigma)
        rk = R.tobytes()
        orbit[rk] = len(perms) // len(cand) if len(cand) > 1 else len(perms)
        if len(cand) > 1:          # all minimal rows found: |cand| = |Stab(R)|
            orbit[rk] = len(perms) // len(cand)
        for s in members:
            R_of[s], tau_of[s] = rk, tau
    bad = 0
    for s in P:
        R = np.frombuffer(R_of[s], dtype=np.int8)
        bad += not np.array_equal(R[time_index(tau_of[s])].astype(np.int64), base_kappa(s))
    rep.check("B_P == push(R_P, tau_P) for all 954 placements", bad == 0, f"{bad} failures")
    bad = 0
    for _ in range(3000):
        s = P[int(g.integers(len(P)))]
        pi = tuple(int(x) for x in g.permutation(8))
        R = np.frombuffer(R_of[s], dtype=np.int8).astype(np.int64)
        bad += not np.array_equal(kappa(pi, s), R[time_index(compose(pi, tau_of[s]))])
    rep.check("kappa_{pi,P} == push(R_P, pi o tau_P)", bad == 0, f"3000 random schedules, {bad} failures")
    leg = {legacy_sequence(i) for i in range(len(legacy_pairs()))}
    n_base = len(distinct)
    n_base_leg = len({tabs[s].tobytes() for s in P if s in leg})
    orbs = set(R_of.values())
    orbs_leg = {R_of[s] for s in P if s in leg}
    tot = sum(orbit[r] for r in orbs)
    tot_leg = sum(orbit[r] for r in orbs_leg)
    rep.check("547 distinct base tables (471 legacy)", (n_base, n_base_leg) == (547, 471), f"{n_base}, {n_base_leg}")
    # convention dependence: the tables include location column 0, sigma_0 = (1_8, 0) (zero key, zero flags)
    comp = np.arange(256) ^ 0xFF
    n_wo0 = len({kappa_from_columns(suffix_columns(events(IDENTITY, s))[1:]).astype(np.int8).tobytes() for s in P})
    n_sym = len({np.minimum(tabs[s], tabs[s][comp]).tobytes() for s in P})
    rep.check("588 distinct base tables without location column 0; 508 distinct modulo E ~ E + 1_8",
              (n_wo0, n_sym) == (588, 508), f"{n_wo0}, {n_sym}")
    rep.check("470 orbits (409 legacy)", (len(orbs), len(orbs_leg)) == (470, 409), f"{len(orbs)}, {len(orbs_leg)}")
    rep.check("distinct schedule tables 16,944,480 (14,908,320 legacy)", (tot, tot_leg) == (16944480, 14908320),
              f"{tot}, {tot_leg}")
    for d in (5, 7, 9):
        valid = load_valid(d)
        if valid is None:
            continue
        rows = np.empty((len(valid), 256), dtype=np.int8)
        for i, (pid, pi) in enumerate(valid):
            rows[i] = tabs[P[pid]][time_index(pi)]
        unc, cap = distinct_rows(rows), distinct_rows(np.minimum(rows, d))
        expect = {5: 524520, 7: 12336, 9: 10048}[d]
        rep.check(f"D{d}: {expect:,} distinct tables among the valid schedules (uncapped and capped at {d})",
                  unc == cap == expect, f"uncapped {unc}, capped {cap}")
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
