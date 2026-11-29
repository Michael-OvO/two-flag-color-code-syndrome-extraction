"""Corollary (D5 local criterion) and the danger profile of T8, exhaustively.

For D5 (one weight-8 block, row 7) let eta_5(E) = mu_5(key(E) + (0,1)), the
least number of data errors completing the hook pattern E to a nontrivial
logical.  The reduction theorem with B = 1 gives: S is D5-valid iff
kappa_S(E) >= 5 - eta_5(E) for every E (E = 0 included: eta_5(0) = 5).
Checked against the DP on random and listed schedules.  Reported, all
exhaustive: the danger profile (number of patterns E with each value of
eta_5); for every shell {eta_5 = v} the fraction of its patterns that the
bare toll q_pi already covers (q_pi(E) >= 5 - v), averaged over all 8! orders
pi; and, over all 794,880 listed D5-valid schedules, the number of tight
patterns (kappa_S(E) + eta_5(E) = 5): minimum, mean and maximum.  (The
single-block conditions for D7 and D9 are treated in single_block.py.)"""
import numpy as np

from common import (Code, Report, all_perms, base_kappa, canonical_placements, kappa, load_valid, min_bad_weight,
                    mu_table, random_schedules, rng, time_index_matrix)


def main() -> int:
    rep = Report("d5_local")
    g = rng(79)
    P = canonical_placements()
    code = Code(5)
    mu = mu_table(5, 6).astype(np.int64)
    m5 = np.minimum(mu[code.block_keys(code.w8[0]) ^ 1], 5)
    prof = {int(v): int((m5 == v).sum()) for v in np.unique(m5)}
    rep.note("danger profile #{E : eta_5(E) = v}", prof)
    rep.check("danger profile {1:10, 2:52, 3:116, 4:76, 5:2}, eta_5 = 5 exactly at E = 0 and E = 1_8",
              prof == {1: 10, 2: 52, 3: 116, 4: 76, 5: 2} and set(np.flatnonzero(m5 == 5).tolist()) == {0, 255})
    mism = 0
    cases = random_schedules(1000, g)
    valid = load_valid(5)
    if valid:
        for i in g.choice(len(valid), 300, replace=False):
            pid, pi = valid[int(i)]
            cases.append((pi, P[pid]))
    for pi, s in cases:
        t = kappa(pi, s, cap=5)
        local = bool(np.all(t + m5 >= 5))
        mism += local != (min_bad_weight(code, t, 5, True, mu_table(5, 5)) >= 5)
    rep.check("local criterion == reduction-theorem verdict", mism == 0, f"{len(cases)} schedules, {mism} mismatches")
    # exact shell coverage by the bare toll, averaged over all 8! orders
    perms = all_perms()
    TI = time_index_matrix(perms)                        # TI[i, E] = pi_i^{-1} E (local -> time)
    T = np.arange(256)
    bits = (T[:, None] >> np.arange(8)[None, :]) & 1
    q_id = (bits != np.concatenate([np.zeros((256, 1), dtype=bits.dtype), bits[:, :-1]], axis=1)).sum(axis=1)
    Q = q_id[TI]                                         # Q[i, E] = q_{pi_i}(E)
    cover = {}
    for v in range(1, 5):
        sel = m5 == v
        cover[v] = round(100 * float(np.mean(Q[:, sel] >= 5 - v)), 2)
    rep.note("exact mean % of shell {eta_5 = v} covered by the bare toll (over all 8! orders)", cover)
    rep.check("shell coverage 75.71 / 91.07 / 97.54 / 100 %", cover == {1: 75.71, 2: 91.07, 3: 97.54, 4: 100.0},
              str(cover))
    if valid:
        by_pid = {}
        for pid, pi in valid:
            by_pid.setdefault(pid, []).append(pi)
        counts = []
        for pid, pis in by_pid.items():
            B = np.minimum(base_kappa(P[pid]), 5)
            ti = time_index_matrix(np.array(pis, dtype=np.int64))
            counts.append(((B[ti] + m5[None, :]) == 5).sum(axis=1))
        counts = np.concatenate(counts)
        stats = (int(counts.min()), round(float(counts.mean()), 3), int(counts.max()))
        rep.note("tight patterns per D5-valid schedule, all 794,880 (min, mean, max)", stats)
        rep.check("every D5-valid schedule is tight on 10..23 patterns (E = 0 included), mean 15.147",
                  len(counts) == 794880 and stats == (10, 15.147, 23), str(stats))
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
