"""Checks of declib.py against known answers.  Writes results/validation.json.

1. Fault table: same classes and rates as memlib.fault_model and as Stim's own detector error model.
2. Exact minimum-weight decoder: no failing set of at most (d-1)/2 faults for the schedule of
   Eq. (1); for invalid schedules the same non-zero f_1, f_2, f_3 as recorded in experiments/memory.
3. BP+OSD: f_1, f_2 recorded in experiments/memory (settings scan and census).
4. Counting: the number of failing sets equals a direct enumeration of all pairs of faults.
Usage:  python validate.py      (5 processes, under a minute)
"""
from __future__ import annotations

import csv
import json
import os

for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(name, "1")

from multiprocessing import Pool

import numpy as np

import declib as dl
import memlib as ml

MEMORY = dl.REPO / "experiments" / "memory" / "results"


def table_check(**kw) -> dict:
    faults = dl.fault_table(dl.memory_circuit(p=1e-3, **kw))
    ours = {(row.tobytes(), int(o)): r for row, o, r in zip(faults.detectors[1:], faults.observable[1:], faults.rate[1:])}
    out = dict(kw, classes=len(ours), locations=faults.n_locations)
    p = 1e-7
    stim_rates = {}
    for instruction in dl.memory_circuit(p=p, **kw).detector_error_model().flattened():
        if instruction.type == "error":
            row, o = np.zeros(faults.n_detectors, np.uint8), 0
            for t in instruction.targets_copy():
                if t.is_relative_detector_id():
                    row[t.val] ^= 1
                else:
                    o ^= 1
            stim_rates[row.tobytes(), o] = stim_rates.get((row.tobytes(), o), 0) + instruction.args_copy()[0] / p
    out["same_classes_as_stim"] = set(ours) == set(stim_rates)
    out["largest_relative_difference_to_stim"] = max(abs(ours[e] / stim_rates[e] - 1) for e in ours)
    if faults.n_detectors <= 63:
        model = ml.fault_model(dl.memory_circuit(p=1e-3, **kw))
        theirs = {}
        for effect, rate in zip(model.class_effect[1:], model.class_rate[1:]):
            row = ((int(effect) >> np.arange(faults.n_detectors).astype(object)) & 1).astype(np.uint8)
            theirs[row.tobytes(), int(effect) >> 63] = rate
        out["same_as_memlib"] = set(ours) == set(theirs) and max(abs(ours[e] - theirs[e]) for e in ours) < 1e-9
    return out


def brute_force_pairs(faults: dl.Faults, prediction_of) -> int:
    """Failing pairs of faults, one by one over pairs of locations and their components."""
    c = faults.count.tocoo()
    fault_loc = np.repeat(c.row, c.data)
    fault_class = np.repeat(c.col, c.data)
    words = dl.pack(faults.detectors)
    failures = 0
    for i in range(len(fault_loc)):
        later = np.flatnonzero(fault_loc > fault_loc[i])
        s = words[fault_class[later]] ^ words[fault_class[i]]
        o = faults.observable[fault_class[later]] ^ faults.observable[fault_class[i]]
        keys = s[:, 0]
        position = np.searchsorted(prediction_of[0], keys)
        failures += int(np.sum(prediction_of[1][position] != o))
    return failures


def compare_census(job) -> dict:
    d, row = job
    faults = dl.fault_table(dl.memory_circuit(d, row["placement"], row["pi"], 1e-3, noise=row["noise"]))
    sets = dl.FaultSets(faults, 3 if d == 7 else 2)
    r = dl.test(dl.MemlibTable(faults, 3 if d == 7 else 2), sets)["by_weight"]
    lookup = dl.test(dl.LookupTable(faults, sets.max_weight, sets), sets)["by_weight"]
    entry = dict(d=d, family=row["family"], noise=row["noise"], D=int(row["circuit_distance"]),
                 f={w: r[w]["f"] for w in r}, recorded={w: float(row[f"mw_f{w}"]) for w in r},
                 failing_sets={w: r[w]["failing_sets"] for w in r},
                 lookup_table_agrees=all(lookup[w]["failing_sets"] == r[w]["failing_sets"] for w in r))
    if row["bposd_f2"]:
        b = dl.test(dl.BpOsd(faults, 1e-4), dl.FaultSets(faults, 2))["by_weight"]
        entry.update(bposd_f2=b[2]["f"], bposd_f2_recorded=float(row["bposd_f2"]), bposd_failing_pairs=b[2]["failing_sets"])
    return entry


