"""Run the machine checks of proof/checks and write a summary of their sub-checks.

Every statement of report/proof that has a machine check names one script in
proof/checks (proof/INDEX.md lists them).  The statements about the two exact
methods of the checker (Section "The two exact methods for a valid claim" of 06_computation.tex)
have no script here: ``certcheck --self-test`` and certify/tests test them.
A script prints one PASS/FAIL line
per sub-check, a line ``RESULT <name> PASS|FAIL`` and a line ``JSON {...}``.
This driver runs the scripts as separate processes, several at a time and
each with a timeout (so no process outlives the driver), collects the JSON
lines and writes the summary, by default proof/results/checks_summary.json.

Usage:
    .venv/bin/python proof/run_all.py [--threads 6] [--timeout 900] [--out FILE] [name ...]

With script names only those checks run, and their records replace the
records of the same name in an existing summary file.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

PROOF = Path(__file__).resolve().parent
CHECKS = PROOF / "checks"
DEFAULT_SUMMARY = PROOF / "results" / "checks_summary.json"
HELPER_MODULES = {"common", "stimlib"}      # imported by the checks, not checks themselves
DEFAULT_THREADS = 6
DEFAULT_TIMEOUT_S = 900.0
ERROR_TAIL_CHARS = 2000                     # how much output of a crashed script is kept in the summary


def check_names() -> list[str]:
    """The names of all check scripts, sorted."""
    return sorted(path.stem for path in CHECKS.glob("*.py") if path.stem not in HELPER_MODULES)


def run_check(name: str, timeout: float) -> dict:
    """Run one script and return its record: the JSON line it printed, plus the
    exit status and wall time; an error record if it crashed or timed out."""
    started = time.time()

    def elapsed() -> float:
        return round(time.time() - started, 2)

    try:
        process = subprocess.run([sys.executable, "-u", f"{name}.py"], cwd=CHECKS, capture_output=True, text=True,
                                 timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"name": name, "pass": False, "error": f"timeout after {timeout} s", "elapsed_s": elapsed()}
    record = None
    for line in process.stdout.splitlines():
        if line.startswith("JSON "):
            record = json.loads(line.removeprefix("JSON "))
    if record is None:
        return {"name": name, "pass": False, "returncode": process.returncode,
                "error": (process.stderr or process.stdout)[-ERROR_TAIL_CHARS:], "elapsed_s": elapsed()}
    record["returncode"] = process.returncode
    record["pass"] = bool(record.get("pass")) and process.returncode == 0
    record["wall_s"] = elapsed()
    return record


def status_line(record: dict) -> str:
    status = "PASS" if record["pass"] else "FAIL"
    outcome = f"{record['n_checks']:3d} sub-checks" if "n_checks" in record else record.get("error", "")[:80]
    seconds = record.get("wall_s", record.get("elapsed_s", 0))
    return f"{status}  {record['name']:<20s} {outcome}  ({seconds} s)"


def summarize(records: dict[str, dict], wall_s: float) -> dict:
    """The summary document for the given records ({script name: record})."""
    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "n_scripts": len(records),
        "n_pass": sum(record["pass"] for record in records.values()),
        "n_subchecks": sum(record.get("n_checks", 0) for record in records.values()),
        "all_pass": all(record["pass"] for record in records.values()),
        "wall_s": wall_s,
        "checks": records,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("names", nargs="*", metavar="name", help="run only these checks (script names without .py)")
    parser.add_argument("--threads", "--jobs", type=int, dest="threads",
                        default=int(os.environ.get("TWOFLAG_THREADS", DEFAULT_THREADS)),
                        help=f"scripts run at the same time (default: $TWOFLAG_THREADS, else {DEFAULT_THREADS})")
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT_S, help="per-script timeout in seconds")
    parser.add_argument("--out", type=Path, default=DEFAULT_SUMMARY, help="summary file to write")
    args = parser.parse_args()
    unknown = sorted(set(args.names) - set(check_names()))
    if unknown:
        parser.error(f"no such check: {', '.join(unknown)}")
    return args


def main() -> int:
    args = parse_args()
    names = sorted(set(args.names)) if args.names else check_names()
    started = time.time()
    with ThreadPoolExecutor(max_workers=max(1, args.threads)) as pool:
        results = list(pool.map(lambda name: run_check(name, args.timeout), names))
    for record in results:
        print(status_line(record), flush=True)
    records = {record["name"]: record for record in results}
    if args.names and args.out.exists():        # a partial run replaces only its own records
        records = json.loads(args.out.read_text())["checks"] | records
    summary = summarize(records, round(time.time() - started, 2))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(summary, indent=1, default=str) + "\n")
    print(f"{summary['n_pass']}/{summary['n_scripts']} scripts pass, {summary['n_subchecks']} sub-checks; "
          f"wrote {args.out}")
    return 0 if summary["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
