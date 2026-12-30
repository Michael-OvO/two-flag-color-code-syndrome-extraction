"""Same-host count-only comparison with the paper's critical-pattern implementation.

Run the original classify function plus the original ft1 evaluation. Keep the
Python interpreter warm as in measure_patterns.py. Each new C++ run starts
from a fresh process, compiles no code in the timer and reports all counts.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from statistics import median

from benchmark import CPP, FLAGS, ROOT, digest, golden, require

for variable in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ[variable] = "1"
sys.path.insert(0, str(ROOT / "paper/scripts"))
import measure_patterns as article
import numpy as np


def expanded(d, expected):
    """Outside the timer, restore all orders for the original word test."""
    cp = article.cp
    orders = cp.all_perms()
    patterns = set().union(*(cp.family(m) for m in article.UNION[d]))
    words = cp.critical_words(patterns, orders)
    names = [bytes(int(x)+48 for x in pi) for pi in orders.tolist()]
    data = bytearray()
    for placement in cp.canonical_placements():
        key = cp.cheap_word(placement)
        prefix = placement.encode() + b" "
        for i in np.flatnonzero((words & key) == 0):
            data += prefix + names[i] + b"\n"
    require(data == expected, f"reference expansion differs at d={d}")


def case(folder, d, runs):
    expected = golden(d)[2]
    count = expected.count(b"\n")
    expanded(d, expected)
    times = {key: [] for key in ("evaluation", "classify", "article", "frontier", "chain")}
    plan = article.BEYOND / "r5/logs" / f"plan_hyp_{d}_sub.txt"
    for i in range(runs+1):
        group = ["article", "frontier", "chain"]
        for name in group[i % 3:] + group[:i % 3]:
            if name == "article":
                args = [folder / "ft1", plan, "1"]
                start = time.perf_counter_ns()
                answer = subprocess.run(args, check=True, capture_output=True)
                end = time.perf_counter_ns()
                valid, words, comparisons = article.classify(d)
                stop = time.perf_counter_ns()
                require(int(answer.stdout.split()[-1]) == d and valid == count, name)
                if i:
                    times["evaluation"].append((end-start)/1e9)
                    times["classify"].append((stop-end)/1e9)
            else:
                args = [folder / "fast", "--distance", str(d), "--threads", "1"]
                if name == "chain":
                    args.append("--chain")
                start = time.perf_counter_ns()
                result = subprocess.run(args, check=True, cwd=folder, capture_output=True)
                stop = time.perf_counter_ns()
                info = json.loads(result.stdout)
                require(info["n_valid"] == count and info["n_schedules"] == 38465280 and
                        info["engine"] == name and info["threads"] == 1 and info["lower_bound"] == d, name)
            if i:
                times[name].append((stop-start)/1e9)
    middle = {k: median(x) for k, x in times.items()}
    ratio = {name: middle["article"]/middle[name] for name in ("frontier", "chain")}
    print(d, count, middle, ratio, flush=True)
    return {"d": d, "words": words, "comparisons": comparisons, "n_valid": count,
            "sha256": digest(expected), "plan": digest(plan.read_bytes()), "seconds": times,
            "medians": middle, "speedup": ratio}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--runs", type=int, default=11)
    a = p.parse_args()
    require(a.runs > 0 and not a.out.exists(), "positive run count and new output path required")
    cxx = os.environ.get("CXX", "g++")
    job = os.environ.get("SLURM_JOB_ID")
    src = article.BEYOND / "scripts/ft1.cpp"
    paths = [Path(__file__), Path(article.__file__), Path(article.cp.__file__), src,
             CPP / "twoflag.cpp", CPP / "fast_sweep.cpp", *sorted(CPP.glob("*.hpp"))]
    cpu = platform.machine()
    if Path("/proc/cpuinfo").exists():
        cpu = next((s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                    if s.startswith("model name")), cpu)
    result = {"job": job, "host": platform.node() if job else "local", "cpu": cpu,
              "sources": {f.name: digest(f.read_bytes()) for f in paths}, "python": platform.python_version(),
              "compiler": subprocess.check_output([cxx, "--version"], text=True).splitlines()[0],
              "flags": FLAGS, "numpy": np.__version__, "runs": a.runs, "cases": []}
    with tempfile.TemporaryDirectory(prefix="patterns-") as tmp:
        folder = Path(tmp)
        for name, file in (("ft1", src), ("fast", CPP / "fast_sweep.cpp")):
            subprocess.run([cxx, *FLAGS, file, "-o", folder / name], check=True)
        for d in article.UNION:
            result["cases"].append(case(folder, d, a.runs))
            a.out.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
