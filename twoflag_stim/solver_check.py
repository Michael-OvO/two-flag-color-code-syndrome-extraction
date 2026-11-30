"""Validate the exact C++ DEM search against two independent reference solvers.

* D5: ``exact_distance`` (dem_mindist.cpp) against ``stim_search`` (Stim's own search
  with every truncation disabled) on random schedules over the 954 x 8! space and on
  D5-valid schedules, for experiments A, AX and B2.  The combined two-observable
  depolarizing circuit ("Both") is compared per observable with the MILP instead: an
  untruncated ``stim_search`` needs about 16 GB and a minute per such circuit.
* D7: ``exact_distance`` against the HiGHS parity MILP (``milp_distance``) on D7-valid
  and random schedules, for experiments A and AX.

Usage: python -m twoflag_stim.solver_check [--n5 300] [--n5valid 100] [--n7 6] [--threads N]
Writes results/solver_validation.json.
"""
from __future__ import annotations

import argparse
import json
import random
import time
from collections import Counter

import stim

from .campaign import EXPERIMENTS, RESULTS_DIR, default_threads, run_parallel
from .distance import exact_distance, milp_distance, stim_search
from .placements import pi_from_string, placement_by_id
from .schedule_sets import load_valid, random_schedules

D5_EXPERIMENTS = ("A", "AX", "B2")   # compared with stim_search
D7_EXPERIMENTS = ("A", "AX")         # compared with the MILP
MILP_TIME_LIMIT = 600.0              # seconds per D7 circuit
CONSOLE_CHARS = 3000                 # the printed summary is cut to this length


def check_d5(case) -> dict:
    """(dem_mindist, reference) distance pairs of one D5 schedule: A, AX and B2 against
    stim_search and, if requested, each observable of the combined circuit against the
    MILP.  Distances are capped at 5."""
    d = 5
    placement_id, pi_string, tag, with_both = case
    pi, placement = pi_from_string(pi_string), placement_by_id(placement_id)
    record = {"pid": placement_id, "pi": pi_string, "tag": tag}
    for name in D5_EXPERIMENTS:
        circuit = EXPERIMENTS[name](d, pi, placement)
        record[name] = (exact_distance(circuit, d - 1, want_witness=False).distance,
                        stim_search(circuit).distance)
    if with_both:
        circuit = EXPERIMENTS["Both"](d, pi, placement)
        record["Both_milp"] = [
            (exact_distance(circuit, d - 1, want_witness=False, observable=k).distance,
             min(d, milp_distance(circuit, want_witness=False, observable=k).distance))
            for k in range(circuit.num_observables)]
    return record


def check_d7(case) -> dict:
    """(dem_mindist, MILP) distance pairs of one D7 schedule for A and AX, capped at 7;
    the MILP entry is None if HiGHS did not prove optimality within the time limit."""
    d = 7
    placement_id, pi_string, tag = case
    pi, placement = pi_from_string(pi_string), placement_by_id(placement_id)
    record = {"pid": placement_id, "pi": pi_string, "tag": tag}
    for name in D7_EXPERIMENTS:
        circuit = EXPERIMENTS[name](d, pi, placement)
        start = time.time()
        exact = exact_distance(circuit, d - 1, want_witness=False).distance
        exact_seconds = time.time() - start
        try:
            reference = milp_distance(circuit, time_limit=MILP_TIME_LIMIT, want_witness=False)
        except RuntimeError:
            record[name] = (exact, None)
            continue
        record[name] = (exact, min(reference.distance, d))
        record[f"t_{name}"] = (round(exact_seconds, 3), round(reference.seconds, 1))
    return record


def _check(task):
    kind, case = task
    return kind, (check_d5 if kind == "d5" else check_d7)(case)


def sample_cases(n5: int, n5valid: int, n7: int, nboth: int, seed: int) -> tuple[list, list]:
    """D5 cases (random, then D5-valid) and D7 cases (D7-valid, then random).  The
    combined circuit is checked on the first ``nboth`` / 2 cases of each D5 group."""
    rng = random.Random(seed)
    half_both = nboth // 2
    d5 = [(placement, pi, "random", k < half_both)
          for k, (placement, _, pi) in enumerate(random_schedules(n5, seed))]
    d5 += [(placement, pi, "d5valid", k < nboth - half_both)
           for k, (placement, _, pi) in enumerate(rng.sample(load_valid(5), n5valid))]
    half7 = n7 // 2
    d7 = [(placement, pi, "d7valid") for placement, _, pi in rng.sample(load_valid(7), half7)]
    d7 += [(placement, pi, "random") for placement, _, pi in random_schedules(n7 - half7, seed + 1)]
    return d5, d7


def summarize(records5: list[dict], records7: list[dict]) -> dict:
    """Mismatch counts and distance histograms per experiment."""
    summary = {"d5": {}, "d7": {}}
    for name in D5_EXPERIMENTS:
        pairs = [r[name] for r in records5 if name in r]
        summary["d5"][name] = {
            "n": len(pairs), "n_mismatch": sum(exact != reference for exact, reference in pairs),
            "hist": {str(k): v for k, v in sorted(Counter(exact for exact, _ in pairs).items())},
            "mismatches": [r for r in records5 if name in r and r[name][0] != r[name][1]][:20]}
    both = [pair for r in records5 for pair in r.get("Both_milp", [])]
    summary["d5"]["Both_vs_milp_per_observable"] = {
        "n_circuits": sum("Both_milp" in r for r in records5),
        "n_mismatch": sum(exact != reference for exact, reference in both),
        "hist": {str(k): v for k, v in sorted(Counter(exact for exact, _ in both).items())}}
    for name in D7_EXPERIMENTS:
        summary["d7"][name] = {
            "n": len(records7), "n_unsolved_milp": sum(r[name][1] is None for r in records7),
            "n_mismatch": sum(r[name][1] is not None and r[name][0] != r[name][1] for r in records7)}
    summary["d7"]["records"] = records7
    return summary


def parse_args(argv=None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--n5", type=int, default=300, help="random D5 schedules")
    ap.add_argument("--n5valid", type=int, default=100, help="D5-valid schedules")
    ap.add_argument("--n7", type=int, default=6, help="D7 schedules (half D7-valid, half random)")
    ap.add_argument("--nboth", type=int, default=100, help="D5 cases also checked on 'Both'")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--threads", "--procs", dest="threads", type=int, default=default_threads(),
                    help="worker processes (--procs is an alias)")
    ap.add_argument("--deadline", type=float, default=1500.0, help="wall-clock limit (s)")
    return ap.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    d5_cases, d7_cases = sample_cases(args.n5, args.n5valid, args.n7, args.nboth, args.seed)
    tasks = [("d7", case) for case in d7_cases] + [("d5", case) for case in d5_cases]
    start = time.time()
    results, complete = run_parallel(_check, tasks, args.threads, args.deadline)
    summary = {"wall_seconds": round(time.time() - start, 1), "complete": complete,
               **summarize([record for kind, record in results if kind == "d5"],
                           [record for kind, record in results if kind == "d7"]),
               "stim_version": stim.__version__}
    RESULTS_DIR.mkdir(exist_ok=True)
    (RESULTS_DIR / "solver_validation.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps(summary["d5"], default=str)[:CONSOLE_CHARS])
    print(json.dumps(summary["d7"], default=str)[:CONSOLE_CHARS])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
