"""Run every machine check in proof/checks and write proof/results/checks_summary.json.

Each lemma, proposition and theorem of report/proof/proof.tex names one
script in proof/checks.  Every script prints one PASS/FAIL line per
sub-check, a line ``RESULT <name> PASS|FAIL`` and a line ``JSON {...}``;
this driver runs the scripts as separate processes (in parallel, each with
a timeout, so no process outlives the driver), collects the JSON lines and
writes the summary.  common.py and stimlib.py are shared modules, not checks.

Usage:
    .venv/bin/python proof/run_all.py [--jobs 6] [--timeout 900] [name ...]
"""
from __future__ import annotations

import argparse
import json
import platform
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHECKS = HERE / "checks"
RESULTS = HERE / "results"
HELPERS = {"common", "stimlib"}          # shared modules, not checks


def run_one(script: Path, timeout: float) -> dict:
    t0 = time.time()
    try:
        proc = subprocess.run([sys.executable, "-u", script.name], cwd=CHECKS, capture_output=True, text=True,
                              timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"name": script.stem, "pass": False, "error": f"timeout after {timeout} s",
                "elapsed_s": round(time.time() - t0, 2)}
    rec = None
    for line in proc.stdout.splitlines():
        if line.startswith("JSON "):
            rec = json.loads(line[5:])
    if rec is None:
        return {"name": script.stem, "pass": False, "returncode": proc.returncode,
                "error": (proc.stderr or proc.stdout)[-2000:], "elapsed_s": round(time.time() - t0, 2)}
    rec["returncode"] = proc.returncode
    rec["pass"] = bool(rec.get("pass")) and proc.returncode == 0
    rec["wall_s"] = round(time.time() - t0, 2)
    return rec


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*", help="run only these checks (script stems)")
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--timeout", type=float, default=900.0, help="per-script timeout in seconds")
    args = ap.parse_args()
    scripts = sorted(p for p in CHECKS.glob("*.py") if p.stem not in HELPERS)
    if args.names:
        scripts = [p for p in scripts if p.stem in set(args.names)]
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as ex:
        results = list(ex.map(lambda p: run_one(p, args.timeout), scripts))
    for r in results:
        status = "PASS" if r["pass"] else "FAIL"
        extra = f"{r.get('n_checks', 0):3d} sub-checks" if "n_checks" in r else r.get("error", "")[:80]
        print(f"{status}  {r['name']:<20s} {extra}  ({r.get('wall_s', r.get('elapsed_s', 0))} s)", flush=True)
    summary = {
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "n_scripts": len(results),
        "n_pass": sum(r["pass"] for r in results),
        "n_subchecks": sum(r.get("n_checks", 0) for r in results),
        "all_pass": all(r["pass"] for r in results),
        "wall_s": round(time.time() - t0, 2),
        "checks": {r["name"]: r for r in results},
    }
    RESULTS.mkdir(parents=True, exist_ok=True)
    out = RESULTS / "checks_summary.json"
    if args.names and out.exists():          # partial run: merge into the existing summary
        old = json.loads(out.read_text())
        old["checks"].update(summary["checks"])
        merged = old["checks"]
        summary.update(n_scripts=len(merged), n_pass=sum(r["pass"] for r in merged.values()),
                       n_subchecks=sum(r.get("n_checks", 0) for r in merged.values()),
                       all_pass=all(r["pass"] for r in merged.values()), checks=merged)
    out.write_text(json.dumps(summary, indent=1, default=str) + "\n")
    print(f"{summary['n_pass']}/{summary['n_scripts']} scripts pass, {summary['n_subchecks']} sub-checks; "
          f"wrote {out.relative_to(HERE.parent)}")
    return 0 if summary["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
