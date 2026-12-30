"""Recheck the stored measurements and their input fingerprints, offline.

This checks consistency of the records, not the truth of a theorem. For new
data, run the solvers, their separate audits and the certificate checker.
"""
from __future__ import annotations

import ast
import json
import re
from collections import Counter
from functools import cache
from pathlib import Path
from statistics import median

from benchmark import CPP, ROOT, digest, golden, require
from benchmark_compact import DISTANCES, MODES, engines
from benchmark_memory import DISTANCES as MEMORY_DISTANCES
from formal.verify import PROOFS, STANDARD

HERE = Path(__file__).resolve().parent
RECORDS = HERE / "results"
SOURCES = (CPP, HERE, HERE / "baselines", ROOT / "proof/checks", ROOT / "paper/scripts",
           ROOT / "experiments/beyond_d9/scripts")
JOBS = {"65278218": [5, 7, 9], "65278220": [11],
        "65278221": [13, 35, 101, 201, 501, 1001, 2001, 1000000001],
        "65278250": [3001, 4001]}
# The article's script has since gained the timing of compact_sweep; the function used here, classify(), is unchanged.
PATTERNS = HERE / "baselines/patterns-65278225/measure_patterns.py"
FILES = set()


@cache
def expected(d):
    csv, counts, stream = golden(d)
    return digest(csv), digest(counts), digest(stream), stream.count(b"\n")


def fingerprint(path, value):
    require(path.is_file() and digest(path.read_bytes()) == value, f"changed input {path}")
    FILES.add(path)


def record(name):
    data = json.loads((RECORDS / (name + ".json")).read_text())
    require((data["job"] or "local") == name.split("-")[-1], name)
    files = data["sources"]
    require({"twoflag.cpp", "fast_sweep.cpp", *(h.name for h in CPP.glob("*.hpp"))} <= files.keys(), name)
    for file, value in files.items():
        if file == PATTERNS.name:
            fingerprint(PATTERNS, value)
            continue
        found = [folder / file for folder in SOURCES if (folder / file).is_file()]
        require(len(found) == 1, file)
        fingerprint(found[0], value)
    return data


def log(name):
    text = (RECORDS / f"tf-{name}.log").read_text()
    pairs = re.findall(r"^([a-f0-9]{64})  (\S+)$", text, re.MULTILINE)
    require(pairs and "Traceback" not in text, name)
    for value, filename in pairs:
        path = ROOT / filename
        if name == "methods-65278243" and filename in ("twoflag/cppcore.py", "twoflag/linear_witness.py"):
            path = HERE / "baselines" / name / path.name
        elif path.name == PATTERNS.name:
            path = PATTERNS
        fingerprint(path, value)
    return text


def objects(text):
    return [json.loads(x) for x in text.splitlines() if x.startswith('{"')]


def sweeps():
    for job, distances in JOBS.items():
        data = record(f"sweep-{job}")
        cases = data["cases"]
        require([(c["distance"], c["mode"]) for c in cases] ==
                [(d, m) for d in distances for m in
                 (("csv", "count") if d <= 9 else ("text",) if d == 11 else ("csv",))], job)
        require(data["runs"] == (1 if job == "65278250" else 3), job)
        for c in cases:
            d, mode = c["distance"], c["mode"]
            csv, counts, stream, n = expected(min(d, 11))
            require((n, 954*40320, stream) == (c["n_valid"], c["n_schedules"], c["comparison_sha256"]), job)
            require(c["threads"] == (8 if d == 11 else 1), job)
            require(c["comparison"] == ("certified" if d <= 11 else "d9_prediction"), job)
            if mode == "csv":
                require((csv, counts) == (c["csv_sha256"], c["counts_sha256"]), job)
            engines = {"chain"} if d > 32767 else {"chain", "frontier"}
            require(set(c["metrics"]) == engines, job)
            for engine, x in c["metrics"].items():
                method = "chain" if engine == "chain" else "diagram" if d < 31 else "rows"
                require(x["bound_method"] == method and x["lower_bound"] == d, (d, engine))
                if method == "chain":
                    require(x["chain_cases"] == 6144 and x["chain_states"] == 6, d)
            if d <= 11:
                engines.add("reference")
                require(data["fast_runs"] == 11, job)
            for key in (["wall_s"] if d == 11 else ["wall_s", "internal_s"]):
                values = {}
                for engine in engines:
                    samples = [x[key] for x in c[engine]]
                    runs = data["runs" if engine == "reference" else "fast_runs"]
                    require(len(samples) == runs and min(samples) > 0, (job, d, engine))
                    values[engine] = median(samples)
                if d <= 11:
                    for engine in ("frontier", "chain"):
                        values["speedup_" + engine] = values["reference"]/values[engine]
                require(values == c["median_" + key], (job, key))
            m = c["median_wall_s"]
            print(f"d={d:10} {mode:5}", " ".join(f"{k}={1000*v:.4g}ms" for k, v in m.items() if k in engines))


