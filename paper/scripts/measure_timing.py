"""Times of the searches at d = 9 on ONE machine and ONE thread (article, Sec. IV A and IV E).

The speed factors of the article compare programs, so all times must come from the same machine.  The recorded
times of the certificate (a cluster node, 16 threads) and of the sweep (a laptop, 18 threads) must not be divided
by each other.  This script measures, one after the other, each on one thread:

- the search over all 38,465,280 schedules at d = 5, 7, 9 (twoflag C++ core);
- the meet-in-the-middle search and the block method of certcheck, for valid schedules drawn at random;
- tropidist (Cheng, Guo, Pan) for random schedules (experiments/tropidist/timing.py), once for its compiled kernel
  alone and once with the steps in Python (building the input, and the planning step of tropidist).

Each time is the median of three runs.  Writes search_timing.json next to this file; make_values.py reads it.

    TROPIDIST=/path/to/tropidist python paper/scripts/measure_timing.py        # about three minutes
"""
from __future__ import annotations

import gzip
import json
import os
import platform
import random
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from twoflag import cppcore  # noqa: E402

D = 9
RUNS = 3
CERTCHECK = ROOT / "certify/build/certcheck"


def cpu_name() -> str:
    if sys.platform == "darwin":
        return subprocess.check_output(["sysctl", "-n", "machdep.cpu.brand_string"], text=True).strip()
    return platform.processor()


def certcheck_seconds(lines: list[str], method: str) -> float:
    """Wall-clock seconds per schedule for a list of valid schedules, without the start-up of the program."""
    with tempfile.TemporaryDirectory() as folder:
        def run(part: list[str]) -> float:
            path = Path(folder) / "list.txt"
            path.write_text("".join(line + "\n" for line in part))
            start = time.perf_counter()
            subprocess.run([CERTCHECK, "--distance", str(D), "--threads", "1", "--method", method,
                            "--check-list", path], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return time.perf_counter() - start
        return (run(lines) - run(lines[:1])) / (len(lines) - 1)


def main() -> None:
    assert "TROPIDIST" in os.environ, "set TROPIDIST to a checkout of github.com/Fanerst/tropidist (commit 6dfdc65)"
    version = subprocess.check_output([CERTCHECK, "--version"], text=True).strip()
    with gzip.open(ROOT / f"certify/results/d{D}_valid.txt.gz", "rt") as handle:
        valid = handle.read().split("\n")[:-1]
    sample = random.Random(20261230).sample(valid, 1000)
    result = {"distance": D, "cpu": cpu_name(), "checker": version, "threads": 1, "runs": RUNS,
              "date": time.strftime("%Y-%m-%d"), "load_average_at_start": round(os.getloadavg()[0], 1)}

    def record(key: str, values: list[float], digits: int) -> None:
        result[key] = round(statistics.median(values), digits)
        result[key + "_all"] = [round(v, digits) for v in values]
        print(key, result[key + "_all"], flush=True)

    for d in (5, 7, D):
        sweeps = [cppcore.sweep(d, "all", 1, None, None, engine="reference") for _ in range(RUNS)]
        assert all(s["threads"] == 1 and s["n_schedules"] == 38465280 for s in sweeps)
        record(f"sweep_d{d}_s", [s["time_total_s"] for s in sweeps], 1)
    assert all(s["n_valid"] == len(valid) for s in sweeps)
    record("mitm_per_valid_schedule_s", [certcheck_seconds(sample[:60], "mitm") for _ in range(RUNS)], 3)
    record("block_per_valid_schedule_ms", [1e3 * certcheck_seconds(sample, "block") for _ in range(RUNS)], 2)
    folder = ROOT / "experiments/tropidist"
    log = folder / "logs/timing.json"
    recorded, times = log.read_text(), []
    for _ in range(RUNS):
        subprocess.run([sys.executable, "timing.py"], cwd=folder, check=True, stdout=subprocess.DEVNULL)
        times.append(json.loads(log.read_text()))
    log.write_text(recorded)
    record("tropidist_kernel_ms", [t["kernel_ms"] for t in times], 3)
    record("tropidist_total_ms", [t["total_ms"] for t in times], 3)
    (Path(__file__).with_name("search_timing.json")).write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
