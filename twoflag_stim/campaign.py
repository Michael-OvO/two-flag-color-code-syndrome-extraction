"""Physical-circuit confirmation campaigns for the two-flag valid sets.

Runs the exact DEM search (``distance.exact_distance``) on Stim circuits built by
``circuits.py`` for whole schedule sets and compares the result with the value the
canonical kappa-table verifier predicts.

Schedule sets (``SETS``)
    d7valid@7   all D7-valid schedules (twoflag/results/d7_valid.csv.gz) at d = 7.
    d7valid@9   all D7-valid schedules at d = 9; expected 9 if the schedule is also in
                d9_valid.csv.gz, else 8.
    d9valid@9   all D9-valid schedules at d = 9.
    d5valid@5   stratified sample of D5-valid schedules covering every placement
                that has one (all 212), at d = 5.
    d5rand@5    uniformly random (placement, pi) over the 954 x 8! space at d = 5; the
                expected value is the exact min bad-set weight (capped at 5) of the
                twoflag C++ verifier, used here only as the reference being checked.
    d7rand@7    the same at d = 7 (default 2,000 schedules).

Experiments (``EXPERIMENTS``)
    A    Exp A, Z-basis memory (X sector), X-projected noise.
    AX   Exp A, X-basis memory (Z sector, flagged Z-check gadgets), Z-projected noise.
    B2, B3    Exp B with R noisy rounds + noisy readout, Z basis.
    B2X  Exp B R=2, X basis.
    Adep Exp A, Z basis, full depolarizing noise.
    Both Combined circuit, both gadget types flagged, full depolarizing noise, two
         observables (Z^n Z_r, X^n X_r); reports both distances.

Every result is capped: the search runs up to (expected maximum) - 1 or the explicit
cap, so "d" means "no logical of weight <= d-1"; a weight-d data logical always
exists, so this is the exact distance.

Usage
    python -m twoflag_stim.campaign RUN_SET --exps A,B2 [--limit N] [--procs 17]
                                    [--deadline SECONDS] [--tag NAME]
Outputs ``results/<set>__<exps>[__tag].json`` (summary: histograms, mismatches with
witnesses, timings) and ``.csv.gz`` (one row per schedule).
"""
from __future__ import annotations

import argparse
import csv
import gzip
import io
import json
import multiprocessing as mp
import os
import random
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

from .circuits import experiment_a, experiment_b, experiment_both
from .distance import exact_distance
from .placements import (legacy_pair_to_id, lehmer_unrank, pi_from_string, placement_by_id,
                         placement_codes)

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
VALID_DIR = ROOT / "twoflag" / "results"
RESULTS = HERE / "results"

EXPERIMENTS = ("A", "AX", "B2", "B3", "B2X", "Adep", "Both")


# ------------------------------------------------------------------ valid lists
def load_valid(d: int) -> list[tuple[int, int | None, str]]:
    """Rows (placement_id, legacy_config_index or None, pi string) of d{d}_valid.csv.gz."""
    with gzip.open(VALID_DIR / f"d{d}_valid.csv.gz", "rt") as f:
        r = csv.reader(f)
        assert next(r) == ["placement_id", "legacy_config_index", "pi"]
        return [(int(a), int(b) if b else None, c) for a, b, c in r]