def baselines():
    for job in ("65278244", "local"):
        data = record("revisions-" + job)
        require(data["runs"] == 24 and [(c["distance"], c["mode"]) for c in data["cases"]] ==
                [(d, m) for d in (5, 7, 9, 11) for m in ("csv", "count")], job)
        for c in data["cases"]:
            require(expected(c["distance"])[2:] == (c["comparison_sha256"], c["n_valid"]), job)
            samples = c["wall_and_internal_s"]
            require(set(samples) == {"early", "intermediate", "frontier", "chain"}, job)
            require(all(len(v) == data["runs"] for v in samples.values()), job)
            for i, key in enumerate(("median_wall_s", "median_internal_s")):
                times = {k: median(p[i] for p in v) for k, v in samples.items()}
                require(min(times.values()) > 0, job)
                for engine in ("frontier", "chain"):
                    times["early_over_" + engine] = times["early"]/times[engine]
                require(times == c[key], (job, key))
    for job in ("65278225", "local"):
        data = record("patterns-" + job)
        require(data["runs"] == 11 and [c["d"] for c in data["cases"]] == [5, 7, 9, 11], job)
        for c in data["cases"]:
            d = c["d"]
            fingerprint(ROOT / f"experiments/beyond_d9/r5/logs/plan_hyp_{d}_sub.txt", c["plan"])
            require(expected(d)[2:] == (c["sha256"], c["n_valid"]), d)
            require(all(len(v) == data["runs"] and min(v) > 0 for v in c["seconds"].values()), job)
            times = {k: median(v) for k, v in c["seconds"].items()}
            require(c["comparisons"] == 954*c["words"] and times == c["medians"], job)
            require({k: times["article"]/times[k] for k in ("frontier", "chain")} == c["speedup"], job)


def frontiers():
    for job, count in (("bound-65278245", 34), ("bound-65278246", 32), ("bound-65278247", 98),
                       ("rows-65278224", 104), ("bidir-65278381", 116), ("separator-65278249", 24)):
        text = log(job)
        rows = objects(text)
        require(len(rows) == count, job)
        for x in rows:
            control = x.get("control", x.get("test") == "ctrl")
            require(x.get("distance", x.get("value")) == x["d"] - control, (job, x))
            if x.get("action") == "audit":
                require(x["audited_masks"] > 0, job)
        if job.startswith(("rows", "bidir")):
            require(sum(map(int, re.findall(r"^random (?:plans )?(\d+)", text, re.MULTILINE))) == 930, job)
        if job.startswith("rows"):
            require({x["control"] for x in rows if x["d"] == 4001 and x["items"] == 10007001} == {0, 1}, job)
    sparse = objects(log("sparse-65278248"))
    require(len(sparse) == 14 and all(not x["counterexample"] and x["ctrl_found"]
                                      and x["ctrl_cost"] == x["d"]-1 for x in sparse), "sparse")


