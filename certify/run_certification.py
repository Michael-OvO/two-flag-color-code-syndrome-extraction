"""Run the computer-assisted certification of the two-flag schedule counts.

This driver does NOT import the ``twoflag`` package.  It compiles two programs
and connects them with a pipe:

* the *witness generator*, ``twoflag/cpp/twoflag.cpp --witness-stream``, which
  claims for every schedule (placement, pi) of the 954 x 8! space either ``V``
  (valid: no bad set of fewer than d faults) or ``W <faults>`` (an explicit bad
  set of fewer than d faults);
* the *independent checker* ``certify/certcheck.cpp``, which verifies every
  witness by XOR of its own fault columns, proves every ``V`` claim itself, and
  checks that each schedule of the space occurs exactly once.

certcheck has two exact methods for a ``V`` claim, and a certificate needs both
on every valid schedule:

* the **block method** (fast; proves the claims inline in the ``stream`` stage);
* the **plain search** (meet-in-the-middle; run by the ``exhaustive`` stage on
  the valid list, in shards where it is slow).

Only certcheck and the bookkeeping of this driver have to be trusted (see
certify/README.md); the generator may be wrong in any way without producing a
false certificate.

Stages (each one is a separate command so that no command runs for long):

    python -m certify.run_certification build
    python -m certify.run_certification stream --distance 5        # also 7, 9
    python -m certify.run_certification exhaustive --distance 5    # also 7
    python -m certify.run_certification exhaustive --distance 9 --shard 0 --nshards 3   # also shards 1, 2
    python -m certify.run_certification minimum --distance 7       # optional extra
    python -m certify.run_certification gap --distance 9           # minimum weight exactly 8 on V_7 minus V_9
    python -m certify.run_certification gap --distance 9 --method mitm   # optional second proof of the same
    python -m certify.run_certification summarize

Every stage except ``build`` takes ``--results-dir DIR`` (default
``certify/results``); the stage files and ``certificate_summary.json`` are read
from and written to that directory.  ``--threads`` defaults to the environment
variable ``TWOFLAG_THREADS`` or, without it, to all cores.
"""
from __future__ import annotations

import argparse
import contextlib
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
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BUILD = HERE / "build"
DEFAULT_RESULTS = HERE / "results"
CERTCHECK_SRC = HERE / "certcheck.cpp"
GENERATOR_SRC = ROOT / "twoflag" / "cpp" / "twoflag.cpp"
CERTCHECK_BIN = BUILD / "certcheck"
GENERATOR_BIN = BUILD / "twoflag_witness"
TWOFLAG_RESULTS = ROOT / "twoflag" / "results"
SPACE = 954 * 40320
DISTANCES = (5, 7, 9)
STAGE_TIMEOUT_S = 25 * 60
MAX_LISTED_FAILURES = 20  # verdict lines quoted in a stage file when a check-list run is not all VALID


@dataclass(frozen=True)
class ResultFiles:
    """Where the stage files of one certification run live."""

    root: Path

    def stream(self, d: int) -> Path:
        return self.root / f"d{d}_stream.json"

    def valid_list(self, d: int) -> Path:
        return self.root / f"d{d}_valid.txt.gz"

    def shard(self, d: int, shard: int, nshards: int) -> Path:
        return self.root / "shards" / f"d{d}_shard{shard}of{nshards}.json"

    def shards(self, d: int) -> list[Path]:
        return sorted((self.root / "shards").glob(f"d{d}_shard*of*.json"))

    def minimum(self, d: int) -> Path:
        return self.root / f"d{d}_minimum_witnesses.json"

    def gap(self, d: int, method: str) -> Path:
        suffix = "" if method == "block" else f"_{method}"
        return self.root / f"d{d}_gap_lower_bound{suffix}.json"

    def summary(self) -> Path:
        return self.root / "certificate_summary.json"

    def display(self, path: Path) -> str:
        """``path`` relative to the repository if it is inside it (as cited in the report)."""
        try:
            return path.resolve().relative_to(ROOT).as_posix()
        except ValueError:
            return str(path)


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


PROGRAMS = ((CERTCHECK_SRC, CERTCHECK_BIN), (GENERATOR_SRC, GENERATOR_BIN))