def check_valid_mapping(rows) -> dict:
    """Check the placement-id convention against the legacy encoding.

    For every row with a legacy config index, the placement id (index into our own
    ASCII-sorted canonical code list) must equal the id of the legacy pair, and pi
    must equal the Lehmer unranking of the index.  Returns counts and mismatches.
    """
    pair_id = legacy_pair_to_id()
    n_leg, bad = 0, []
    for pid, idx, pi in rows:
        if not 0 <= pid < len(placement_codes()):
            bad.append((pid, idx, pi, "placement id out of range"))
            continue
        pi_from_string(pi)
        if idx is None:
            continue
        n_leg += 1
        if pair_id[idx // 40320] != pid or "".join(map(str, lehmer_unrank(idx % 40320))) != pi:
            bad.append((pid, idx, pi, "legacy mismatch"))
    return {"rows": len(rows), "legacy_rows_checked": n_leg, "mismatches": bad[:20],
            "n_mismatches": len(bad),
            "placements": len({r[0] for r in rows}),
            "legacy_ids_in_714": len(set(pair_id)) == 714}


def stratified_sample(rows, n: int, seed: int) -> list:
    """At least ceil(n / #placements) rows of every placement (all if fewer), then
    topped up uniformly at random to n rows."""
    rng = random.Random(seed)
    by_pid = defaultdict(list)
    for r in rows:
        by_pid[r[0]].append(r)
    per = -(-n // len(by_pid))
    chosen = []
    for pid in sorted(by_pid):
        g = by_pid[pid]
        chosen += g if len(g) <= per else rng.sample(g, per)
    taken = set(chosen)
    rest = [r for r in rows if r not in taken]
    if len(chosen) < n:
        chosen += rng.sample(rest, n - len(chosen))
    return chosen


def random_schedules(n: int, seed: int) -> list[tuple[int, None, str]]:
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        pi = list(range(8)); rng.shuffle(pi)
        out.append((rng.randrange(len(placement_codes())), None, "".join(map(str, pi))))
    return out


def twoflag_reference(d: int, rows) -> list[int]:
    """Capped exact min bad-set weight from the canonical twoflag C++ verifier."""
    sys.path.insert(0, str(ROOT))
    from twoflag.cppcore import min_weights  # imported only here: the thing being checked
    w, _ = min_weights(d, [(pid, pi_from_string(pi)) for pid, _, pi in rows])
    return [int(x) for x in w]


def build_set(name: str, limit: int | None, seed: int) -> tuple[int, list, list[int], dict | None]:
    """Return (code distance, rows, expected value per row, mapping check of the
    full valid list the rows were drawn from, if any)."""
    mapping = None
    if name in ("d7valid@7", "d9valid@9", "d7valid@9", "d5valid@5"):
        full = load_valid(int(name[1]))
        mapping = check_valid_mapping(full)
        if mapping["n_mismatches"]:
            raise SystemExit(f"placement mapping check failed: {mapping['mismatches'][:3]}")
    if name == "d7valid@7":
        rows = full; d = 7; exp = [7] * len(rows)
    elif name == "d9valid@9":
        rows = full; d = 9; exp = [9] * len(rows)
    elif name == "d7valid@9":
        rows = full; d = 9
        v9 = {(p, pi) for p, _, pi in load_valid(9)}
        exp = [9 if (p, pi) in v9 else 8 for p, _, pi in rows]
    elif name == "d5valid@5":
        rows = stratified_sample(full, limit or 20000, seed); d = 5; exp = [5] * len(rows)
        limit = None
    elif name == "d5rand@5":
        rows = random_schedules(limit or 20000, seed); d = 5; exp = twoflag_reference(5, rows)
        limit = None
    elif name == "d7rand@7":
        rows = random_schedules(limit or 2000, seed); d = 7; exp = twoflag_reference(7, rows)
        limit = None
    else:
        raise ValueError(f"unknown set {name!r}")
    if limit is not None and limit < len(rows):
        idx = sorted(random.Random(seed).sample(range(len(rows)), limit))
        rows, exp = [rows[i] for i in idx], [exp[i] for i in idx]
    return d, rows, exp, mapping


# ------------------------------------------------------------------ one schedule
def _circuit(exp: str, d: int, pi: list[int], pl: str):
    if exp == "A":
        return experiment_a(d, pi, pl)
    if exp == "AX":
        return experiment_a(d, pi, pl, basis="X")
    if exp in ("B2", "B3"):
        return experiment_b(d, pi, pl, R=int(exp[1]))
    if exp == "B2X":
        return experiment_b(d, pi, pl, R=2, basis="X")
    if exp == "Adep":
        return experiment_a(d, pi, pl, noise_kind="depolarize")
    if exp == "Both":
        return experiment_both(d, pi, pl)
    raise ValueError(exp)


def evaluate(task: dict) -> dict:
    """Exact capped distances of one schedule; a failed or timed-out search is
    recorded as an error instead of aborting the campaign."""
    try:
        return _evaluate(task)
    except Exception as e:  # noqa: BLE001 - reported in the summary
        return dict(task, error=f"{type(e).__name__}: {e}", seconds=0.0)


def _evaluate(task: dict) -> dict:
    """Exact capped distances of one schedule for the requested experiments."""
    d, pi, pl, cap = task["d"], pi_from_string(task["pi"]), placement_by_id(task["pid"]), task["cap"]
    out = dict(task)
    t0 = time.time()
    for exp in task["exps"]:
        t_exp = time.time()
        c = _circuit(exp, d, pi, pl)
        nobs = c.num_observables
        vals = []
        for k in range(nobs):
            r = exact_distance(c, cap, want_witness=False, timeout=task["timeout"], observable=k)
            if r.distance != task["expected"]:
                r = exact_distance(c, cap, want_witness=True, timeout=task["timeout"], observable=k)
                out.setdefault("witness", {})[f"{exp}:{k}"] = r.witness
            vals.append(r.distance)
        out[exp] = vals[0] if nobs == 1 else vals
        out[f"t_{exp}"] = time.time() - t_exp
    out["seconds"] = time.time() - t0
    return out


# ------------------------------------------------------------------ parallel driver
def _worker_init() -> None:
    """Pool workers kill their running solver when the pool terminates them."""
    import signal
    from .distance import kill_child
    signal.signal(signal.SIGTERM, kill_child)


def run_parallel(tasks: list[dict], procs: int, deadline: float) -> tuple[list[dict], bool]:
    """Evaluate tasks on a spawn-context pool.  At the wall-clock deadline the pool is
    terminated and the results finished so far are returned with complete=False."""
    from .distance import _ensure_binary
    _ensure_binary()  # compile once here, not concurrently in every worker
    ctx = mp.get_context("spawn")
    pool = ctx.Pool(procs, initializer=_worker_init)
    out, complete = [], True
    try:
        it = pool.imap_unordered(evaluate, tasks, chunksize=1)
        t_end = time.time() + deadline
        for _ in range(len(tasks)):
            remaining = t_end - time.time()
            if remaining <= 0:
                complete = False
                break
            try:
                out.append(it.next(timeout=remaining))
            except mp.TimeoutError:
                complete = False
                break
    finally:
        pool.terminate()
        pool.join()
    return out, complete


def summarize(name: str, d: int, exps: list[str], recs: list[dict], wall: float,
              mapping: dict | None) -> dict:
    summ = {"set": name, "d": d, "experiments": exps, "n": len(recs), "wall_seconds": round(wall, 1),
            "cpu_seconds": round(sum(r["seconds"] for r in recs), 1),
            "cpu_seconds_per_schedule": {e: round(sum(r[f"t_{e}"] for r in recs) / max(1, len(recs)), 4)
                                         for e in exps},
            "expected_hist": dict(sorted(Counter(r["expected"] for r in recs).items())),
            "placements": len({r["pid"] for r in recs}), "mapping_check": mapping, "per_experiment": {}}
    for exp in exps:
        hist, mism = Counter(), []
        for r in recs:
            vals = r[exp] if isinstance(r[exp], list) else [r[exp]]
            hist[tuple(vals) if len(vals) > 1 else vals[0]] += 1
            if any(v != r["expected"] for v in vals):
                mism.append({k: r[k] for k in ("pid", "pi", "legacy_idx", "expected", exp)} |
                            {"placement": placement_by_id(r["pid"]),
                             "witness": {k: v for k, v in r.get("witness", {}).items()
                                         if k.startswith(exp + ":")}})
        summ["per_experiment"][exp] = {
            "hist": {str(k): v for k, v in sorted(hist.items())},
            "n_match": len(recs) - len(mism), "n_mismatch": len(mism), "mismatches": mism[:50]}
    return summ


def write_outputs(stem: str, summ: dict, recs: list[dict], exps: list[str]) -> None:
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / f"{stem}.json").write_text(json.dumps(summ, indent=1) + "\n")
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["placement_id", "pi", "legacy_config_index", "expected", *exps, "seconds"])
    for r in sorted(recs, key=lambda r: (r["pid"], r["pi"])):
        vals = [("/".join(map(str, r[e])) if isinstance(r[e], list) else r[e]) for e in exps]
        w.writerow([r["pid"], r["pi"], "" if r["legacy_idx"] is None else r["legacy_idx"],
                    r["expected"], *vals, f"{r['seconds']:.3f}"])
    with gzip.open(RESULTS / f"{stem}.csv.gz", "wt", compresslevel=9) as f:
        f.write(buf.getvalue())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("set")
    ap.add_argument("--exps", default="A")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--procs", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--deadline", type=float, default=1700.0, help="wall-clock limit (s)")
    ap.add_argument("--timeout", type=float, default=600.0, help="per-search limit (s)")
    ap.add_argument("--tag", default="")
    a = ap.parse_args(argv)
    exps = a.exps.split(",")
    for e in exps:
        if e not in EXPERIMENTS:
            raise SystemExit(f"unknown experiment {e!r}")
    d, rows, expected, mapping = build_set(a.set, a.limit, a.seed)
    cap = max(expected) - 1  # d7valid@9: expected in {8, 9} -> cap 8
    tasks = [dict(d=d, pid=p, legacy_idx=idx, pi=pi, expected=e, cap=cap, exps=exps, timeout=a.timeout)
             for (p, idx, pi), e in zip(rows, expected)]
    print(f"{a.set}: {len(tasks)} schedules, d={d}, cap={cap}, exps={exps}, procs={a.procs}", flush=True)
    t = time.time()
    recs, complete = run_parallel(tasks, a.procs, a.deadline)
    wall = time.time() - t
    errors = [r for r in recs if "error" in r]
    recs = [r for r in recs if "error" not in r]
    summ = summarize(a.set, d, exps, recs, wall, mapping)
    summ["n_errors"] = len(errors)
    summ["errors"] = [{k: r[k] for k in ("pid", "pi", "error")} for r in errors[:20]]
    summ["complete"] = complete and not errors
    summ["n_requested"] = len(tasks)
    if not complete:
        print(f"deadline reached: {len(recs)} of {len(tasks)} schedules done", flush=True)
    stem = f"{a.set.replace('@', '_at')}__{'+'.join(exps)}" + (f"__{a.tag}" if a.tag else "")
    write_outputs(stem, summ, recs, exps)
    print(json.dumps({k: summ[k] for k in ("set", "n", "wall_seconds", "cpu_seconds", "expected_hist")}))
    for e, s in summ["per_experiment"].items():
        print(e, s["hist"], "mismatches:", s["n_mismatch"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
