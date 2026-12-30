"""Measure peak resident memory of fresh single-thread compact count processes."""

import argparse
import json
import os
import platform
import subprocess
import sys
import tempfile
from pathlib import Path
from statistics import median

from benchmark import CPP, FLAGS, ROOT, digest, golden, require

DISTANCES = (5, 7, 9, 101, 4001, 1000000001, 2147483647)


def sample(binary, d):
    # wait4 accounts for this one process. RUSAGE_CHILDREN would include
    # the compiler and the peak of every earlier trial in the parent.
    cmd = [str(binary), "--distance", str(d), "--threads", "1"]
    with tempfile.TemporaryFile() as output:
        actions = [(os.POSIX_SPAWN_DUP2, output.fileno(), 1)]
        pid = os.posix_spawn(cmd[0], cmd, os.environ, file_actions=actions)
        _, status, usage = os.wait4(pid, 0)
        require(status == 0, (cmd, status))
        output.seek(0)
        info = json.load(output)
    require(info["distance"] == info["lower_bound"] == d and info["threads"] == 1, d)
    require(info["engine"] == "compact" and info["n_schedules"] == 954 * 40320, d)
    require(info["switch_sets"] == 21 and info["safe_masks"] == 33, d)
    rss_bytes = usage.ru_maxrss * (1 if sys.platform == "darwin" else 1024)
    require(rss_bytes > 0, "peak RSS unavailable")
    return info["n_valid"], rss_bytes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=16)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    require(sys.platform in {"darwin", "linux"}, "RSS units supported on macOS and Linux")
    require(args.runs > 0 and not args.out.exists(), "use positive runs and a fresh path")
    cxx = os.environ.get("CXX", "clang++" if sys.platform == "darwin" else "g++")
    sources = [CPP / f"{name}.cpp" for name in ("twoflag", "fast_sweep", "compact_sweep")]
    sources.extend([*sorted(CPP.glob("*.hpp")), Path(__file__), Path(__file__).with_name("benchmark.py")])
    report = {
        "system": platform.system(), "arch": platform.machine(), "job": os.environ.get("SLURM_JOB_ID"),
        "compiler": subprocess.check_output([cxx, "--version"], text=True).splitlines()[0],
        "flags": FLAGS, "runs": args.runs, "threads": 1, "mode": "count",
        "sources": {s.name: digest(s.read_bytes()) for s in sources}, "cases": [],
    }
    counts = {d: golden(d)[2].count(b"\n") for d in (5, 7, 9)}
    samples = {d: [] for d in DISTANCES}
    with tempfile.TemporaryDirectory() as tmp:
        binary = Path(tmp) / "compact_sweep"
        subprocess.run([cxx, *FLAGS, CPP / "compact_sweep.cpp", "-o", binary], cwd=ROOT, check=True)
        for run in range(args.runs):
            for d in (DISTANCES[::-1] if run % 2 else DISTANCES):
                n, peak = sample(binary, d)
                require(n == counts[min(d, 9)], (d, n))
                samples[d].append(peak)
    for d, peaks in samples.items():
        report["cases"].append({"distance": d, "n_valid": counts[min(d, 9)],
                                "peak_rss_bytes": peaks, "median_bytes": median(peaks)})
        print(d, min(peaks), median(peaks), max(peaks), "bytes")
    with args.out.open("x") as output:
        json.dump(report, output, indent=1)
        output.write("\n")


if __name__ == "__main__":
    main()
