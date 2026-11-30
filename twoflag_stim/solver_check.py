"""Validate the exact C++ DEM search against two independent reference solvers.

* D5: ``exact_distance`` (dem_mindist.cpp) against ``stim_search`` (Stim's own search
  with every truncation disabled) on random schedules over the 954 x 8! space and on
  D5-valid schedules, for experiments A, AX and B2.  The combined two-observable
  depolarizing circuit ("Both") is compared per observable with the MILP instead: an
  untruncated ``stim_search`` needs about 16 GB and a minute per such circuit.
* D7: ``exact_distance`` against the HiGHS parity MILP (``milp_distance``) on D7-valid
  and random schedules, for experiments A and AX.

Usage: python -m twoflag_stim.solver_check [--n5 300] [--n5valid 100] [--n7 30] [--nboth 100]
                                           [--seed 7] [--threads N] [--results-dir DIR]
The defaults are the parameters of the stored ``results/solver_validation.json``: with them
the command reproduces every count, histogram and per-schedule distance in it (the
timings, the order of the D7 records and the added ``stim_version`` differ).
Writes ``solver_validation.json`` into the results directory (default:
``twoflag_stim/results``, where it replaces the stored validation).  ``--threads``
defaults to ``$TWOFLAG_THREADS``, else to all cores but one.
"""
from __future__ import annotations

import argparse
import json
import random
import time
from collections import Counter
from pathlib import Path
from typing import NamedTuple

import stim

from .campaign import EXPERIMENTS, RESULTS_DIR, THREADS_ENV, default_threads, run_parallel
from .distance import exact_distance, milp_distance, stim_search
from .placements import pi_from_string, placement_by_id
from .schedule_sets import load_valid, random_schedules

D5_EXPERIMENTS = ("A", "AX", "B2")   # compared with stim_search
D7_EXPERIMENTS = ("A", "AX")         # compared with the MILP
MILP_TIME_LIMIT = 600.0              # seconds per D7 circuit
CONSOLE_CHARS = 3000                 # the printed summary is cut to this length


class Case(NamedTuple):
    """One schedule to check."""
    d: int                   # 5: stim_search comparison (check_d5); 7: MILP comparison (check_d7)
    placement_id: int
    pi: str
    group: str               # the set the schedule was drawn from: "random", "d5valid" or "d7valid"
    with_both: bool = False  # D5 only: also compare the combined circuit with the MILP


class Pair(NamedTuple):
    """The two distances found for one circuit (written to JSON as a two-element list)."""
    exact: int               # dem_mindist
    reference: int | None    # stim_search or the MILP; None: the MILP did not finish

    @property
    def mismatch(self) -> bool:
        return self.reference is not None and self.exact != self.reference


def _new_record(case: Case) -> dict:
    return {"pid": case.placement_id, "pi": case.pi, "tag": case.group}


def check_d5(case: Case) -> dict:
    """The Pair of every D5 experiment of one schedule (reference: stim_search) and, if
    requested, of each observable of the combined circuit (reference: the MILP, under
    "Both_milp").  Distances are capped at 5."""
    d = 5
    pi, placement = pi_from_string(case.pi), placement_by_id(case.placement_id)
    record = _new_record(case)
    for name in D5_EXPERIMENTS:
        circuit = EXPERIMENTS[name](d, pi, placement)
        record[name] = Pair(exact_distance(circuit, d - 1, want_witness=False).distance,
                            stim_search(circuit).distance)
    if case.with_both:
        circuit = EXPERIMENTS["Both"](d, pi, placement)
        record["Both_milp"] = [
            Pair(exact_distance(circuit, d - 1, want_witness=False, observable=k).distance,
                 min(d, milp_distance(circuit, want_witness=False, observable=k).distance))
            for k in range(circuit.num_observables)]
    return record


def check_d7(case: Case) -> dict:
    """The Pair of every D7 experiment of one schedule (reference: the MILP), capped at 7,
    and under "t_<experiment>" the seconds the two solvers took.  The reference is None if
    HiGHS did not prove optimality within the time limit."""
    d = 7
    pi, placement = pi_from_string(case.pi), placement_by_id(case.placement_id)
    record = _new_record(case)
    for name in D7_EXPERIMENTS:
        circuit = EXPERIMENTS[name](d, pi, placement)
        start = time.time()
        exact = exact_distance(circuit, d - 1, want_witness=False).distance
        exact_seconds = time.time() - start
        try:
            reference = milp_distance(circuit, time_limit=MILP_TIME_LIMIT, want_witness=False)
        except RuntimeError:
            record[name] = Pair(exact, None)
            continue
        record[name] = Pair(exact, min(reference.distance, d))
        record[f"t_{name}"] = (round(exact_seconds, 3), round(reference.seconds, 1))
    return record


