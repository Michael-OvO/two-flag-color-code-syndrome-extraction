"""Computational fact (single-block sufficiency) and the nesting D9 <= D7 of T8.

For a block b of D_d let eta_d(E; b) = mu_d(key_b(E) + (0,1)).  Putting E on
one block and 0 on the others in the reduction theorem gives the necessary
single-block conditions kappa_S(E) >= d - eta_d(E; b) for every block b and
every E.  This script evaluates them exhaustively over all 954 x 8!
schedules of S (one evaluation per distinct base table, vectorised over S_8)
for d = 7 (blocks 2, 4, 6) and d = 9 (blocks 2, 4, 6, 12, 13, 14) and checks:
  (a) the schedules passing them are exactly the listed D7-valid (17,664)
      and D9-valid (14,592) schedules (sufficiency on S, a computational
      fact; the converse direction is the reduction theorem);
  (b) every schedule passing the D9 conditions passes the D7 conditions
      (implied by the lifting lemma on rows 2, 4, 6);
  (c) the histogram of the single-block minimum over S for D7 (reported, and
      compared with the certified minimum-weight histogram if the
      certification summary is present: multi-block bad sets lower w* of
      many invalid schedules but never cross the threshold d)."""
import json

import numpy as np

from common import (REPO, Code, Report, all_perms, base_kappa, canonical_placements, load_valid, mu_table,
                    perm_pattern_matrix)


def main() -> int:
    rep = Report("single_block")
    P = canonical_placements()
    perms = all_perms()
    PM = perm_pattern_matrix(perms)                     # PM[i, E'] = Pi_i E' (time pattern -> local pattern)
    groups = {}
    for pid, s in enumerate(P):
        groups.setdefault(base_kappa(s).astype(np.int16).tobytes(), []).append(pid)
    rep.note("distinct base tables", len(groups))
    passed = {}
    hists = {}
    for d in (7, 9):
        code = Code(d)
        mu = mu_table(d, d + 1).astype(np.int16)
        MP = [np.minimum(mu[code.block_keys(row) ^ 1], d)[PM].astype(np.int16) for row in code.w8]
        ok = set()
        hist = {}
        for key, pids in groups.items():
            B = np.minimum(np.frombuffer(key, dtype=np.int16), d)
            bound = np.full(len(perms), d, dtype=np.int16)
            for M in MP:
                np.minimum(bound, (M + B[None, :]).min(axis=1), out=bound)
            u, c = np.unique(bound, return_counts=True)
            for a, b in zip(u.tolist(), c.tolist()):
                hist[a] = hist.get(a, 0) + b * len(pids)
            idx = np.flatnonzero(bound >= d)
            for pid in pids:
                for i in idx:
                    ok.add((pid, tuple(int(x) for x in perms[i])))
        passed[d] = ok
        hists[d] = dict(sorted(hist.items()))
        rep.note(f"D{d}: histogram of the single-block minimum over S (capped at {d})", hists[d])
        valid = load_valid(d)
        if valid is None:
            rep.check(f"D{d} valid list present", False)
            continue
        rep.check(f"D{d}: schedules passing the single-block conditions == valid schedules", ok == set(valid),
                  f"{len(ok)} pass, {len(valid)} valid, {len(ok - set(valid))} pass but invalid")
    rep.check("D9 single-block conditions imply the D7 ones (lifting on rows 2, 4, 6)", passed[9] <= passed[7])
    summ = REPO / "certify" / "results" / "certificate_summary.json"
    if summ.exists():
        cert = json.loads(summ.read_text())
        mh = cert["distances"]["7"].get("supplementary_minimum_witnesses", {}).get("min_weight_histogram_invalid")
        if mh:
            mh = {int(k): v for k, v in mh.items()}
            rep.note("D7 certified minimum-weight histogram of the invalid schedules", dict(sorted(mh.items())))
            single_invalid = {k: v for k, v in hists[7].items() if k < 7}
            rep.check("D7: both histograms cover the same 38,447,616 invalid schedules",
                      sum(mh.values()) == sum(single_invalid.values()) == 954 * 40320 - 17664)
            rep.check("D7: multi-block bad sets lower w* for some invalid schedules (histograms differ)",
                      mh != single_invalid)
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
