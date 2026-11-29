"""Run the computer-assisted certification of the two-flag schedule counts.

This driver does NOT import the ``twoflag`` package.  It compiles two programs
and connects them with a pipe:

* the *witness generator*, ``twoflag/cpp/twoflag.cpp --witness-stream``, which
  claims for every schedule (placement, pi) of the 954 x 8! space either ``V``
  (valid: no bad set of fewer than d faults) or ``W <faults>`` (an explicit bad
  set of fewer than d faults);
* the *independent checker* ``certify/certcheck.cpp``, which verifies every
  witness by XOR of its own fault columns, re-proves every ``V`` claim by its
  own exhaustive meet-in-the-middle search, and checks that each schedule of
  the space occurs exactly once.

Only certcheck has to be trusted (see certify/README.md); the generator may be
wrong in any way without producing a false certificate.

Stages (each one is a separate command so that no command runs for long):

    python -m certify.run_certification build
    python -m certify.run_certification stream --distance 5        # also 7, 9
    python -m certify.run_certification exhaustive --distance 9 --shard 0 --nshards 3
    python -m certify.run_certification minimum --distance 7       # optional extra
    python -m certify.run_certification gap --distance 9           # exact w* = d-1 on V_{d-2} minus V_d
    python -m certify.run_certification summarize

``stream`` re-proves the valid schedules inline for d = 5, 7; for d = 9 it
defers them to the ``exhaustive`` shards (about 0.4 core-seconds each).
``summarize`` writes ``certify/results/certificate_summary.json``.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import os
import platform
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BUILD = HERE / "build"
RESULTS = HERE / "results"
SHARDS = RESULTS / "shards"
CERTCHECK_SRC = HERE / "certcheck.cpp"
GENERATOR_SRC = ROOT / "twoflag" / "cpp" / "twoflag.cpp"
CERTCHECK_BIN = BUILD / "certcheck"
GENERATOR_BIN = BUILD / "twoflag_witness"
TWOFLAG_RESULTS = ROOT / "twoflag" / "results"
SPACE = 954 * 40320
DISTANCES = (5, 7, 9)
DEFERRED = {9}  # distances whose valid schedules are re-proved in shards
STAGE_TIMEOUT_S = 25 * 60


# --------------------------------------------------------------------- helpers
def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def compiler() -> str:
    return os.environ.get("CXX", "clang++")


def compiler_version() -> str:
    out = subprocess.run([compiler(), "--version"], capture_output=True, text=True, check=True).stdout
    return out.splitlines()[0].strip()


def compile_atomic(source: Path, binary: Path) -> None:
    """Compile ``source`` to ``binary`` via a temporary file and an atomic rename."""
    binary.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=binary.name + ".", dir=binary.parent)
    os.close(fd)
    try:
        subprocess.run([compiler(), "-std=c++20", "-O3", "-o", tmp, str(source)], check=True)
        os.replace(tmp, binary)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def ensure_built() -> None:
    for src, binary in ((CERTCHECK_SRC, CERTCHECK_BIN), (GENERATOR_SRC, GENERATOR_BIN)):
        if not binary.exists() or binary.stat().st_mtime < src.stat().st_mtime:
            compile_atomic(src, binary)


def source_hashes() -> dict:
    """SHA-256 of both C++ sources, recorded with every stage result."""
    return {"certcheck_sha256": sha256_file(CERTCHECK_SRC), "generator_sha256": sha256_file(GENERATOR_SRC)}


def threads_default() -> int:
    return max(1, os.cpu_count() or 1)


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1, sort_keys=False) + "\n")


def placements() -> list[str]:
    """The 954 canonical admissible placements, ASCII-sorted (own enumeration).

    Used only to translate the placement ids of ``twoflag/results`` for the
    consistency comparison; certcheck has its own enumeration.
    """
    out = set()
    for code in range(3 ** 12):
        s = []
        for _ in range(12):
            code, r = divmod(code, 3)
            s.append("12D"[r])
        seq = "".join(s)
        if seq.count("D") != 8 or seq.count("1") != 2 or seq.count("2") != 2:
            continue
        first = next(c for c in seq if c in "12")
        if first != "1":
            continue
        ok = True
        for f in "12":
            a = seq.index(f)
            b = seq.index(f, a + 1)
            ok &= "D" in seq[a:b]
        if ok:
            out.add(seq)
    return sorted(out)


def run_pipeline(producer: list[str], consumer: list[str], timeout: float) -> tuple[str, str, str, int, int]:
    """Run ``producer | consumer``, each in its own process group; kill both on timeout.

    Returns (consumer stdout, consumer stderr, producer stderr, producer rc, consumer rc).
    """
    with tempfile.TemporaryFile() as perr, tempfile.TemporaryFile() as cerr:
        prod = subprocess.Popen(producer, stdout=subprocess.PIPE, stderr=perr, start_new_session=True)
        cons = subprocess.Popen(consumer, stdin=prod.stdout, stdout=subprocess.PIPE, stderr=cerr,
                                start_new_session=True)
        prod.stdout.close()
        try:
            out, _ = cons.communicate(timeout=timeout)
            prod.wait(timeout=60)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            for p in (prod, cons):
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                p.wait()
            raise RuntimeError(f"pipeline exceeded {timeout} s (or was interrupted) and was killed")
        perr.seek(0)
        cerr.seek(0)
        return (out.decode(), cerr.read().decode(), perr.read().decode(), prod.returncode, cons.returncode)


def last_json(text: str) -> dict:
    lines = [ln for ln in text.strip().splitlines() if ln.startswith("{")]
    if not lines:
        raise RuntimeError(f"no JSON in output:\n{text}")
    return json.loads(lines[-1])


def read_valid_list(d: int) -> bytes:
    with gzip.open(RESULTS / f"d{d}_valid.txt.gz", "rb") as f:
        return f.read()


def twoflag_valid_lines(d: int) -> bytes | None:
    """twoflag's own sweep result, as sorted "<placement> <pi>\\n" lines (consistency only)."""
    path = TWOFLAG_RESULTS / f"d{d}_valid.csv.gz"
    if not path.exists():
        return None
    P = placements()
    with gzip.open(path, "rt") as f:
        rows = list(csv.reader(f))[1:]
    return "".join(sorted(f"{P[int(r[0])]} {r[2]}\n" for r in rows)).encode()


