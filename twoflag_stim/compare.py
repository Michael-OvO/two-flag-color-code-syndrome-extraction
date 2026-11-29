"""Cross-check: physical Stim circuit distance vs the legacy column (H_eff) model.

The legacy side is used only as the *thing being checked*:
  * ``fcc_port`` (compiled port of the legacy C++ verifier) gives pass/fail for a
    legacy config index,
  * ``ref.py`` (legacy-spec Python reference) supplies the column-model arithmetic
    (``to_bits``, ``min_logical``); the gadget event lists fed to it are built here
    from the placement string, so non-714 placements can be evaluated too.
Neither is imported by ``circuits.py`` / ``distance.py``.

Usage:
  python -m twoflag_stim.compare --spec DIR --out results.json [--n5 150] [--n7 30] ...
"""
from __future__ import annotations

import argparse
import csv
import json
import multiprocessing as mp
import os
import random
import re
import subprocess
import sys
import time

from .circuits import (CODES, W4_SCHEDULE, all_placements, canonical_placement, experiment_a,
                       experiment_b, legacy_placement, parse_schedule)
from .distance import exact_distance, stim_search

SPEC = None
_ref = None


def ref():
    global _ref
    if _ref is None:
        sys.path.insert(0, SPEC)
        import ref as r  # noqa
        _ref = r
    return _ref


def _w8_events(support, pi, toks):
    ev, i = [], 0
    for t in toks:
        if t == "d":
            ev.append(("d", support[pi[i]])); i += 1
        else:
            ev.append(("f", int(t[1]) - 1))
    return ev


def column_model_distance(d, pi, placement):
    """Exact column-model minimum (<= d-1), or d when none of weight <= d-1 exists."""
    r = ref()
    n, stabs = CODES[d]
    w8 = [i for i, s in enumerate(stabs) if len(s) == 8]
    w4 = [i for i, s in enumerate(stabs) if len(s) == 4]
    toks = parse_schedule(placement)
    cols = [(frozenset([q]), frozenset()) for q in range(n)]
    nflags = len(w4) + 2 * len(w8)
    cols += [(frozenset(), frozenset([f])) for f in range(nflags)]

    def suffixes(ev, fid):
        for k in range(len(ev)):
            data, fl = set(), set()
            for kind, x in ev[k:]:
                if kind == "d":
                    data ^= {x}
                else:
                    fl ^= {fid[x]}
            cols.append((frozenset(data), frozenset(fl)))
    for j, s in enumerate(w4):
        sup = stabs[s]
        suffixes([("d", sup[0]), ("f", 0), ("d", sup[1]), ("d", sup[2]), ("f", 0), ("d", sup[3])], {0: j})
    for i, s in enumerate(w8):
        suffixes(_w8_events(stabs[s], pi, toks), {0: len(w4) + 2 * i, 1: len(w4) + 2 * i + 1})
    # ref.to_bits uses ref.CODES[d] for the parity checks; D3 is not in ref
    bits, rr = r.to_bits(d, cols)
    m = r.min_logical(d, bits, rr, d - 1)
    return d if m is None else m


def fcc_pass(d, idx):
    exe = os.path.join(SPEC, "fcc_port")
    out = subprocess.run([exe, "--distance", str(d), "--range", "--start-config", str(idx),
                          "--max-rows", "1", "--valid-out", os.devnull, "--progress-every", "0"],
                         capture_output=True, text=True, check=True).stdout
    return int(re.search(r"bit preserves count: (\d+)", out).group(1)) == 1


def run_one(job):
    global SPEC
    SPEC = job["spec"]
    d, pi, pl, idx, tag, opts = job["d"], job["pi"], job["placement"], job.get("idx"), job["tag"], job["opts"]
    rec = dict(d=d, pi=pi, placement=pl, idx=idx, tag=tag)
    t = time.time()
    if idx is not None:
        rec["fcc_pass"] = fcc_pass(d, idx)
    if opts.get("colmodel", True):
        rec["col"] = column_model_distance(d, pi, pl)
    rec["t_col"] = time.time() - t
    for name, mk in [("A", lambda: experiment_a(d, pi, pl)),
                     ("B2", lambda: experiment_b(d, pi, pl, R=2)),
                     ("B3", lambda: experiment_b(d, pi, pl, R=3))]:
        c = mk()
        res = exact_distance(c, d - 1, want_witness=False)
        rec[name] = res.distance
        rec["t_" + name] = res.seconds
        if res.distance < d and opts.get("witness", True):
            rec["wit_" + name] = exact_distance(c, d - 1, want_witness=True).witness
    if opts.get("stim"):
        r2 = stim_search(experiment_a(d, pi, pl))
        rec["A_stim"], rec["t_A_stim"] = r2.distance, r2.seconds
        r3 = stim_search(experiment_b(d, pi, pl, R=2))
        rec["B2_stim"], rec["t_B2_stim"] = r3.distance, r3.seconds
    if opts.get("depol"):
        r4 = exact_distance(experiment_a(d, pi, pl, noise_kind="depolarize"), d - 1, want_witness=False)
        rec["A_depol"], rec["t_A_depol"] = r4.distance, r4.seconds
    return rec