def check(case: Case) -> tuple[int, dict]:
    """(d, record) of one case; the pool returns records in completion order."""
    return case.d, (check_d5 if case.d == 5 else check_d7)(case)


def sample_cases(n5: int, n5valid: int, n7: int, nboth: int, seed: int) -> tuple[list[Case], list[Case]]:
    """D5 cases (random, then D5-valid) and D7 cases (D7-valid, then random).  The
    combined circuit is checked on the first ``nboth`` / 2 cases of each D5 group."""
    rng = random.Random(seed)
    half_both = nboth // 2
    d5 = [Case(5, placement, pi, "random", with_both=k < half_both)
          for k, (placement, _, pi) in enumerate(random_schedules(n5, seed))]
    d5 += [Case(5, placement, pi, "d5valid", with_both=k < nboth - half_both)
           for k, (placement, _, pi) in enumerate(rng.sample(load_valid(5), n5valid))]
    half7 = n7 // 2
    d7 = [Case(7, placement, pi, "d7valid") for placement, _, pi in rng.sample(load_valid(7), half7)]
    d7 += [Case(7, placement, pi, "random") for placement, _, pi in random_schedules(n7 - half7, seed + 1)]
    return d5, d7


def _exact_histogram(pairs: list[Pair]) -> dict[str, int]:
    return {str(distance): count for distance, count in sorted(Counter(pair.exact for pair in pairs).items())}


def summarize(records5: list[dict], records7: list[dict]) -> dict:
    """Mismatch counts and distance histograms per experiment."""
    summary = {"d5": {}, "d7": {}}
    for name in D5_EXPERIMENTS:
        pairs = [record[name] for record in records5]
        summary["d5"][name] = {
            "n": len(pairs),
            "n_mismatch": sum(pair.mismatch for pair in pairs),
            "hist": _exact_histogram(pairs),
            "mismatches": [record for record in records5 if record[name].mismatch][:20]}
    both = [pair for record in records5 for pair in record.get("Both_milp", [])]
    summary["d5"]["Both_vs_milp_per_observable"] = {
        "n_circuits": sum("Both_milp" in record for record in records5),
        "n_mismatch": sum(pair.mismatch for pair in both),
        "hist": _exact_histogram(both)}
    for name in D7_EXPERIMENTS:
        pairs = [record[name] for record in records7]
        summary["d7"][name] = {
            "n": len(pairs),
            "n_unsolved_milp": sum(pair.reference is None for pair in pairs),
            "n_mismatch": sum(pair.mismatch for pair in pairs)}
    summary["d7"]["records"] = records7
    return summary


def parse_args(argv=None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--n5", type=int, default=300, help="random D5 schedules")
    ap.add_argument("--n5valid", type=int, default=100, help="D5-valid schedules")
    ap.add_argument("--n7", type=int, default=30, help="D7 schedules (half D7-valid, half random)")
    ap.add_argument("--nboth", type=int, default=100, help="D5 cases also checked on 'Both'")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--threads", "--procs", dest="threads", type=int, default=default_threads(),
                    help=f"worker processes (default: ${THREADS_ENV}, else all cores but one; "
                         "--procs is an alias)")
    ap.add_argument("--deadline", type=float, default=1500.0, help="wall-clock limit (s)")
    ap.add_argument("--results-dir", type=Path, default=RESULTS_DIR,
                    help="output directory (default: twoflag_stim/results)")
    return ap.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    d5_cases, d7_cases = sample_cases(args.n5, args.n5valid, args.n7, args.nboth, args.seed)
    start = time.time()
    results, complete = run_parallel(check, d7_cases + d5_cases, args.threads, args.deadline)
    summary = {"wall_seconds": round(time.time() - start, 1), "complete": complete,
               **summarize([record for d, record in results if d == 5],
                           [record for d, record in results if d == 7]),
               "stim_version": stim.__version__}
    args.results_dir.mkdir(parents=True, exist_ok=True)
    (args.results_dir / "solver_validation.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps(summary["d5"], default=str)[:CONSOLE_CHARS])
    print(json.dumps(summary["d7"], default=str)[:CONSOLE_CHARS])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