# --------------------------------------------------------------------- stages
def stage_build(_args) -> int:
    for src, binary in ((CERTCHECK_SRC, CERTCHECK_BIN), (GENERATOR_SRC, GENERATOR_BIN)):
        compile_atomic(src, binary)
    out = subprocess.run([str(CERTCHECK_BIN), "--self-test"], capture_output=True, text=True)
    print(out.stdout.strip())
    return out.returncode


def stage_stream(args) -> int:
    ensure_built()
    d, threads = args.distance, args.threads
    defer = d in DEFERRED
    with tempfile.TemporaryDirectory() as tmp:
        valid_txt = Path(tmp) / "valid.txt"
        producer = [str(GENERATOR_BIN), "--distance", str(d), "--witness-stream", "--threads", str(threads)]
        consumer = [str(CERTCHECK_BIN), "--distance", str(d), "--threads", str(threads),
                    "--valid-out", str(valid_txt)] + (["--defer-exhaustive"] if defer else [])
        t0 = time.time()
        out, cerr, perr, prc, crc = run_pipeline(producer, consumer, STAGE_TIMEOUT_S)
        wall = time.time() - t0
        check = last_json(out)
        gen = last_json(perr)
        data = valid_txt.read_bytes()
    RESULTS.mkdir(parents=True, exist_ok=True)
    with gzip.GzipFile(RESULTS / f"d{d}_valid.txt.gz", "wb", mtime=0) as f:
        f.write(data)
    ref = twoflag_valid_lines(d)
    rec = {
        "distance": d,
        "wall_time_s": round(wall, 3),
        "generator_rc": prc,
        "certcheck_rc": crc,
        "certcheck": check,
        "generator": gen,
        "valid_list_sha256_hashlib": sha256_bytes(data),
        "valid_list_lines": data.count(b"\n"),
        "matches_twoflag_results": None if ref is None else ref == data,
        "certcheck_stderr": cerr.strip(),
        "sources": source_hashes(),
    }
    write_json(RESULTS / f"d{d}_stream.json", rec)
    print(json.dumps({k: rec[k] for k in ("distance", "wall_time_s", "generator_rc", "certcheck_rc",
                                          "matches_twoflag_results")} | {"ok": check.get("ok")}))
    ok = crc == 0 and prc == 0 and check.get("ok") and rec["valid_list_sha256_hashlib"] == check["valid_list_sha256"]
    return 0 if ok else 1