def ensure_built() -> None:
    for src, binary in PROGRAMS:
        if not binary.exists() or binary.stat().st_mtime < src.stat().st_mtime:
            compile_atomic(src, binary)


def source_hashes() -> dict:
    """SHA-256 of both C++ sources, recorded with every stage result."""
    return {"certcheck_sha256": sha256_file(CERTCHECK_SRC), "generator_sha256": sha256_file(GENERATOR_SRC)}


def threads_default() -> int:
    return int(os.environ.get("TWOFLAG_THREADS") or os.cpu_count() or 1)


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1, sort_keys=False) + "\n")


def read_json(path: Path) -> dict:
    return json.loads(path.read_text())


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


@dataclass(frozen=True)
class Finished:
    """One process of a finished pipeline.  ``stdout`` is captured for the last process only."""

    stdout: str
    stderr: str
    returncode: int


def run_pipeline(commands: list[list[str]], timeout: float) -> list[Finished]:
    """Run ``commands[0] | commands[1] | ...`` and return one ``Finished`` per command.

    Every process gets its own process group.  On timeout or Ctrl-C all of them
    are killed and a RuntimeError is raised.  If the driver itself is killed by
    another signal (SIGTERM, SIGKILL), the processes are not killed: they run to
    their end, and no stage file is written.
    """
    with contextlib.ExitStack() as stack:
        stderr_files = [stack.enter_context(tempfile.TemporaryFile()) for _ in commands]
        procs: list[subprocess.Popen] = []
        for command, stderr_file in zip(commands, stderr_files):
            stdin = procs[-1].stdout if procs else None
            procs.append(subprocess.Popen(command, stdin=stdin, stdout=subprocess.PIPE, stderr=stderr_file,
                                          start_new_session=True))
            if stdin is not None:
                stdin.close()
        try:
            out, _ = procs[-1].communicate(timeout=timeout)
            for p in procs[:-1]:
                p.wait(timeout=60)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            for p in procs:
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                p.wait()
            raise RuntimeError(f"{commands[-1][0]} exceeded {timeout} s (or was interrupted) and was killed")
        finished = []
        for p, stderr_file in zip(procs, stderr_files):
            stderr_file.seek(0)
            finished.append(Finished(out.decode() if p is procs[-1] else "", stderr_file.read().decode(),
                                     p.returncode))
        return finished


def last_json(text: str) -> dict:
    lines = [ln for ln in text.strip().splitlines() if ln.startswith("{")]
    if not lines:
        raise RuntimeError(f"no JSON in output:\n{text}")
    return json.loads(lines[-1])


def read_valid_list(files: ResultFiles, d: int) -> bytes:
    with gzip.open(files.valid_list(d), "rb") as f:
        return f.read()


def twoflag_valid_lines(d: int) -> bytes | None:
    """twoflag's own sweep result, as sorted "<placement> <pi>\\n" lines (consistency only)."""
    path = TWOFLAG_RESULTS / f"d{d}_valid.csv.gz"
    if not path.exists():
        return None
    by_id = placements()
    with gzip.open(path, "rt") as f:
        rows = list(csv.reader(f))[1:]
    return "".join(sorted(f"{by_id[int(r[0])]} {r[2]}\n" for r in rows)).encode()


def check_list(d: int, schedules: list[str], method: str, threads: int, max_weight: int | None = None) -> dict:
    """Ask certcheck for a verdict on each "<placement> <pi>" of ``schedules``.

    Returns the part of a stage record that describes the run.  ``all_valid`` is
    true only if certcheck answered every schedule, in order, with ``VALID``.
    """
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "schedules.txt"
        src.write_text("".join(s + "\n" for s in schedules))
        command = [str(CERTCHECK_BIN), "--distance", str(d), "--threads", str(threads), "--method", method,
                   "--check-list", str(src)]
        if max_weight is not None:
            command += ["--max-weight", str(max_weight)]
        t0 = time.time()
        (run,) = run_pipeline([command], STAGE_TIMEOUT_S)
        wall = time.time() - t0
    verdicts = run.stdout.splitlines()
    return {
        "method": method,
        "n_valid": sum(v.endswith(" VALID") for v in verdicts),
        "all_valid": verdicts == [s + " VALID" for s in schedules],
        "not_confirmed": [v for v in verdicts if not v.endswith(" VALID")][:MAX_LISTED_FAILURES],
        "certcheck_rc": run.returncode,
        "certcheck": last_json(run.stderr),
        "wall_time_s": round(wall, 3),
        "threads": threads,
    }