def compare_settings(row) -> dict:
    faults = dl.fault_table(dl.memory_circuit(5, p=1e-3, **dl.EQ1))
    sets = dl.FaultSets(faults, 2)
    q = dict(row["parameters"])
    prior = q.pop("p_prior")
    q.pop("schedule")
    r = dl.test(dl.BpOsd(faults, prior, **q), sets)
    out = dict(row["parameters"], f1=r["by_weight"][1]["f"], f1_recorded=row["f1"], f2=r["by_weight"][2]["f"],
               f2_recorded=row["f2"], failing_pairs=r["by_weight"][2]["failing_sets"])
    if prior == 1e-3 and q["osd_method"] == "OSD_0":     # many failures: a good test of the counting
        keys = sets.unique[:, 0]
        order = np.argsort(keys)
        out["failing_pairs_by_direct_enumeration"] = brute_force_pairs(faults, (keys[order], r["prediction"][order]))
    return out


def picked_rows() -> list:
    jobs = []
    for d, file in ((5, "census.csv"), (7, "census_d7.csv")):
        picked, seen = [], set()
        for row in csv.DictReader(open(MEMORY / file)):
            key = (row["family"], row["noise"], row["circuit_distance"])
            if row["family"] != "bare" and key not in seen:
                seen.add(key)
                picked.append((d, row))
        jobs += picked[:8]
    return jobs


def _call(job):
    function, argument = job
    return function.__name__, function(**argument) if function is table_check else function(argument)


def main():
    jobs = [(table_check, dict(d=d, noise=noise, flagged=flagged, detectors=detectors, **dl.EQ1))
            for d in (5, 7) for noise in ("standard", "noidle")
            for flagged, detectors in (("own", "sector"), ("XZ", "sector"), ("XZ", "all"))]
    jobs.append((table_check, dict(d=5, basis="X", flagged="XZ", **dl.EQ1)))
    jobs += [(compare_census, job) for job in picked_rows()]
    jobs += [(compare_settings, row) for row in json.loads((MEMORY / "bposd_settings.json").read_text())["bposd"]]
    out = {}
    with Pool(5) as pool:
        for name, entry in pool.imap(_call, jobs, chunksize=1):
            out.setdefault(name, []).append(entry)
            print(name, entry, flush=True)
    close = lambda a, b: abs(a - b) <= 1e-9 * max(abs(a), abs(b))
    summary = dict(
        fault_tables=len(out["table_check"]),
        fault_tables_ok=sum(bool(e["same_classes_as_stim"] and e.get("same_as_memlib", True)
                                 and e["largest_relative_difference_to_stim"] < 1e-5) for e in out["table_check"]),
        census_rows=len(out["compare_census"]),
        census_rows_ok=sum(e["lookup_table_agrees"] and all(close(e["f"][w], e["recorded"][w]) for w in e["f"])
                           for e in out["compare_census"]),
        bposd_values=sum("bposd_f2" in e for e in out["compare_census"]) + len(out["compare_settings"]),
        bposd_values_ok=sum("bposd_f2" in e and close(e["bposd_f2"], e["bposd_f2_recorded"]) for e in out["compare_census"])
        + sum(close(e["f1"], e["f1_recorded"]) and close(e["f2"], e["f2_recorded"]) for e in out["compare_settings"]))
    print(summary)
    text = json.dumps(dict(summary=summary, **out), indent=1, default=lambda x: x.item())
    (dl.HERE / "results" / "validation.json").write_text(text)


if __name__ == "__main__":
    main()
