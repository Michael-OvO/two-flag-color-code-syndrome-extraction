"""Compare the 21-test sweep with chain and frontier on one CPU.

Each timing is a new process. Rotate and reverse engine order. Compare every
file outside the timer, including historical orbit metadata when requested.
"""

import argparse
import json
import os
import platform
import subprocess
import tempfile
import time
from pathlib import Path
from statistics import median

from benchmark import CPP, FIELDS, FLAGS, RESULTS, ROOT, digest, golden, require

HERE = Path(__file__).resolve().parent
DISTANCES = (5, 7, 9, 11, 101, 1000000001)
MODES = ("count", "list", "both")


def engines(d):
    return ("frontier", "chain", "compact") if d <= 32767 else ("chain", "compact")


def measure(folder, d, mode, runs, lists):
    valid, counts, certified = lists
    summary = json.loads((RESULTS / f"d{min(d, 9)}_summary.json").read_text())["all954"]
    summary["distance"] = d
    names = engines(d)
    samples = {name: [] for name in names}
    row = {"distance": d, "mode": mode, "n_valid": summary["n_valid"],
           "comparison": "certified" if d <= 11 else "d9_prediction",
           "stream_sha256": digest(certified), "samples": samples}
    if mode != "count":
        row["valid_sha256"] = digest(valid)
    if mode == "both":
        row["counts_sha256"] = digest(counts)

    def run(name, measured):
        out, metadata = folder / "valid.csv", folder / "counts.csv"
        cmd = [folder / ("compact_sweep" if name == "compact" else "fast_sweep"),
               "--distance", str(d), "--threads", "1"]
        if name == "chain":
            cmd += ["--chain"]
        if mode != "count":
            cmd += ["--out", out]
        if mode == "both":
            cmd += ["--counts", metadata]
        start = time.perf_counter_ns()
        result = subprocess.run(cmd, cwd=folder, check=True, capture_output=True)
        elapsed = (time.perf_counter_ns() - start) / 1e9
        info = json.loads(result.stdout)
        require(info["threads"] == 1 and info["engine"] == name and info["lower_bound"] == d, name)
        for field in FIELDS:
            if name == "compact" and mode != "both" and field in FIELDS[-4:]:
                continue
            require(info[field] == summary[field], (name, d, field))
        if name == "compact":
            require(info["switch_sets"] == 21 and info["safe_masks"] == 33, "graph")
        if mode != "count":
            require(out.read_bytes() == valid, (name, d, "valid bytes"))
            out.unlink()
        if mode == "both":
            require(metadata.read_bytes() == counts, (name, d, "metadata bytes"))
            metadata.unlink()
        if measured:
            samples[name].append([elapsed, info["time_total_s"], info["time_check_s"]])

    for name in names:
        run(name, False)
    for i in range(runs):
        k = (i // 2) % len(names)
        order = names[k:] + names[:k]
        for name in (order[::-1] if i % 2 else order):
            run(name, True)
    row["median"] = {n: list(map(median, zip(*s, strict=True))) for n, s in samples.items()}
    print(f"d={d} {mode}", " ".join(f"{n} wall {wall*1e3:.5g} ms total {total*1e6:.5g} us"
                                    for n, (wall, total, _) in row["median"].items()), flush=True)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=24)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    require(args.runs > 0 and args.runs % 12 == 0, "use complete balanced cycles of 12 runs")
    require(not args.out.exists(), "choose a fresh output file")
    cxx = os.environ.get("CXX", "g++")
    cpu = platform.processor()
    if Path("/proc/cpuinfo").exists():
        cpu = next((s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                    if s.startswith("model name")), cpu)
    sources = [CPP / f"{name}.cpp" for name in ("twoflag", "fast_sweep", "compact_sweep")]
    sources.extend([*sorted(CPP.glob("*.hpp")), Path(__file__), HERE / "benchmark.py", HERE / "audit_compact.cpp"])
    report = {
        "host": platform.node(), "cpu": cpu, "job": os.environ.get("SLURM_JOB_ID"),
        "compiler": subprocess.check_output([cxx, "--version"], text=True).splitlines()[0],
        "flags": FLAGS, "runs": args.runs, "threads": 1,
        "fields": ["wall_s", "internal_s", "check_s"],
        "sources": {src.name: digest(src.read_bytes()) for src in sources}, "cases": [],
    }
    with tempfile.TemporaryDirectory(prefix="compact-") as tmp:
        folder = Path(tmp)
        for stem in ("fast_sweep", "compact_sweep", "audit_compact"):
            src = (HERE if stem == "audit_compact" else CPP) / f"{stem}.cpp"
            subprocess.run([cxx, *FLAGS, "-I", CPP, src, "-o", folder / stem], cwd=ROOT, check=True)
        subprocess.run([folder / "audit_compact", "--full"], cwd=folder, check=True)
        for d in DISTANCES:
            lists = golden(d)
            for mode in MODES:
                report["cases"].append(measure(folder, d, mode, args.runs, lists))
    args.out.write_text(json.dumps(report, indent=1) + "\n")


if __name__ == "__main__":
    main()