def shard_slice(lines: list[bytes], shard: int, nshards: int) -> list[bytes]:
    n = len(lines)
    return lines[shard * n // nshards:(shard + 1) * n // nshards]


def gap_schedules(files: ResultFiles, d: int) -> list[str]:
    """The schedules valid at d - 2 but not at d, sorted.  Fails unless V_d is inside V_{d-2}."""
    lower = set(read_valid_list(files, d - 2).decode().splitlines())
    upper = set(read_valid_list(files, d).decode().splitlines())
    if not upper <= lower:
        raise RuntimeError(f"V_{d} is not a subset of V_{d - 2}")
    return sorted(lower - upper)


def lines_blob(lines: list[str]) -> bytes:
    return "".join(line + "\n" for line in lines).encode()


# --------------------------------------------------------------------- stages
def stage_build(_args) -> int:
    for src, binary in PROGRAMS:
        compile_atomic(src, binary)
    out = subprocess.run([str(CERTCHECK_BIN), "--self-test"], capture_output=True, text=True)
    print(out.stdout.strip())
    return out.returncode


def stage_stream(args) -> int:
    """Generator | certcheck: witnesses, coverage, and every V claim proved by the block method."""
    ensure_built()
    files = ResultFiles(args.results_dir)
    d, threads = args.distance, args.threads
    with tempfile.TemporaryDirectory() as tmp:
        valid_txt = Path(tmp) / "valid.txt"
        producer = [str(GENERATOR_BIN), "--distance", str(d), "--witness-stream", "--threads", str(threads)]
        consumer = [str(CERTCHECK_BIN), "--distance", str(d), "--threads", str(threads), "--method", "block",
                    "--valid-out", str(valid_txt)]
        t0 = time.time()
        gen_run, check_run = run_pipeline([producer, consumer], STAGE_TIMEOUT_S)
        wall = time.time() - t0
        check = last_json(check_run.stdout)
        data = valid_txt.read_bytes()
    files.root.mkdir(parents=True, exist_ok=True)
    with gzip.GzipFile(files.valid_list(d), "wb", mtime=0) as f:
        f.write(data)
    ref = twoflag_valid_lines(d)
    rec = {
        "distance": d,
        "wall_time_s": round(wall, 3),
        "generator_rc": gen_run.returncode,
        "certcheck_rc": check_run.returncode,
        "certcheck": check,
        "generator": last_json(gen_run.stderr),
        "valid_list_sha256_hashlib": sha256_bytes(data),
        "valid_list_lines": data.count(b"\n"),
        "matches_twoflag_results": None if ref is None else ref == data,
        "certcheck_stderr": check_run.stderr.strip(),
        "sources": source_hashes(),
    }
    write_json(files.stream(d), rec)
    print(json.dumps({k: rec[k] for k in ("distance", "wall_time_s", "generator_rc", "certcheck_rc",
                                          "matches_twoflag_results")} | {"ok": check.get("ok")}))
    ok = (check_run.returncode == 0 and gen_run.returncode == 0 and check.get("ok")
          and rec["valid_list_sha256_hashlib"] == check["valid_list_sha256"])
    return 0 if ok else 1


def stage_exhaustive(args) -> int:
    """Second proof of the valid list, by the plain search, for one shard of it."""
    if not 0 <= args.shard < args.nshards:
        raise SystemExit(f"--shard must be in [0, {args.nshards})")
    ensure_built()
    files = ResultFiles(args.results_dir)
    d = args.distance
    part = shard_slice(read_valid_list(files, d).splitlines(keepends=True), args.shard, args.nshards)
    run = check_list(d, [ln.decode().rstrip("\n") for ln in part], "mitm", args.threads)
    rec = {
        "distance": d, "shard": args.shard, "nshards": args.nshards,
        "n_lines": len(part), "slice_sha256": sha256_bytes(b"".join(part)),
        "n_valid_confirmed": run["n_valid"], "all_valid": run["all_valid"], "not_confirmed": run["not_confirmed"],
        "certcheck_rc": run["certcheck_rc"], "certcheck": run["certcheck"], "wall_time_s": run["wall_time_s"],
        "threads": run["threads"], "sources": source_hashes(),
    }
    write_json(files.shard(d, args.shard, args.nshards), rec)
    print(json.dumps({k: rec[k] for k in ("distance", "shard", "nshards", "n_lines", "n_valid_confirmed",
                                          "all_valid", "wall_time_s")}))
    return 0 if rec["all_valid"] and rec["certcheck_rc"] == 0 else 1


def stage_minimum(args) -> int:
    """Optional: minimum-weight witnesses for every invalid schedule, all verified.

    The witness sizes are then exact minimum bad-set weights according to the
    generator; certcheck verifies each witness, which certifies them as upper
    bounds (the lower bounds rest on the generator's exact DP).  The V claims
    of this stream are not proved again (``--defer-exhaustive``).
    """
    ensure_built()
    files = ResultFiles(args.results_dir)
    d, threads = args.distance, args.threads
    producer = [str(GENERATOR_BIN), "--distance", str(d), "--witness-stream", "--witness-min",
                "--threads", str(threads)]
    consumer = [str(CERTCHECK_BIN), "--distance", str(d), "--threads", str(threads), "--defer-exhaustive"]
    t0 = time.time()
    gen_run, check_run = run_pipeline([producer, consumer], STAGE_TIMEOUT_S)
    check = last_json(check_run.stdout)
    rec = {"distance": d, "wall_time_s": round(time.time() - t0, 3), "generator_rc": gen_run.returncode,
           "certcheck_rc": check_run.returncode, "witnesses_verified": check["witnesses_verified"],
           "ok": check["ok"], "min_weight_histogram_invalid": check["witness_size_histogram"],
           "n_valid": check["valid_claims"], "certcheck": check, "generator": last_json(gen_run.stderr),
           "sources": source_hashes()}
    write_json(files.minimum(d), rec)
    print(json.dumps({k: rec[k] for k in ("distance", "ok", "witnesses_verified", "min_weight_histogram_invalid",
                                          "wall_time_s")}))
    return 0 if rec["ok"] and check_run.returncode == 0 and gen_run.returncode == 0 else 1


def stage_gap(args) -> int:
    """Certify w* = d - 1 exactly on the schedules valid at d - 2 but not at d.

    Upper bound: the stream stage already verified a bad set of < d faults for
    each of them.  Lower bound: certcheck --max-weight d-2 must answer VALID
    (no bad set of at most d - 2 faults) on every one.  Both lists come from
    certified valid lists, so nothing here rests on the generator or on Stim.
    ``--method mitm`` repeats the lower bound with the plain search and writes
    a second stage file.
    """
    files = ResultFiles(args.results_dir)
    d = args.distance
    gap = gap_schedules(files, d)
    ensure_built()
    run = check_list(d, gap, args.method, args.threads, max_weight=d - 2)
    rec = {"distance": d, "max_weight": d - 2, "method": args.method, "n_gap": len(gap),
           "gap_sha256": sha256_bytes(lines_blob(gap)),
           "n_lower_bound_confirmed": run["n_valid"], "all_lower_bounds_hold": run["all_valid"],
           "not_confirmed": run["not_confirmed"], "certcheck_rc": run["certcheck_rc"],
           "certcheck": run["certcheck"], "wall_time_s": run["wall_time_s"], "threads": run["threads"],
           "sources": source_hashes()}
    write_json(files.gap(d, args.method), rec)
    print(json.dumps({k: rec[k] for k in ("distance", "max_weight", "method", "n_gap", "n_lower_bound_confirmed",
                                          "all_lower_bounds_hold", "wall_time_s")}))
    return 0 if rec["all_lower_bounds_hold"] and rec["certcheck_rc"] == 0 else 1


# ------------------------------------------------------------------- summarize
def coverage_complete(coverage: dict) -> bool:
    """Every schedule of the space occurred exactly once and every line was accepted."""
    return (coverage["lines"] == SPACE and coverage["missing"] == 0 and coverage["duplicated"] == 0
            and coverage["malformed_or_bad_lines"] == 0)


def block_method_record(stream: dict) -> tuple[dict, int]:
    """The proofs of the V claims by the block method, inline in the stream stage.

    Returns (description, number of V claims proved).  The number is 0 unless
    the stream stage ran certcheck with the block method and without deferring.

    In certcheck's stream summary the keys ``exhaustive_deferred``,
    ``valid_exhaustively_verified`` and ``time_exhaustive_s`` describe the
    inline proofs by whichever method was chosen (here: block); the names date
    from certcheck 1.  In the certificate summary, ``valid_exhaustively_verified``
    is a different number: the count confirmed by the plain search.
    """
    check = stream["certcheck"]
    ran = check.get("method") == "block" and not check["exhaustive_deferred"]
    description = {"method": "block", "mode": "inline", "ran": ran, "proof_time_s": check["time_exhaustive_s"],
                   "max_distinct_nonzero_columns": check["max_distinct_nonzero_columns"]}
    return description, check["valid_exhaustively_verified"] if ran else 0


def plain_search_record(files: ResultFiles, d: int, valid_list: bytes) -> tuple[dict, int, list]:
    """The second proofs of the valid list by the plain search, from the shard files.

    Returns (description, number of schedules confirmed, sources of the shard
    stages).  The number is 0 unless the shards are exactly the contiguous
    slices of the valid list (recomputed slice hashes), every shard ran the
    plain search, and every line came back VALID.
    """
    shards = [read_json(p) for p in files.shards(d)]
    counts = {s["nshards"] for s in shards}
    if len(counts) > 1:
        raise RuntimeError(f"d={d}: shard files with different nshards: {sorted(counts)}")
    nshards = counts.pop() if counts else 0
    by_index = {s["shard"]: s for s in shards}
    lines = valid_list.splitlines(keepends=True)
    complete = nshards > 0 and sorted(by_index) == list(range(nshards)) and all(
        by_index[i]["slice_sha256"] == sha256_bytes(b"".join(shard_slice(lines, i, nshards)))
        for i in range(nshards))
    plain = all(s["certcheck"].get("method") == "mitm" for s in shards)
    confirmed = sum(s["n_valid_confirmed"] for s in shards if s["all_valid"] and s["certcheck_rc"] == 0)
    description = {"method": "mitm", "mode": "sharded", "nshards": nshards,
                   "shards_complete_and_match_list": complete,
                   "shard_wall_times_s": [by_index[i]["wall_time_s"] for i in sorted(by_index)],
                   "threads": sorted({s["threads"] for s in shards}),
                   # The plain search enumerates sets of these columns; the largest number over the shards.
                   "max_distinct_nonzero_columns": max(
                       (s["certcheck"].get("max_distinct_nonzero_columns", 0) for s in shards), default=0)}
    return description, confirmed if complete and plain else 0, [s.get("sources") for s in shards]


def gap_record(files: ResultFiles, d: int, current: dict, valid_lists_certified: bool) -> dict:
    """Summary entry of the gap stage.

    ``certified`` needs the block run, the plain one if it is present, and
    ``valid_lists_certified``: the gap list is V_{d-2} minus V_d, so the
    statement means what it says only if both valid lists are certified.
    """
    gap_sha256 = sha256_bytes(lines_blob(gap_schedules(files, d)))

    def holds(stage: dict) -> bool:
        return bool(stage["all_lower_bounds_hold"] and stage["certcheck_rc"] == 0
                    and stage.get("sources") == current and stage["gap_sha256"] == gap_sha256)

    block = read_json(files.gap(d, "block"))
    rec = {
        "statement": f"every schedule valid at d={d - 2} but not at d={d} has minimum bad-set weight exactly {d - 1}",
        "n": block["n_gap"], "lower_bound_confirmed": block["n_lower_bound_confirmed"],
        "ran_on_current_sources": block.get("sources") == current,
        "gap_list_matches_valid_lists": block["gap_sha256"] == gap_sha256,
        "method": block.get("method"),
        "wall_time_s": block["wall_time_s"],
        "plain_search_cross_check": None,
    }
    certified = holds(block) and block.get("method") == "block" and valid_lists_certified
    if files.gap(d, "mitm").exists():
        plain = read_json(files.gap(d, "mitm"))
        rec["plain_search_cross_check"] = {
            "lower_bound_confirmed": plain["n_lower_bound_confirmed"], "holds": holds(plain),
            "ran_on_current_sources": plain.get("sources") == current, "wall_time_s": plain["wall_time_s"]}
        certified = certified and holds(plain)
    rec["certified"] = certified
    return rec


def distance_record(files: ResultFiles, d: int, current: dict) -> dict:
    """Summary entry of distance d, from its stream stage file, valid list and shard files."""
    stream = read_json(files.stream(d))
    check = stream["certcheck"]
    valid_list = read_valid_list(files, d)
    block, block_proved = block_method_record(stream)
    plain, plain_confirmed, shard_sources = plain_search_record(files, d, valid_list)
    rec = {
        "space": check["space"],
        "valid": check["valid_claims"],
        "invalid": check["space"] - check["valid_claims"],
        "witnesses_verified": check["witnesses_verified"],
        "coverage": {"lines": check["lines"], "missing": check["missing"], "duplicated": check["duplicated"],
                     "malformed_or_bad_lines": check["malformed_or_bad_lines"]},
        "witness_size_histogram": check["witness_size_histogram"],
        "stream_bytes": check["stream_bytes"],
        "stream_sha256": check["stream_sha256"],
        "valid_list_file": files.display(files.valid_list(d)),
        "valid_list_sha256": check["valid_list_sha256"],
        "valid_list_sha256_matches_hashlib": check["valid_list_sha256"] == sha256_bytes(valid_list),
        "matches_twoflag_results": stream["matches_twoflag_results"],
        "timings_s": {"pipeline_wall": stream["wall_time_s"], "generator": stream["generator"]["time_s"],
                      "certcheck_stream": check["time_stream_s"], "block_method": block["proof_time_s"],
                      "exhaustive_total_wall": round(sum(plain["shard_wall_times_s"]), 3)},
        "valid_proved_by_block_method": block_proved,
        "block_method": block,
        "valid_exhaustively_verified": plain_confirmed,
        "exhaustive": plain,
    }
    rec["methods_agree_on_every_valid_schedule"] = (
        rec["valid_proved_by_block_method"] == rec["valid"] == rec["valid_exhaustively_verified"])
    # Every stage must have run on the current sources (certcheck is the trusted one).
    rec["stages_ran_on_current_sources"] = all(s == current for s in [stream.get("sources"), *shard_sources])
    rec["certified"] = bool(
        rec["stages_ran_on_current_sources"]
        and check["ok"] and stream["certcheck_rc"] == 0
        and rec["valid_list_sha256_matches_hashlib"]
        and coverage_complete(rec["coverage"])
        and rec["witnesses_verified"] + rec["valid"] == SPACE
        and rec["methods_agree_on_every_valid_schedule"])
    if files.minimum(d).exists():
        m = read_json(files.minimum(d))
        rec["supplementary_minimum_witnesses"] = {
            "ok": m["ok"], "ran_on_current_sources": m.get("sources") == current,
            "witnesses_verified": m["witnesses_verified"],
            "min_weight_histogram_invalid": m["min_weight_histogram_invalid"], "wall_time_s": m["wall_time_s"]}
    return rec


def open_points(d: int, rec: dict) -> list[str]:
    """What keeps distance d from being certified, with the stage to run (empty if it is certified)."""
    points = []
    if not rec["stages_ran_on_current_sources"]:
        points.append(f"a stage of d={d} ran on other sources than the present ones: run `stream --distance {d}` "
                      f"and `exhaustive --distance {d}` again")
    if rec["valid_proved_by_block_method"] != rec["valid"]:
        points.append(f"the block method proved {rec['valid_proved_by_block_method']} of {rec['valid']} valid "
                      f"claims: run `stream --distance {d}`")
    if rec["valid_exhaustively_verified"] != rec["valid"]:
        points.append(f"the plain search confirmed {rec['valid_exhaustively_verified']} of {rec['valid']} valid "
                      f"schedules: run `exhaustive --distance {d}` (every shard, after the stream stage)")
    if not rec["certified"] and not points:
        points.append(f"the stream stage of d={d} did not verify the whole space: run `stream --distance {d}`")
    return points


def stage_summarize(args) -> int:
    ensure_built()
    files = ResultFiles(args.results_dir)
    version = subprocess.run([str(CERTCHECK_BIN), "--version"], capture_output=True, text=True).stdout.strip()
    selftest = subprocess.run([str(CERTCHECK_BIN), "--self-test"], capture_output=True, text=True)
    # Source files only: the run itself rewrites certify/results and twoflag/results.
    status = git("status", "--porcelain", "--", "certify", "twoflag",
                 ":(exclude)certify/results", ":(exclude)twoflag/results")
    current = source_hashes()
    records = {d: distance_record(files, d, current) for d in DISTANCES}
    for d in DISTANCES:
        if d - 2 in records and files.gap(d, "block").exists():
            records[d]["gap_exact_weight"] = gap_record(
                files, d, current, records[d]["certified"] and records[d - 2]["certified"])
    dists = {str(d): rec for d, rec in records.items()}
    summary = {
        "statement": ("For each d in {5, 7, 9}, the schedules (placement, pi) of the 954 x 8! two-flag space "
                      "that admit no bad fault set of fewer than d faults in the one-round column model are "
                      "exactly the listed valid sets; every other schedule has a verified explicit bad set."),
        "certified": all(r["certified"] for r in dists.values()) and selftest.returncode == 0,
        "counts": {d: r["valid"] for d, r in dists.items()},
        "distances": dists,
        "tools": {
            "certcheck": {"version": version, "source": "certify/certcheck.cpp",
                          "source_sha256": sha256_file(CERTCHECK_SRC), "self_test_ok": selftest.returncode == 0,
                          "valid_claims_proved_by": "block method (stream stage) and plain search "
                                                    "(exhaustive stage); both are required"},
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
    write_json(files.summary(), summary)
    report = {"certified": summary["certified"], "counts": summary["counts"]}
    if not summary["certified"]:
        report["not_certified_because"] = [point for d, rec in records.items() for point in open_points(d, rec)]
        if selftest.returncode != 0:
            report["not_certified_because"].append("certcheck --self-test failed")
    print(json.dumps(report))
    return 0 if summary["certified"] else 1


# ------------------------------------------------------------------------- CLI
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m certify.run_certification", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--results-dir", type=Path, default=DEFAULT_RESULTS,
                        help="directory of the stage files (default: certify/results)")
    worker = argparse.ArgumentParser(add_help=False)
    worker.add_argument("--threads", type=int, default=threads_default())
    sub = ap.add_subparsers(dest="stage", required=True)

    sub.add_parser("build").set_defaults(fn=stage_build)
    for name, fn in (("stream", stage_stream), ("minimum", stage_minimum)):
        p = sub.add_parser(name, parents=[common, worker])
        p.add_argument("--distance", type=int, choices=DISTANCES, required=True)
        p.set_defaults(fn=fn)
    p = sub.add_parser("exhaustive", parents=[common, worker])
    p.add_argument("--distance", type=int, choices=DISTANCES, required=True)
    p.add_argument("--shard", type=int, default=0)
    p.add_argument("--nshards", type=int, default=1)
    p.set_defaults(fn=stage_exhaustive)
    p = sub.add_parser("gap", parents=[common, worker])
    # d = 9 only: at d = 7 the claim is false (269,760 of the 777,216 schedules
    # valid at d = 5 but not at d = 7 have a bad set of 5 faults).
    p.add_argument("--distance", type=int, choices=(9,), required=True)
    p.add_argument("--method", choices=("block", "mitm"), default="block")
    p.set_defaults(fn=stage_gap)
    sub.add_parser("summarize", parents=[common]).set_defaults(fn=stage_summarize)

    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
