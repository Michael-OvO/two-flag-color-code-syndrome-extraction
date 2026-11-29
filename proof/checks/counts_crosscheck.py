"""Theorem T5 (counts): cross-checks of the sweep results and an independent
recount at d = 5, plus a full re-verification of the D7 valid list.

(a) results files: |valid| = 794,880 / 17,664 / 14,592 for d = 5 / 7 / 9;
    restricted to the legacy 714 placements 679,680 / 16,128 / 13,056; the
    non-legacy placements contribute 115,200 (on 40 placements) at D5 and
    1,536 (on 16) at D7 and D9, and these two non-legacy sets are identical;
    nesting D9 <= D7 <= D5 with 3,072 schedules D7-valid but D9-invalid.
(b) independent D5 recount over all 954 x 8! schedules with the exact
    one-block formula w* = min_E kappa(E) + mu_5(key(E) + (0,1)) (reduction
    theorem with B = 1), vectorised over S_8: exact set equality with the
    results file, the full histogram, and the legacy-714 histogram of
    RESEARCH_LOG C4 (2: 1,209,600; 3: 10,198,080; 4: 16,701,120; 5: 679,680).
(c) D7: every listed D7-valid schedule has w*_7 = 7 (min-plus DP,
    deduplicated by capped table), and 3,000 sampled D5-valid schedules that
    are not listed have w*_7 < 7 (schedules outside D5-valid are D7-invalid
    by the lifting lemma)."""
import numpy as np

from common import (Code, Report, all_perms, base_kappa, canonical_placements, kappa, legacy_pairs, legacy_sequence,
                    load_valid, min_bad_weight, mu_table, perm_pattern_matrix, rng)


def main() -> int:
    rep = Report("counts_crosscheck")
    g = rng(67)
    P = canonical_placements()
    leg = {legacy_sequence(i) for i in range(len(legacy_pairs()))}
    legid = {i for i, s in enumerate(P) if s in leg}
    V = {d: load_valid(d) for d in (5, 7, 9)}
    if all(v is not None for v in V.values()):
        S = {d: set(v) for d, v in V.items()}
        exp = {5: (794880, 679680, 115200, 40), 7: (17664, 16128, 1536, 16), 9: (14592, 13056, 1536, 16)}
        for d in (5, 7, 9):
            n = len(S[d])
            nl = sum(pid in legid for pid, _ in S[d])
            nn = n - nl
            npl = len({pid for pid, _ in S[d] if pid not in legid})
            rep.check(f"D{d}: {exp[d][0]:,} valid ({exp[d][1]:,} legacy; {exp[d][2]:,} on {exp[d][3]} new placements)",
                      (n, nl, nn, npl) == exp[d], f"{n}, {nl}, {nn} on {npl}")
        rep.check("nesting D9 <= D7 <= D5", S[9] <= S[7] <= S[5])
        rep.check("3,072 schedules D7-valid but D9-invalid", len(S[7] - S[9]) == 3072)
        nl7 = {x for x in S[7] if x[0] not in legid}
        nl9 = {x for x in S[9] if x[0] not in legid}
        rep.check("the 1,536 non-legacy D7-valid schedules are exactly the non-legacy D9-valid ones (same 16 placements)",
                  nl7 == nl9 and len(nl7) == 1536 and len({p for p, _ in nl7}) == 16)
    else:
        rep.note("results files", "absent (part (a) skipped)")
    # (b) independent D5 recount
    code = Code(5)
    mu = mu_table(5, 6).astype(np.int64)
    perms = all_perms()
    PM = perm_pattern_matrix(perms)
    m = np.minimum(mu[code.block_keys(code.w8[0]) ^ 1], 5)
    MP = m[PM].astype(np.int16)                       # MP[i, E'] = m(Pi_i E')
    hist, hist_leg = {}, {}
    valid = set()
    for pid, s in enumerate(P):
        B = np.minimum(base_kappa(s), 5).astype(np.int16)
        W = np.minimum((MP + B[None, :]).min(axis=1), 5)
        u, c = np.unique(W, return_counts=True)
        for a, b in zip(u.tolist(), c.tolist()):
            hist[a] = hist.get(a, 0) + b
            if pid in legid:
                hist_leg[a] = hist_leg.get(a, 0) + b
        for i in np.flatnonzero(W >= 5):
            valid.add((pid, tuple(int(x) for x in perms[i])))
    rep.note("D5 histogram of w* over 954 x 8!", dict(sorted(hist.items())))
    rep.check("D5 recount: 794,880 valid", hist.get(5, 0) == 794880 and sum(hist.values()) == 954 * 40320)
    rep.check("D5 legacy histogram equals C4", hist_leg == {2: 1209600, 3: 10198080, 4: 16701120, 5: 679680},
              str(dict(sorted(hist_leg.items()))))
    if V[5] is not None:
        rep.check("D5 recount: exact set equality with the results file", valid == set(V[5]))
    # (c) D7 list re-verified
    if V[7] is not None:
        code7 = Code(7)
        mu7 = mu_table(7, 7)
        seen = {}
        bad = 0
        for pid, pi in V[7]:
            t = kappa(pi, P[pid], cap=7)
            k = t.astype(np.int8).tobytes()
            if k not in seen:
                seen[k] = min_bad_weight(code7, t, 7, True, mu7)
            bad += seen[k] != 7
        rep.check("D7: every listed valid schedule has w* = 7", bad == 0,
                  f"{len(V[7])} schedules, {len(seen)} distinct tables, {bad} failures")
        S7 = set(V[7])
        rest = [x for x in V[5] if x not in S7]
        idx = g.choice(len(rest), 3000, replace=False)
        hist7 = {}
        for i in idx:
            pid, pi = rest[int(i)]
            w = min_bad_weight(code7, kappa(pi, P[pid], cap=7), 7, True, mu7)
            hist7[w] = hist7.get(w, 0) + 1
        rep.check("D7: sampled D5-valid schedules outside the D7 list have w* < 7", 7 not in hist7,
                  f"3000 schedules, histogram {dict(sorted(hist7.items()))}")
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