def shard_slice(lines: list[bytes], shard: int, nshards: int) -> list[bytes]:
    n = len(lines)
    return lines[shard * n // nshards:(shard + 1) * n // nshards]


def stage_exhaustive(args) -> int:
    ensure_built()
    d, threads = args.distance, args.threads
    lines = read_valid_list(d).splitlines(keepends=True)
    part = shard_slice(lines, args.shard, args.nshards)
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "slice.txt"
        src.write_bytes(b"".join(part))
        t0 = time.time()
        proc = subprocess.Popen([str(CERTCHECK_BIN), "--distance", str(d), "--threads", str(threads),
                                 "--check-list", str(src)], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                start_new_session=True)
        try:
            out, err = proc.communicate(timeout=STAGE_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
            raise RuntimeError("exhaustive shard exceeded the time limit and was killed")
        wall = time.time() - t0
    results = out.decode().splitlines()
    expected = [ln.decode().rstrip("\n") for ln in part]
    verdict_ok = len(results) == len(expected) and all(
        r == e + " VALID" for r, e in zip(results, expected))
    bad = [r for r in results if not r.endswith(" VALID")][:20]
    rec = {
        "distance": d, "shard": args.shard, "nshards": args.nshards,
        "n_lines": len(part), "slice_sha256": sha256_bytes(b"".join(part)),
        "n_valid_confirmed": sum(r.endswith(" VALID") for r in results),
        "all_valid": verdict_ok, "not_confirmed": bad, "certcheck_rc": proc.returncode,
        "certcheck": last_json(err.decode()), "wall_time_s": round(wall, 3), "threads": threads,
        "sources": source_hashes(),
    }
    write_json(SHARDS / f"d{d}_shard{args.shard}of{args.nshards}.json", rec)
    print(json.dumps({k: rec[k] for k in ("distance", "shard", "nshards", "n_lines", "n_valid_confirmed",
                                          "all_valid", "wall_time_s")}))
    return 0 if verdict_ok and proc.returncode == 0 else 1


def stage_minimum(args) -> int:
    """Optional: minimum-weight witnesses for every invalid schedule, all verified.

    The witness sizes are then exact minimum bad-set weights according to the
    generator; certcheck verifies each witness, which certifies them as upper
    bounds (the lower bounds rest on the generator's exact DP).
    """
    ensure_built()
    d, threads = args.distance, args.threads
    producer = [str(GENERATOR_BIN), "--distance", str(d), "--witness-stream", "--witness-min",
                "--threads", str(threads)]
    consumer = [str(CERTCHECK_BIN), "--distance", str(d), "--threads", str(threads), "--defer-exhaustive"]
    t0 = time.time()
    out, cerr, perr, prc, crc = run_pipeline(producer, consumer, STAGE_TIMEOUT_S)
    check, gen = last_json(out), last_json(perr)
    rec = {"distance": d, "wall_time_s": round(time.time() - t0, 3), "generator_rc": prc, "certcheck_rc": crc,
           "witnesses_verified": check["witnesses_verified"], "ok": check["ok"],
           "min_weight_histogram_invalid": check["witness_size_histogram"],
           "n_valid": check["valid_claims"], "certcheck": check, "generator": gen, "sources": source_hashes()}
    write_json(RESULTS / f"d{d}_minimum_witnesses.json", rec)
    print(json.dumps({k: rec[k] for k in ("distance", "ok", "witnesses_verified", "min_weight_histogram_invalid",
                                          "wall_time_s")}))
    return 0 if rec["ok"] and crc == 0 and prc == 0 else 1


def stage_gap(args) -> int:
    """Certify w* = d - 1 exactly on the schedules valid at d - 2 but not at d.

    Upper bound: the stream stage already verified a bad set of < d faults for
    each of them.  Lower bound: certcheck --max-weight d-2 must answer VALID
    (no bad set of at most d - 2 faults) on every one.  Both lists come from
    certified valid lists, so nothing here rests on the generator or on Stim.
    """
    ensure_built()
    d, threads = args.distance, args.threads
    if d - 2 not in DISTANCES:
        raise SystemExit("gap needs d - 2 in {5, 7}")
    lo = set(read_valid_list(d - 2).decode().splitlines())
    hi = set(read_valid_list(d).decode().splitlines())
    if not hi <= lo:
        raise RuntimeError(f"V_{d} is not a subset of V_{d - 2}")
    gap = sorted(lo - hi)
    blob = "".join(x + "\n" for x in gap).encode()
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "gap.txt"
        src.write_bytes(blob)
        t0 = time.time()
        proc = subprocess.Popen([str(CERTCHECK_BIN), "--distance", str(d), "--threads", str(threads),
                                 "--check-list", str(src), "--max-weight", str(d - 2)],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        try:
            out, err = proc.communicate(timeout=STAGE_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
            raise RuntimeError("gap stage exceeded the time limit and was killed")
        wall = time.time() - t0
    results = out.decode().splitlines()
    all_valid = len(results) == len(gap) and all(r == g + " VALID" for r, g in zip(results, gap))
    rec = {"distance": d, "max_weight": d - 2, "n_gap": len(gap), "gap_sha256": sha256_bytes(blob),
           "n_lower_bound_confirmed": sum(r.endswith(" VALID") for r in results),
           "all_lower_bounds_hold": all_valid,
           "not_confirmed": [r for r in results if not r.endswith(" VALID")][:20],
           "certcheck_rc": proc.returncode, "certcheck": last_json(err.decode()),
           "wall_time_s": round(wall, 3), "threads": threads, "sources": source_hashes()}
    write_json(RESULTS / f"d{d}_gap_lower_bound.json", rec)
    print(json.dumps({k: rec[k] for k in ("distance", "max_weight", "n_gap", "n_lower_bound_confirmed",
                                          "all_lower_bounds_hold", "wall_time_s")}))
    return 0 if all_valid and proc.returncode == 0 else 1


def distance_record(d: int, current: dict) -> dict:
    st = json.loads((RESULTS / f"d{d}_stream.json").read_text())
    stage_sources = [st.get("sources")]
    c = st["certcheck"]
    data = read_valid_list(d)
    rec = {
        "space": c["space"],
        "valid": c["valid_claims"],
        "invalid": c["space"] - c["valid_claims"],
        "witnesses_verified": c["witnesses_verified"],
        "coverage": {"lines": c["lines"], "missing": c["missing"], "duplicated": c["duplicated"],
                     "malformed_or_bad_lines": c["malformed_or_bad_lines"]},
        "witness_size_histogram": c["witness_size_histogram"],
        "stream_bytes": c["stream_bytes"],
        "stream_sha256": c["stream_sha256"],
        "valid_list_file": f"certify/results/d{d}_valid.txt.gz",
        "valid_list_sha256": c["valid_list_sha256"],
        "valid_list_sha256_matches_hashlib": c["valid_list_sha256"] == sha256_bytes(data),
        "matches_twoflag_results": st["matches_twoflag_results"],
        "timings_s": {"pipeline_wall": st["wall_time_s"], "generator": st["generator"]["time_s"],
                      "certcheck_stream": c["time_stream_s"]},
    }
    if c["exhaustive_deferred"]:
        lines = data.splitlines(keepends=True)
        shards = sorted(SHARDS.glob(f"d{d}_shard*of*.json"))
        recs = [json.loads(p.read_text()) for p in shards]
        stage_sources += [r.get("sources") for r in recs]
        ks = {r["nshards"] for r in recs}
        if len(ks) != 1:
            raise RuntimeError(f"d={d}: shard files with different nshards: {sorted(ks)}")
        K = ks.pop()
        by_index = {r["shard"]: r for r in recs}
        complete = sorted(by_index) == list(range(K)) and all(
            by_index[i]["slice_sha256"] == sha256_bytes(b"".join(shard_slice(lines, i, K))) for i in range(K))
        n_ok = sum(r["n_valid_confirmed"] for r in recs if r["all_valid"])
        rec["valid_exhaustively_verified"] = n_ok if complete else 0
        rec["exhaustive"] = {"mode": "sharded", "nshards": K, "shards_complete_and_match_list": complete,
                             "shard_wall_times_s": [by_index[i]["wall_time_s"] for i in sorted(by_index)],
                             "threads": sorted({r["threads"] for r in recs})}
        rec["timings_s"]["exhaustive_total_wall"] = round(sum(r["wall_time_s"] for r in recs), 3)
    else:
        rec["valid_exhaustively_verified"] = c["valid_exhaustively_verified"]
        rec["exhaustive"] = {"mode": "inline", "max_distinct_nonzero_columns": c["max_distinct_nonzero_columns"]}
        rec["timings_s"]["exhaustive_total_wall"] = c["time_exhaustive_s"]
    # every stage must have run on the current sources (certcheck is the trusted one)
    rec["stages_ran_on_current_sources"] = all(x == current for x in stage_sources)
    rec["certified"] = bool(
        rec["stages_ran_on_current_sources"]
        and c["ok"] and st["certcheck_rc"] == 0 and rec["valid_list_sha256_matches_hashlib"]
        and rec["coverage"]["missing"] == 0 and rec["coverage"]["duplicated"] == 0
        and rec["coverage"]["malformed_or_bad_lines"] == 0 and rec["coverage"]["lines"] == SPACE
        and rec["witnesses_verified"] + rec["valid"] == SPACE
        and rec["valid_exhaustively_verified"] == rec["valid"])
    mpath = RESULTS / f"d{d}_minimum_witnesses.json"
    if mpath.exists():
        m = json.loads(mpath.read_text())
        rec["supplementary_minimum_witnesses"] = {
            "ok": m["ok"], "ran_on_current_sources": m.get("sources") == current, "witnesses_verified": m["witnesses_verified"],
            "min_weight_histogram_invalid": m["min_weight_histogram_invalid"], "wall_time_s": m["wall_time_s"]}
    gpath = RESULTS / f"d{d}_gap_lower_bound.json"
    if gpath.exists():
        g = json.loads(gpath.read_text())
        rec["gap_exact_weight"] = {
            "statement": f"every schedule valid at d={d - 2} but not at d={d} has minimum bad-set weight exactly {d - 1}",
            "n": g["n_gap"], "lower_bound_confirmed": g["n_lower_bound_confirmed"],
            "ran_on_current_sources": g.get("sources") == current,
            "certified": bool(g["all_lower_bounds_hold"] and g["certcheck_rc"] == 0
                              and g.get("sources") == current and rec["certified"]),
            "wall_time_s": g["wall_time_s"]}
    return rec


def stage_summarize(_args) -> int:
    ensure_built()
    version = subprocess.run([str(CERTCHECK_BIN), "--version"], capture_output=True, text=True).stdout.strip()
    selftest = subprocess.run([str(CERTCHECK_BIN), "--self-test"], capture_output=True, text=True)
    # Source files only: the run itself rewrites certify/results and twoflag/results.
    status = git("status", "--porcelain", "--", "certify", "twoflag",
                 ":(exclude)certify/results", ":(exclude)twoflag/results")
    current = source_hashes()
    dists = {str(d): distance_record(d, current) for d in DISTANCES}
    summary = {
        "statement": ("For each d in {5, 7, 9}, the schedules (placement, pi) of the 954 x 8! two-flag space "
                      "that admit no bad fault set of fewer than d faults in the one-round column model are "
                      "exactly the listed valid sets; every other schedule has a verified explicit bad set."),
        "certified": all(r["certified"] for r in dists.values()),
        "counts": {d: r["valid"] for d, r in dists.items()},
        "distances": dists,
        "tools": {
            "certcheck": {"version": version, "source": "certify/certcheck.cpp",
                          "source_sha256": sha256_file(CERTCHECK_SRC), "self_test_ok": selftest.returncode == 0},
            "witness_generator": {"source": "twoflag/cpp/twoflag.cpp", "mode": "--witness-stream",
                                  "source_sha256": sha256_file(GENERATOR_SRC), "trusted": False},
            "compiler": compiler_version(), "compile_flags": "-std=c++20 -O3",
            "python": platform.python_version(),
        },
        "git": {"head": git("rev-parse", "HEAD"), "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
                "uncommitted_source_changes": bool(status)},
        "machine": {"platform": platform.platform(), "machine": platform.machine(), "cpus": os.cpu_count()},
        "generated": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }
    write_json(RESULTS / "certificate_summary.json", summary)
    print(json.dumps({"certified": summary["certified"], "counts": summary["counts"]}))
    return 0 if summary["certified"] else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m certify.run_certification", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="stage", required=True)
    sub.add_parser("build").set_defaults(fn=stage_build)
    p = sub.add_parser("gap")
    p.add_argument("--distance", type=int, choices=(7, 9), required=True)
    p.add_argument("--threads", type=int, default=threads_default())
    p.set_defaults(fn=stage_gap)
    for name, fn in (("stream", stage_stream), ("minimum", stage_minimum)):
        p = sub.add_parser(name)
        p.add_argument("--distance", type=int, choices=DISTANCES, required=True)
        p.add_argument("--threads", type=int, default=threads_default())
        p.set_defaults(fn=fn)
    p = sub.add_parser("exhaustive")
    p.add_argument("--distance", type=int, choices=DISTANCES, required=True)
    p.add_argument("--shard", type=int, required=True)
    p.add_argument("--nshards", type=int, required=True)
    p.add_argument("--threads", type=int, default=threads_default())
    p.set_defaults(fn=stage_exhaustive)
    sub.add_parser("summarize").set_defaults(fn=stage_summarize)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