def audits():
    text = log("audit-65278222")
    for phrase in ("Checked 6144 masks", "no exit", "admits an exit", "All nine seeds verified",
                   "All four one-entry controls give slack -1", "d=101 all items=6426 choices=160776 OK"):
        require(phrase in text, phrase)
    text = log("methods-65278243")
    rows = objects(text)
    require(sum(int(n) for n in re.findall(r"^\d+ (?:minimal|sub|all) (\d+) ", text, re.MULTILINE)) == 3420, "cuts")
    require("variables=10002 nodes=52500 width=7" in text, "central cut")
    weights = [x for x in rows if "replayed" in x]
    require([x["d"] for x in weights] == [5, 7, 9, 11] and all(x["rows"] == 1344 for x in weights), "weights")
    require(sum(x["replayed"] for x in weights) == 4230, "replays")
    require(any(x.get("d") == 1000001 and x.get("bad_set_weight") == 999999 for x in rows), "large replay")
    text = log("extensions-65278225")
    for d in (5, 7, 9):
        require(f"matched {d} {expected(d)[2]}" in text and f"violations=0 fixed={d}" in text, d)
    tests = re.findall(r"^d=(\d+) n=500 checked=(\d+) skipped=0 all=(\d+) ", text, re.MULTILINE)
    require(len(tests) == 10 and all(n == ("500" if int(d) < 18 else hits) for d, n, hits in tests), "bounds")
    hist = Counter((x["d"], x["d_circuit"]) for x in objects(text) if "d_circuit" in x)
    require(hist == {(5, 3): 4, (5, 4): 2, (5, 5): 34, (7, 7): 5, (9, 9): 4}, hist)
    suite = (RECORDS / "tf-regress-65278223.log").read_text()
    require(re.search(r"^605 passed in ", suite, re.MULTILINE), "project tests")
    updated = log("regress-65281644")
    require(re.search(r"^623 passed in ", updated, re.MULTILINE), "compact project tests")

    text = log("repeated-65279202")
    for phrase in ("All 16 symbolic strip charts passed.", "Inductive excess [(0, 576)]",
                   "minimum initial slack 0 minimum step slack 0",
                   "minimum initial slack 0 minimum step slack -2",
                   "F inequality 393216 tight 36074", "I inequality 55296 tight 3352",
                   "F inequality 393216 tight 31500", "I inequality 82944 tight 3783",
                   "extra first-block checks 288", "Static precedence tests 7936 replayed witnesses with controls 22",
                   "Two-round cases at distance 4 and 5 {4: 64, 5: 64}", "All four witness orders and 16,384",
                   "Stim baseline and injected circuits agree in both orders"):
        require(phrase in text, phrase)
    comparisons = re.findall(r"^Exact gate comparisons by .*? (\{.*\})$", text, re.MULTILINE)
    require(len(comparisons) == 1, "gate comparisons")
    counts = ast.literal_eval(comparisons[0])
    require(counts == {(1, 5): 1, (2, 3): 92, (2, 4): 6, (2, 5): 39, (3, 3): 1,
                       (3, 4): 2, (3, 5): 29, (4, 3): 2, (4, 4): 6, (4, 5): 25}, counts)
    static = re.findall(r"^distance (\d+) witnesses and controls (\d+)$", text, re.MULTILINE)
    require([(int(d), int(n)) for d, n in static] ==
            [(5, 64), (7, 256), (9, 448), (11, 640), (13, 78), (17, 114), (21, 150), (31, 240)], static)
    crossing = re.findall(r"^d (\d+) anchors (\d+) witnesses and controls (\d+) faults (\d+) Stim (True|False)$",
                          text, re.MULTILINE)
    require([(int(d), int(a), int(n), int(w), stim) for d, a, n, w, stim in crossing] ==
            [(2*a+3, a, k*(3*a-2), 2*a+2, stim) for stim, k in (("False", 64), ("True", 2))
             for a in range(1, 5)], "crossing circuits")
    text = log("geometry-65280149")
    require("Verified 103 patches, 5553 chains, max d=503, project=True." in text, "regrouping")
    recovery = re.findall(r"^d=(\d+) qubits=(\d+) rank=(\d+) kernel_dim=(\d+) all basis columns match$",
                          text, re.MULTILINE)
    require([tuple(map(int, row)) for row in recovery] ==
            [(d, (d+1)**2//2-1, (d+1)**2//4-1, (d+1)**2//4) for d in range(3, 302, 2)], "spin recovery")
    circuits = re.findall(r"^d (\d+) witnesses per basis (\d+) controls per basis (\d+) signatures (\d+)$",
                          text, re.MULTILINE)
    require([tuple(map(int, row)) for row in circuits] ==
            [(2*a+3, 64*(3*a-2), 64*(3*a-2), 256*(3*a-2)) for a in range(1, 10)], "detectors")


def minimal():
    text = log("minimal-65281185")
    for d, groups, flags in ((5, 56, 3754), (7, 5040, 14232), (9, 1260, 12867)):
        _, _, stream, count = expected(d)
        require(f"d{d} groups={groups} signatures={flags} valid={count} " in text, (d, "groups"))
        require(f"d{d} isolated_full=21 overlap=0" in text, (d, "disjoint"))
        require(f"d{d} 299 vs 40 vs 21 OK" in text, (d, "21 tests"))
        require(f"d{d}_valid.txt {count} {stream} OK" in text, (d, "stream"))
    require(text.count("mandatory 54ad5aab55 (21)") == 3, "indispensable positions")
    require("21 common witnesses x 3 threshold tables x 4096 toggle sets verified" in text and
            "Common isolated witnesses match" in text, "common witnesses")


def compact():
    text = log("compact-65281351")
    require("OK all 3 x 1024 x 56 lookup decisions" in text and
            "all safe masks vs. literal 2^12 faults" in text, "compact tables")
    for d in (5, 7, 9):
        require(f"OK d={d} all 38465280 listed verdicts" in text and
                f"OK d={d} chain profile and 33 x 8! layouts, n_valid={expected(d)[3]}" in text, d)
    for job in ("65281351", "local"):
        data = record("compact-" + job)
        require(data["threads"] == 1 and data["runs"] == (24 if job != "local" else 12), job)
        require(data["fields"] == ["wall_s", "internal_s", "check_s"], job)
        require([(c["distance"], c["mode"]) for c in data["cases"]] ==
                [(d, mode) for d in DISTANCES for mode in MODES], job)
        for row in data["cases"]:
            d, mode = row["distance"], row["mode"]
            csv, counts, stream, n = expected(min(d, 11))
            require((row["n_valid"], row["stream_sha256"]) == (n, stream), (job, d, mode))
            require(row["comparison"] == ("certified" if d <= 11 else "d9_prediction"), job)
            require(row.get("valid_sha256") == (csv if mode != "count" else None), job)
            require(row.get("counts_sha256") == (counts if mode == "both" else None), job)
            samples = row["samples"]
            require(set(samples) == set(row["median"]) == set(engines(d)), job)
            for name, rows in samples.items():
                require(len(rows) == data["runs"] and
                        all(wall >= total >= check > 0 for wall, total, check in rows), (job, d, name))
                require(list(map(median, zip(*rows, strict=True))) == row["median"][name],
                        (job, d, mode, name))


def accounting():
    jobs = set(JOBS)
    for path in RECORDS.glob("tf-*.log"):
        jobs.add(path.stem.split("-")[-1])
    jobs.add("65278244")
    lines = (RECORDS / "slurm.log").read_text().splitlines()
    require(len(lines) == len(jobs) == 21, "job count")
    for line in lines:
        job, name, state, elapsed, status, cpus = line.split("|")
        require(job in jobs and name.startswith("tf-") and state == "COMPLETED" and status == "0:0", line)
        require(elapsed != "00:00:00" and int(cpus) > 0, line)
        jobs.remove(job)


def memory():
    data = record("memory-local")
    require(data["system"] == "Darwin" and data["arch"] == "arm64", "RSS platform")
    require(data["threads"] == 1 and data["mode"] == "count" and data["runs"] == 16, "RSS run")
    for d, case in zip(MEMORY_DISTANCES, data["cases"], strict=True):
        require((case["distance"], case["n_valid"]) == (d, expected(min(d, 9))[3]), d)
        peaks = case["peak_rss_bytes"]
        require(len(peaks) == data["runs"] and min(peaks) > 0, (d, "peak RSS"))
        require(median(peaks) == case["median_bytes"], (d, "median peak RSS"))


def proof_record():
    """Detect a stale or incomplete verification transcript without invoking Lean."""
    folder = HERE / "formal"
    text = (folder / "verified.txt").read_text()
    require(text.startswith("Lean (version 4.24.0,"), "Lean toolchain")
    require({f.stem for f in folder.glob("*.lean")} == PROOFS.keys(), "proof modules")
    sources = {f"{mod}.lean" for mod in PROOFS} | {
        "lean-toolchain", "tools/Recheck.lean", "verify.py", "frame_fixtures.py", "list_fixtures.py"
    }
    for value, filename in re.findall(r"^([a-f0-9]{64}) (\S+)$", text, re.MULTILINE):
        require(filename in sources, f"unexpected or duplicate source {filename}")
        sources.remove(filename)
        fingerprint(folder / filename, value)
    require(not sources, f"missing proof inputs {sources}")
    names = [name for ns in PROOFS.values() for name in ns]
    reports = re.findall(
        r"^'([^']+)' (?:does not depend on any axioms|depends on axioms: \[([^\]]+)\])$",
        text, re.MULTILINE,
    )
    require([name for name, _ in reports] == names, "theorem manifest")
    for name, dependencies in reports:
        require(not dependencies or set(dependencies.split(", ")) <= STANDARD, name)
    require(f"Checked {len(names)} declarations in {len(PROOFS)} modules." in text, "axiom audit")
    require("Replayed 5232 declarations including 3755 theorem proofs in 100 modules over Init and Std."
            in text, "kernel replay")
    require("Rechecked 66 repeated theorem proofs. Excluded 44 compiler-generated _unsafe_rec helpers."
            in text, "kernel replay exceptions")
    require("Matched 6733 projected frames and weights. "
            "973070a0f2a940e5e26bad441f3600374179817349eab53f7b62c6b898f2bdc5" in text, "frame checks")
    for d in (5, 7, 9):
        require(f"d={d} all 38,465,280 decisions match, {expected(d)[3]:,} valid" in text, d)
    require(text.endswith("Decision words SHA-256 "
                          "f6aad273fd0e2ab0f38f714a51e075ed8fc2e59599e5059d77f13ae6662de52c\n"),
            "Lean list comparison")


if __name__ == "__main__":
    sweeps()
    baselines()
    frontiers()
    audits()
    minimal()
    compact()
    accounting()
    print(f"Verified 21 Duke job records and the benchmarks with {len(FILES)} distinct inputs.")
    memory()
    proof_record()
    print(f"Verified local peak RSS and the proof transcript. {len(FILES)} total distinct inputs.")
