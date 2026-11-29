"""Re-validate the exact C++ DEM search against two independent exact solvers.

* D5: ``exact_distance`` (dem_mindist.cpp) vs ``stim_search`` (stim's exhaustive
  undetectable-logical search with every pruning limit disabled) on random schedules
  over the 954 x 8! space and on D5-valid schedules, for Exp A in both bases and Exp B
  (R=2).  The combined two-observable depolarizing circuit is checked per observable
  against the MILP instead (stim_search needs ~16 GB and ~1 min per such circuit).
* D7: ``exact_distance`` vs the HiGHS parity MILP (``milp_distance``) on a few
  D7-valid and random schedules, X and Z sector.

Usage: python -m twoflag_stim.solver_check [--n5 300] [--n5valid 100] [--n7 4]
Writes results/solver_validation.json.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import random
import time
from collections import Counter

from .campaign import RESULTS, load_valid, random_schedules
from .circuits import experiment_a, experiment_b, experiment_both
from .distance import exact_distance, milp_distance, stim_search
from .placements import pi_from_string, placement_by_id


def _circuits(d, pi, pl):
    return {"A": experiment_a(d, pi, pl), "AX": experiment_a(d, pi, pl, basis="X"),
            "B2": experiment_b(d, pi, pl, R=2), "Both": experiment_both(d, pi, pl)}


def check_d5(task) -> dict:
    """A, AX, B2 against stim_search; the combined circuit per observable against the
    MILP (stim_search needs ~16 GB and ~1 min per combined D5 circuit)."""
    pid, pi_s, tag, with_both = task
    pi, pl = pi_from_string(pi_s), placement_by_id(pid)
    rec = {"pid": pid, "pi": pi_s, "tag": tag}
    for name, c in _circuits(5, pi, pl).items():
        if name == "Both":
            if with_both:
                rec["Both_milp"] = [(exact_distance(c, 4, want_witness=False, observable=k).distance,
                                     min(5, milp_distance(c, want_witness=False, observable=k).distance))
                                    for k in range(2)]
            continue
        rec[name] = (exact_distance(c, 4, want_witness=False).distance, stim_search(c).distance)
    return rec


def check_d7(task) -> dict:
    """A and AX against the MILP."""
    pid, pi_s, tag = task
    pi, pl = pi_from_string(pi_s), placement_by_id(pid)
    rec = {"pid": pid, "pi": pi_s, "tag": tag}
    for name in ("A", "AX"):
        c = _circuits(7, pi, pl)[name]
        t = time.time()
        ex = exact_distance(c, 6, want_witness=False).distance
        t_ex = time.time() - t
        try:
            m = milp_distance(c, time_limit=600, want_witness=False)
        except RuntimeError:  # MILP not proven optimal within the time limit
            rec[name] = (ex, None)
            continue
        rec[name] = (ex, min(m.distance, 7))
        rec[f"t_{name}"] = (round(t_ex, 3), round(m.seconds, 1))
    return rec


def _dispatch(task):
    kind, payload = task
    return kind, (check_d5 if kind == "d5" else check_d7)(payload)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--n5", type=int, default=300)
    ap.add_argument("--n5valid", type=int, default=100)
    ap.add_argument("--n7", type=int, default=6)
    ap.add_argument("--nboth", type=int, default=100, help="D5 cases also checked on 'Both'")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--procs", type=int, default=17)
    ap.add_argument("--deadline", type=float, default=1500.0)
    a = ap.parse_args(argv)
    rng = random.Random(a.seed)
    hb = a.nboth // 2
    d5 = [(p, pi, "random", k < hb) for k, (p, _, pi) in enumerate(random_schedules(a.n5, a.seed))]
    d5 += [(p, pi, "d5valid", k < a.nboth - hb)
           for k, (p, _, pi) in enumerate(rng.sample(load_valid(5), a.n5valid))]
    h7 = a.n7 // 2
    d7 = [(p, pi, "d7valid") for p, _, pi in rng.sample(load_valid(7), h7)]
    d7 += [(p, pi, "random") for p, _, pi in random_schedules(a.n7 - h7, a.seed + 1)]
    t0 = time.time()
    tasks = [("d7", t) for t in d7] + [("d5", t) for t in d5]
    ctx = mp.get_context("spawn")
    pool = ctx.Pool(a.procs)
    recs5, recs7, complete = [], [], True
    try:
        it = pool.imap_unordered(_dispatch, tasks, chunksize=1)
        for _ in tasks:
            remaining = a.deadline - (time.time() - t0)
            try:
                kind, rec = it.next(timeout=max(0.01, remaining))
            except mp.TimeoutError:
                complete = False
                break
            (recs5 if kind == "d5" else recs7).append(rec)
    finally:
        pool.terminate()
        pool.join()
    out = {"wall_seconds": round(time.time() - t0, 1), "complete": complete, "d5": {}, "d7": {}}
    for name in ("A", "AX", "B2"):
        pairs = [r[name] for r in recs5 if name in r]
        out["d5"][name] = {"n": len(pairs), "n_mismatch": sum(x != y for x, y in pairs),
                           "hist": {str(k): v for k, v in sorted(Counter(x for x, _ in pairs).items())},
                           "mismatches": [r for r in recs5 if name in r and r[name][0] != r[name][1]][:20]}
    both = [pr for r in recs5 for pr in r.get("Both_milp", [])]
    out["d5"]["Both_vs_milp_per_observable"] = {
        "n_circuits": sum("Both_milp" in r for r in recs5), "n_mismatch": sum(x != y for x, y in both),
        "hist": {str(k): v for k, v in sorted(Counter(x for x, _ in both).items())}}
    for name in ("A", "AX"):
        out["d7"][name] = {"n": len(recs7), "n_unsolved_milp": sum(r[name][1] is None for r in recs7),
                           "n_mismatch": sum(r[name][1] is not None and r[name][0] != r[name][1]
                                             for r in recs7)}
    out["d7"]["records"] = recs7
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "solver_validation.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: v for k, v in out["d5"].items()}, default=str)[:2000])
    print(json.dumps(out["d7"], default=str)[:3000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
