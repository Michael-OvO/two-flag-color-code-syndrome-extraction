"""Copy the few numbers that the figures need from the (non-durable) scratch directory of the baseline comparison.

    python collect_scratch_data.py [SCRATCH/compare_baseline]

Writes ``paper/figures/data/baseline_comparison.json`` with the provenance of
every number (source file, SHA-256 of the source file at the time of copying).
The figure scripts read only the JSON file, so the figures can be regenerated
after the scratch directory is gone.  Without the scratch directory the script
leaves the existing JSON file untouched.

What the numbers are (scratch ``compare_baseline/REPORT.md``, 2026-11-29):
single-thread wall time per schedule of six tools on lists of schedules that
are valid at d (worst case: no early exit), measured on a loaded shared
machine (noise of a few tens of percent); and the number of verdict
disagreements between the tools on the sampled schedules.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

import pubstyle as ps

DEFAULT = Path("/private/tmp/claude-501/-Users-michael--claude-spares-spare-lFDNxC/"
               "77eb55f4-ba99-49a6-bd34-777660ee8e1b/scratchpad/compare_baseline")
TARGET = ps.DATADIR / "baseline_comparison.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    scratch = Path(argv[0]) if argv else DEFAULT
    out = scratch / "out"
    if not (out / "time_big.json").exists():
        print(f"collect_scratch_data: {scratch} not found; keeping {TARGET.name} as it is")
        return 0 if TARGET.exists() else 1
    used = {}

    def read(name: str) -> str:
        path = out / name
        used[f"compare_baseline/out/{name}"] = sha256(path)
        return path.read_text()

    time_big = json.loads(read("time_big.json"))
    compare = json.loads(read("compare.json"))
    timing: dict[str, dict] = {}
    for d in (5, 7):
        entry = time_big[f"d{d}_valid"]
        n = entry["n"]
        log = read(f"big_unmod_d{d}_valid.log")
        elapsed_ms = int(re.search(r"elapsed: (\d+) ms", log).group(1))
        rows = int(re.search(r"scanned rows: ([\d,]+)", log).group(1).replace(",", ""))
        assert rows == n
        spark_rows = [line.split() for line in read(f"balint_spark_d{d}.txt").splitlines() if line.strip()]
        spark_valid = [float(t) for _, value, t in spark_rows if int(value) >= d]
        timing[str(d)] = {
            "n_schedules_in_list": n,
            "seconds_per_valid_schedule": {
                "spark_logical (parent paper's search) on the two-flag effective matrix": {
                    "value": sum(spark_valid) / len(spark_valid), "n": len(spark_valid),
                    "source": f"out/balint_spark_d{d}.txt, mean search time over the rows with value >= d"},
                "legacy checker, effective matrix + rewritten search": {
                    "value": entry["legacy_classic_dplus1_s"], "n": n, "source": "out/time_big.json"},
                "legacy checker, packed-bit meet-in-the-middle (unmodified binary)": {
                    "value": elapsed_ms / 1000 / rows, "n": rows,
                    "source": f"out/big_unmod_d{d}_valid.log, elapsed / rows"},
                "certcheck (earlier binary, plain search)": {  # certcheck 1.1 according to docs/baseline_comparison.md
                    "value": entry["certcheck_ref"]["per_schedule_s"], "n": n, "source": "out/time_big.json"},
                "block-method prototype (blockcheck)": {
                    "value": entry["blockcheck"]["per_schedule_s"], "n": n, "source": "out/time_big.json"},
                "algebraic prototype (algcheck)": {
                    "value": entry["algcheck"]["per_schedule_s"], "n": n, "source": "out/time_big.json"},
            },
        }
    agreement = {}
    for d in (5, 7):
        entry = compare[f"d{d}"]
        big = [time_big[f"d{d}_{kind}"] for kind in ("valid", "random")]
        agreement[str(d)] = {
            "sample_n": entry["n"],
            "verdict_mismatches_sample": {key: value["verdict_mismatches"] for key, value in entry.items()
                                          if isinstance(value, dict) and "verdict_mismatches" in value},
            "minW_mismatch_algcheck_vs_certcheck_ref": entry["minW_mismatch_algcheck_vs_certcheck_ref"],
            "minW_mismatch_blockcheck_vs_certcheck_ref": entry["minW_mismatch_blockcheck_vs_certcheck_ref"],
            "big_lists_n": sum(b["n"] for b in big),
            "big_lists_verdict_mismatches_vs_legacy_bit": sum(
                b[tool]["verdict_mismatch_vs_legacy_bit"] for b in big for tool in ("certcheck_ref", "algcheck", "blockcheck")),
        }
    report = scratch / "REPORT.md"
    used["compare_baseline/REPORT.md"] = sha256(report)
    data = {
        "what": "baseline comparison: single-thread seconds per schedule valid at d, and verdict agreement on samples",
        "caveats": [
            "timings on a loaded shared 18-core arm64 laptop (load average 9-14), noise of a few tens of percent",
            "the fast tools timed are prototypes and an earlier checker binary, not certify/certcheck.cpp 2.0",
            "samples inside the legacy 714 x 8! space; agreement is on samples, not exhaustive",
            "the per-schedule times of the fast tools at d = 5 are dominated by process start-up",
        ],
        "report_date": "2026-11-29",
        "durable_report": "docs/baseline_comparison.md (same measurements; its Section 6 adds certcheck 2.0)",
        "copied_from": "scratch directory compare_baseline of the working session of 2026-11-29 (not durable)",
        "sha256_of_sources": used,
        "timing": timing,
        "agreement": agreement,
        "total_schedules_compared": {"5": 4500, "7": 2200, "source": "REPORT.md section 3b"},
    }
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(json.dumps(data, indent=1) + "\n")
    print(f"wrote {TARGET}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
