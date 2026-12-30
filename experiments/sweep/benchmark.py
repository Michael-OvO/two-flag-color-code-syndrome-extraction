"""Check complete outputs and time cold native processes. Standard library only.

Run in a fresh temporary directory on one compute node. All programs are
compiled there, with identical flags. Output checks happen outside the timer.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import platform
import subprocess
import tempfile
import time
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[2]
CPP = ROOT / "twoflag/cpp"
RESULTS = ROOT / "twoflag/results"
CERT = ROOT / "certify/results"
FIELDS = ("distance", "placements", "n_placements", "n_schedules", "n_valid",
          "n_valid_legacy714", "distinct_base_tables", "orbits",
          "distinct_capped_tables", "distinct_valid_tables")
FLAGS = ["-std=c++20", "-O3", "-pthread"]


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def golden(d: int):
    """Verify stored CSV bytes against the certificate before timing either program."""
    source = min(d, 9)
    summary = json.loads((CERT / "certificate_summary.json").read_text())["distances"][str(source)]
    expected = gzip.decompress((CERT / f"d{source}_valid.txt.gz").read_bytes())
    require(summary["certified"] and digest(expected) == summary["valid_list_sha256"], "certificate")
    if d == 11:
        merged = json.loads((CERT / "d11/merged.json").read_text())
        require(merged["v11_equals_v9_certified"] and merged["run_info"]["list_sha256"] == digest(expected),
                "d11 certificate")
    counts = (RESULTS / f"d{source}_counts.csv").read_bytes()
    valid = gzip.decompress((RESULTS / f"d{source}_valid.csv.gz").read_bytes())
    placement = {r[0]: r[1] for r in (line.split(b",") for line in counts.splitlines()[1:])}
    lines = iter(valid.splitlines())
    next(lines)
    require(b"".join(placement[p] + b" " + pi + b"\n" for p, _, pi in
                     (line.split(b",") for line in lines)) == expected, "CSV vs certified list")
    return valid, counts, expected


def measure(folder, d, threads, mode, runs, fast_runs):
    valid, counts, expected = golden(d)
    golden_summary = json.loads((RESULTS / f"d{min(d, 9)}_summary.json").read_text())["all954"]
    golden_summary["distance"] = d
    # Above 11 the comparison is the all-distance prediction only. No
    # certificate at the requested distance is implied by this byte check.
    engines = (["reference"] if d <= 11 else []) + (["frontier"] if d <= 32767 else []) + ["chain"]
    result = {"distance": d, "mode": mode, "threads": threads, "comparison_sha256": digest(expected),
              "comparison": "certified" if d <= 11 else "d9_prediction",
              "n_schedules": golden_summary["n_schedules"], "n_valid": golden_summary["n_valid"],
              "metrics": {}, **{name: [] for name in engines}}

    def run(name, serial):
        kdp = d == 11 and name == "reference"
        binary = "kdp11" if kdp else ("twoflag" if name == "reference" else "fast_sweep")
        out = folder / f"{name}{serial}.out"
        cells = folder / f"{name}{serial}.counts"
        args = [folder / binary]
        if name == "chain":
            args += ["--chain"]
        if mode == "text":
            args += ["--sweep" if kdp else "--text", "--out", out]
        if mode == "csv":
            args += ["--out", out, "--counts", cells]
        args += ["--threads", str(threads), "--distance", str(d)]
        start = time.perf_counter_ns()
        proc = subprocess.run(args, cwd=folder, check=True, capture_output=True)
        elapsed = (time.perf_counter_ns() - start) / 1e9
        info = json.loads(proc.stderr.splitlines()[-1] if kdp else proc.stdout)
        require(info["threads"] == threads, "thread count")
        for field in (("distance", "n_schedules", "n_valid") if kdp else FIELDS):
            require(info[field] == golden_summary[field], f"{name} failed at d={d}, field {field}")
        if name != "reference":
            require(info["engine"] == name and info["lower_bound"] == d, f"{name} lower bound")
        if mode == "csv":
            require(out.read_bytes() == valid and cells.read_bytes() == counts, "CSV byte mismatch")
            result["csv_sha256"] = digest(valid)
            result["counts_sha256"] = digest(counts)
            cells.unlink()
        if mode == "text":
            require(out.read_bytes() == expected, "certified list byte mismatch")
        if mode != "count":
            out.unlink()
        sample = {"wall_s": elapsed}
        if not kdp:
            sample["internal_s"] = info["time_total_s"]
        if name != "reference":
            metrics = {k: info[k] for k in ("lower_bound", "bound_method", "requirement_classes",
                       "frontier_bits", "peak_nodes", "peak_subproblems", "dp_ops", "chain_cases", "chain_states")}
            require(result["metrics"].setdefault(name, metrics) == metrics, "nondeterministic metrics")
            sample["model_s"] = info["time_model_s"]
        result[name].append(sample)
        print(f"d={d} {mode} {name} #{serial} {elapsed:.6f}s OK", flush=True)

    # Interleave and reverse successive groups. Spread the slower reference
    # runs throughout the sample, including the first and last group.
    ref_indices = {round(i*(fast_runs-1)/max(1, runs-1)) for i in range(runs)}
    for serial in range(fast_runs):
        for name in (engines if serial % 2 == 0 else reversed(engines)):
            if name != "reference" or serial in ref_indices:
                run(name, serial)
    for key in (["wall_s"] if d == 11 else ["wall_s", "internal_s"]):
        values = {n: median(x[key] for x in result[n]) for n in engines}
        if "reference" in values:
            for n in ("frontier", "chain"):
                values["speedup_" + n] = values["reference"] / values[n]
        result["median_" + key] = values
    print("median wall", result["median_wall_s"], flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--distances", type=int, nargs="+", default=[5, 7, 9])
    parser.add_argument("--threads", type=int, default=1)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--fast-runs", type=int, help="samples per fast engine (defaults to --runs)")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    if args.fast_runs is None:
        args.fast_runs = args.runs
    require(all(5 <= d < 2**31 and d % 2 for d in args.distances), "expected odd 5 <= d < 2**31")
    require(args.fast_runs >= args.runs, "fast run count must be at least the reference run count")
    require(min(args.threads, args.runs) >= 1, "positive thread and run counts required")
    require(not args.out.exists(), "output already exists")
    cxx = os.environ.get("CXX", "g++")
    cpu = platform.processor()
    if Path("/proc/cpuinfo").exists():
        cpu = next((s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                    if s.startswith("model name")), cpu)
    result = {"host": platform.node(), "cpu": cpu, "job": os.environ.get("SLURM_JOB_ID"),
              "compiler": subprocess.check_output([cxx, "--version"], text=True).splitlines()[0],
              "flags": FLAGS, "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
              "sources": {}, "runs": args.runs, "fast_runs": args.fast_runs, "cases": []}
    for src in (*sorted(CPP.glob("*.hpp")), Path(__file__)):
        result["sources"][src.name] = digest(src.read_bytes())
    with tempfile.TemporaryDirectory(prefix="sweep-") as tmp:
        folder = Path(tmp)
        for stem in ["twoflag", "fast_sweep"] + (["kdp11"] if 11 in args.distances else []):
            src = CPP / (stem + ".cpp")
            result["sources"][src.name] = digest(src.read_bytes())
            if stem != "twoflag" or any(d < 11 for d in args.distances):
                subprocess.run([cxx, *FLAGS, src, "-o", folder / stem], check=True)
        print(result, flush=True)
        for d in args.distances:
            # kdp11 always emits a list and has no count-only mode.
            for mode in (["text"] if d == 11 else ["csv"] if d > 11 else ["csv", "count"]):
                case = measure(folder, d, args.threads, mode, args.runs, args.fast_runs)
                result["cases"].append(case)
                args.out.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
