"""Re-run saved development builds against the current implementation on one CPU.

Pass the historical one-file frontiers with --early and optionally --intermediate.
The source hashes are recorded. The full generated CSVs, counts and all summary
invariants are checked before accepting any time. All runs use fresh processes.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import tempfile
import time
from pathlib import Path
from statistics import median

from benchmark import CPP, FIELDS, FLAGS, RESULTS, digest, golden, require


def compare(folder, versions, d, mode, runs):
    valid, counts, expected = golden(d)
    summary = json.loads((RESULTS / f"d{min(d, 9)}_summary.json").read_text())["all954"]
    summary["distance"] = d
    samples = {k: [] for k in versions}
    out = folder / "valid.csv"
    cells = folder / "counts.csv"
    args = ["--distance", str(d), "--threads", "1"]
    if mode == "csv":
        args.extend(["--out", out, "--counts", cells])
    order = list(versions)
    for i in range(runs):
        # Rotate first position. Reverse alternate groups of rotations.
        j = i % len(order)
        seq = order[j:] + order[:j]
        for name in (reversed(seq) if i // len(order) % 2 else seq):
            start = time.perf_counter_ns()
            proc = subprocess.run([*versions[name], *args], cwd=folder, check=True, capture_output=True)
            wall = (time.perf_counter_ns() - start) / 1e9
            info = json.loads(proc.stdout)
            require(info["threads"] == 1 and info["lower_bound"] == d, name)
            for key in FIELDS:
                require(info[key] == summary[key], (name, d, key, info[key], summary[key]))
            if mode == "csv":
                require(out.read_bytes() == valid and cells.read_bytes() == counts, (d, name, mode))
                out.unlink()
                cells.unlink()
            samples[name].append([wall, info["time_total_s"]])
    result = {"distance": d, "mode": mode, "comparison_sha256": digest(expected),
              "n_valid": summary["n_valid"], "wall_and_internal_s": samples}
    for i, key in enumerate(["wall_s", "internal_s"]):
        row = {k: median(a[i] for a in x) for k, x in samples.items()}
        row.update({"early_over_" + name: row["early"] / row[name] for name in ["frontier", "chain"]})
        result["median_" + key] = row
        print(d, mode, key, row, flush=True)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--early", type=Path, required=True)
    p.add_argument("--intermediate", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--runs", type=int, default=24)
    p.add_argument("--distances", type=int, choices=(5, 7, 9, 11), nargs="+", default=[5, 7, 9, 11])
    args = p.parse_args()
    require(not args.out.exists() and args.runs > 0, "new output path and positive run count required")
    cxx = os.environ.get("CXX", "g++")
    cpu = platform.machine()
    if Path("/proc/cpuinfo").exists():
        cpu = next((s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                    if s.startswith("model name")), cpu)
    flags = [*FLAGS, "-I", str(CPP)]
    sources = {"early": args.early}
    if args.intermediate:
        sources["intermediate"] = args.intermediate
    sources["frontier"] = CPP / "fast_sweep.cpp"
    files = [*sources.values(), CPP / "twoflag.cpp", *CPP.glob("*.hpp"), Path(__file__), Path(__file__).with_name("benchmark.py")]
    job = os.environ.get("SLURM_JOB_ID")
    result = {"host": platform.node() if job else "local", "cpu": cpu, "job": job,
              "compiler": subprocess.check_output([cxx, "--version"], text=True).splitlines()[0],
              "flags": [*FLAGS, "-I", "twoflag/cpp"], "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
              "sources": {s.name: digest(s.read_bytes()) for s in files}, "runs": args.runs, "cases": []}
    with tempfile.TemporaryDirectory(prefix="revisions-") as tmp:
        folder = Path(tmp)
        versions = {}
        for name, src in sources.items():
            executable = folder / name
            subprocess.run([cxx, *flags, src, "-o", executable], check=True)
            versions[name] = [executable]
        versions["chain"] = [folder / "frontier", "--chain"]
        for d in args.distances:
            for mode in ("csv", "count"):
                result["cases"].append(compare(folder, versions, d, mode, args.runs))
                args.out.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