def legacy_row(row):
    f1, f2 = json.loads(row[2]), json.loads(row[3])
    tw = int(row[5]) if row[5] else -1
    return int(row[1]), json.loads(row[4]), legacy_placement(f1, f2, tw)


def non714_placements():
    r = ref()
    enc = {canonical_placement(legacy_placement(a, b, t)) for a, b, t in r.pairs714()}
    return [p for p in all_placements() if p not in enc]


def main():
    global SPEC
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--n5", type=int, default=150)
    ap.add_argument("--n7", type=int, default=30)
    ap.add_argument("--n9", type=int, default=3)
    ap.add_argument("--nnew", type=int, default=30)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--procs", type=int, default=16)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    SPEC = a.spec
    rng = random.Random(a.seed)
    jobs = []
    r = ref()
    only = set(a.only.split(",")) if a.only else None

    def add(d, idx, pi, pl, tag, **opts):
        if only and tag.split(":")[0] not in only:
            return
        jobs.append(dict(d=d, idx=idx, pi=pi, placement=pl, tag=tag, opts=opts, spec=SPEC))

    for d, n, fn in [(5, a.n5, "d5_valid_all.csv"), (7, a.n7, "d7_valid_all.csv")]:
        rows = list(csv.reader(open(os.path.join(SPEC, fn))))
        for row in rng.sample(rows, n):
            idx, pi, pl = legacy_row(row)
            add(d, idx, pi, pl, f"d{d}valid", stim=(d == 5), depol=(d == 5 and rng.random() < 0.2))
        for idx in rng.sample(range(714 * 40320), n):
            pi, f1, f2, tw = r.config(idx)
            add(d, idx, pi, legacy_placement(f1, f2, tw), f"d{d}rand", stim=(d == 5),
                depol=(d == 5 and rng.random() < 0.2))
    # D9: D7-valid rows (column model by fcc_port only; python ref too slow at D9)
    rows7 = list(csv.reader(open(os.path.join(SPEC, "d7_valid_all.csv"))))
    for row in rng.sample(rows7, a.n9):
        idx, pi, pl = legacy_row(row)
        add(9, idx, pi, pl, "d9valid7", colmodel=False)
    for idx in rng.sample(range(714 * 40320), a.n9):
        pi, f1, f2, tw = r.config(idx)
        add(9, idx, pi, legacy_placement(f1, f2, tw), "d9rand", colmodel=False)
    # non-714 placements
    new = non714_placements()
    a6 = canonical_placement("d f1s d d d f2s d d d f2e f1e d")
    assert a6 in new, "A6 example not in the non-714 set"
    chosen = [a6] + rng.sample([p for p in new if p != a6], a.nnew - 1)
    for k, pl in enumerate(chosen):
        if pl == a6:
            pi = [6, 0, 3, 4, 1, 5, 2, 7]
        else:
            pi = list(range(8)); rng.shuffle(pi)
            if k % 2 == 0:  # look for a column-valid pi so both outcomes are exercised
                for _ in range(400):
                    cand = list(range(8)); rng.shuffle(cand)
                    if column_model_distance(5, cand, pl) == 5:
                        pi = cand; break
        add(5, None, pi, pl, "d5new", stim=True)
        add(7, None, pi, pl, "d7new")
    # D3
    add(3, None, None, None, "d3", colmodel=False, stim=True)

    print(f"{len(jobs)} jobs, {len(new)} non-714 placements", flush=True)
    t = time.time()
    with mp.Pool(a.procs) as pool:
        recs = pool.map(run_one, jobs, chunksize=1)
    print(f"done in {time.time() - t:.1f}s", flush=True)
    json.dump(dict(n_non714=len(new), wall=time.time() - t, records=recs), open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
