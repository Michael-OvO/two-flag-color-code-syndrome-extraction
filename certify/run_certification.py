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

certcheck has two exact methods for the question "is there a bad set of at most
W faults?", and every certified statement needs both on every schedule it is
about:

* the **block method** (fast; proves the ``V`` claims inline in the ``stream``
  stage);
* the **plain search** (meet-in-the-middle; run by the ``exhaustive`` stage on
  the valid list, in shards where it is slow).

Only certcheck and the bookkeeping of this driver have to be trusted (see
certify/README.md); the generator may be wrong in any way without producing a
false certificate.

``summarize`` writes three statements, each with its own ``certified`` flag:

* the counts (``certified`` at the top of the summary): stream stage and
  exhaustive stage of d = 5, 7, 9;
* ``distances.9.gap_exact_weight``: the schedules valid at d = 7 but not at
  d = 9 have minimum bad-set weight exactly 8 (``gap`` stage, both methods);
* ``distances.7.difference_min_weight``: the schedules valid at d = 5 but not
  at d = 7 have minimum bad-set weight 5 or 6, with the number of each
  (``difference`` stage, both methods).

Stages (each one is a separate command so that no command runs for long):

    python -m certify.run_certification build
    python -m certify.run_certification stream --distance 5        # also 7, 9
    python -m certify.run_certification exhaustive --distance 5    # also 7
    python -m certify.run_certification exhaustive --distance 9 --shard 0 --nshards 3   # also shards 1, 2
    python -m certify.run_certification gap --distance 9                  # block method
    python -m certify.run_certification gap --distance 9 --method mitm    # plain search; both are needed
    python -m certify.run_certification difference --distance 7                 # block method
    python -m certify.run_certification difference --distance 7 --method mitm   # plain search; both are needed
    python -m certify.run_certification minimum --distance 7       # optional extra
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
import itertools
import json
import os
import platform
import shutil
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
COMPILE_FLAGS = ("-std=c++20", "-O3")
STAGE_TIMEOUT_S = 25 * 60
MAX_LISTED_FAILURES = 20  # verdict lines other than VALID that a stage file quotes from a check-list run
METHODS = ("block", "mitm")
GAP_DISTANCES = (9,)         # the ``gap`` stage: every schedule of V_{d-2} minus V_d has minimum weight d - 1
DIFFERENCE_DISTANCES = (7,)  # the ``difference`` stage: minimum weight d - 2 or d - 1, with the number of each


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

    def difference(self, d: int, method: str) -> Path:
        return self.root / f"d{d}_difference_min_weight_{method}.json"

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
    """The C++ compiler: ``$CXX`` if it is set and found, else clang++, else g++.

    The same rule as ``twoflag.cppcore.compiler`` and
    ``twoflag_stim.distance.compiler``.  The three packages do not import one
    another (that is their independence), so each has its own few lines for
    compiling: same compiler rule, same flags, same atomic rename.
    """
    found = shutil.which(os.environ.get("CXX", "clang++")) or shutil.which("g++")
    if found is None:
        raise RuntimeError("no C++ compiler found (set CXX)")
    return found


def compiler_version() -> str:
    out = subprocess.run([compiler(), "--version"], capture_output=True, text=True, check=True).stdout
    return out.splitlines()[0].strip()


def compile_atomic(source: Path, binary: Path) -> None:
    """Compile ``source`` to ``binary`` via a temporary file and an atomic rename."""
    binary.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=binary.name + ".", suffix=".tmp", dir=binary.parent)
    os.close(fd)
    try:
        subprocess.run([compiler(), *COMPILE_FLAGS, "-o", tmp, str(source)], check=True)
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
    def is_canonical_and_admissible(placement: str) -> bool:
        if (placement.count("D"), placement.count("1"), placement.count("2")) != (8, 2, 2):
            return False
        if placement.index("1") > placement.index("2"):     # canonical: the first flag character is '1'
            return False
        # admissible: at least one data CNOT between the two CNOTs of each flag
        return all("D" in placement[placement.index(flag):placement.rindex(flag)] for flag in "12")

    all_strings = map("".join, itertools.product("12D", repeat=12))
    return sorted(placement for placement in all_strings if is_canonical_and_admissible(placement))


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

    Returns the part of a stage record that describes the run.  A line of the
    output counts only if it is the verdict of the schedule in the same
    position: ``<schedule> VALID`` or ``<schedule> BAD <faults>``.

    * ``answered_in_order``: every schedule got such a line;
    * ``all_valid``: every schedule got ``VALID``;
    * ``verdicts_sha256``: SHA-256 of the lines ``<schedule> VALID`` or
      ``<schedule> BAD`` (without the fault set, which may differ between the
      methods).  Two runs on the same list gave the same verdict on every
      schedule exactly when these hashes are equal;
    * ``bad_set_size_histogram``: number of faults of the sets printed after
      ``BAD`` (certcheck prints a set only after XORing its keys).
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
    lines = run.stdout.splitlines()
    n_valid = n_bad = 0
    bad_set_sizes: dict[int, int] = {}
    digest = hashlib.sha256()
    answered_in_order = len(lines) == len(schedules)
    for schedule, line in zip(schedules, lines):
        if line == schedule + " VALID":
            n_valid += 1
            digest.update(f"{schedule} VALID\n".encode())
        elif line.startswith(schedule + " BAD "):
            n_bad += 1
            size = len(line[len(schedule) + len(" BAD "):].split())
            bad_set_sizes[size] = bad_set_sizes.get(size, 0) + 1
            digest.update(f"{schedule} BAD\n".encode())
        else:
            answered_in_order = False
    return {
        "method": method,
        "n_valid": n_valid,
        "n_bad": n_bad,
        "answered_in_order": answered_in_order,
        "all_valid": answered_in_order and n_valid == len(schedules),
        "not_confirmed": [line for line in lines if not line.endswith(" VALID")][:MAX_LISTED_FAILURES],
        "bad_set_size_histogram": {str(size): bad_set_sizes[size] for size in sorted(bad_set_sizes)},
        "verdicts_sha256": digest.hexdigest(),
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


def difference_bounds(d: int) -> tuple[int, int]:
    """The two bounds W that the ``difference`` stage runs at distance d: d - 3 and d - 2."""
    return d - 3, d - 2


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
    """Lower bound for "w* = d - 1 exactly on the schedules valid at d - 2 but not at d".

    Upper bound: the stream stage already verified a bad set of < d faults for
    each of them.  Lower bound: certcheck --max-weight d-2 must answer VALID
    (no bad set of at most d - 2 faults) on every one.  Both lists come from
    certified valid lists, so nothing here rests on the generator or on Stim.
    The stage is run once per method (``--method block``, the default, and
    ``--method mitm``); each run writes its own stage file, and ``summarize``
    certifies the statement only if both are there and both hold.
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


def stage_difference(args) -> int:
    """Minimum bad-set weights of the schedules valid at d - 2 but not at d, where they are not all d - 1.

    The list is V_{d-2} minus V_d, formed from the two valid lists.  The stream
    stage of distance d verified a bad set of fewer than d faults for each of
    its schedules, so each has minimum bad-set weight at most d - 1.  certcheck
    is run on the whole list, at distance d, with two bounds:

    * ``--max-weight d-3``: every schedule must come back VALID, so each has
      minimum weight at least d - 2;
    * ``--max-weight d-2``: a schedule that comes back VALID has minimum weight
      exactly d - 1, one that comes back BAD has minimum weight exactly d - 2.

    (That the schedules are valid at d - 2 says nothing here: it is a statement
    about the smaller code.  The bound d - 2 comes from the first run alone.)

    The stage is run once per method; each run writes its own stage file with
    the histogram, and ``summarize`` certifies the statement only if both are
    there, both hold, and both gave the same verdict on every schedule.  The
    stage itself succeeds if certcheck answered every schedule at both bounds
    and the first run is all VALID.
    """
    files = ResultFiles(args.results_dir)
    d, method = args.distance, args.method
    schedules = gap_schedules(files, d)
    ensure_built()
    runs = {}
    for bound in difference_bounds(d):
        run = check_list(d, schedules, method, args.threads, max_weight=bound)
        runs[str(bound)] = {
            "max_weight": bound, "n_valid": run["n_valid"], "n_bad": run["n_bad"],
            "answered_in_order": run["answered_in_order"], "verdicts_sha256": run["verdicts_sha256"],
            "bad_set_size_histogram": run["bad_set_size_histogram"], "examples_not_valid": run["not_confirmed"],
            "certcheck_rc": run["certcheck_rc"], "certcheck": run["certcheck"], "wall_time_s": run["wall_time_s"]}
    lower, upper = (runs[str(bound)] for bound in difference_bounds(d))
    answered = all(run["answered_in_order"] and run["certcheck_rc"] == 0 for run in (lower, upper))
    lower_bound_holds = answered and lower["n_valid"] == len(schedules)
    rec = {"distance": d, "method": method, "n_difference": len(schedules),
           "difference_sha256": sha256_bytes(lines_blob(schedules)),
           "bounds": list(difference_bounds(d)), "runs": runs,
           "every_schedule_answered": answered, "lower_bound_holds": lower_bound_holds,
           "min_weight_histogram": ({str(d - 2): upper["n_bad"], str(d - 1): upper["n_valid"]}
                                    if lower_bound_holds else None),
           "wall_time_s": round(lower["wall_time_s"] + upper["wall_time_s"], 3), "threads": args.threads,
           "sources": source_hashes()}
    write_json(files.difference(d, method), rec)
    print(json.dumps({k: rec[k] for k in ("distance", "method", "n_difference", "lower_bound_holds",
                                          "min_weight_histogram", "wall_time_s")}))
    return 0 if lower_bound_holds else 1


# ------------------------------------------------------------------- summarize
def coverage_complete(coverage: dict) -> bool:
    """Every schedule of the space occurred exactly once and every line was accepted."""
    return (coverage["lines"] == SPACE and coverage["missing"] == 0 and coverage["duplicated"] == 0
            and coverage["malformed_or_bad_lines"] == 0)


def block_method_record(stream: dict, d: int) -> tuple[dict, int]:
    """The proofs of the V claims by the block method, inline in the stream stage.

    Returns (description, number of V claims proved).  The number is 0 unless
    the stream stage ran certcheck at distance d with the block method and
    without deferring.

    In certcheck's stream summary the keys ``exhaustive_deferred``,
    ``valid_exhaustively_verified`` and ``time_exhaustive_s`` describe the
    inline proofs by whichever method was chosen (here: block); the names date
    from certcheck 1.  In the certificate summary, ``valid_exhaustively_verified``
    is a different number: the count confirmed by the plain search.
    """
    check = stream["certcheck"]
    ran = check.get("method") == "block" and check.get("distance") == d and not check["exhaustive_deferred"]
    description = {"method": "block", "mode": "inline", "ran": ran, "proof_time_s": check["time_exhaustive_s"],
                   "max_distinct_nonzero_columns": check["max_distinct_nonzero_columns"]}
    return description, check["valid_exhaustively_verified"] if ran else 0


def plain_search_record(files: ResultFiles, d: int, valid_list: bytes) -> tuple[dict, int, list]:
    """The second proofs of the valid list by the plain search, from the shard files.

    Returns (description, number of schedules confirmed, sources of the shard
    stages).  The number is 0 unless the shards are exactly the contiguous
    slices of the valid list (recomputed slice hashes), every shard ran the
    plain search at distance d with the bound d - 1 on as many lines as its
    slice has, and every line came back VALID.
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
    plain = all(s["certcheck"].get("method") == "mitm" and s["certcheck"].get("distance") == d
                and s["certcheck"].get("max_weight") == d - 1 and s["certcheck"].get("n") == s["n_lines"]
                for s in shards)
    confirmed = sum(s["n_valid_confirmed"] for s in shards if s["all_valid"] and s["certcheck_rc"] == 0)
    description = {"method": "mitm", "mode": "sharded", "nshards": nshards,
                   "shards_complete_and_match_list": complete,
                   "shard_wall_times_s": [by_index[i]["wall_time_s"] for i in sorted(by_index)],
                   "threads": sorted({s["threads"] for s in shards}),
                   # The plain search enumerates sets of these columns; the largest number over the shards.
                   "max_distinct_nonzero_columns": max(
                       (s["certcheck"].get("max_distinct_nonzero_columns", 0) for s in shards), default=0)}
    return description, confirmed if complete and plain else 0, [s.get("sources") for s in shards]


def gap_method_record(files: ResultFiles, d: int, method: str, gap: list[str], current: dict) -> dict | None:
    """What one run of the gap stage establishes; None if its stage file is missing.

    ``holds`` is true only if the stage file says all of this: certcheck ran
    with this method, at distance d, with the bound d - 2, on the present
    sources, on exactly the list ``gap`` (same SHA-256, same length), and
    answered VALID on every line.
    """
    path = files.gap(d, method)
    if not path.exists():
        return None
    stage = read_json(path)
    check = stage.get("certcheck", {})
    rec = {
        "lower_bound_confirmed": stage["n_lower_bound_confirmed"],
        "ran_on_current_sources": stage.get("sources") == current,
        "gap_list_matches_valid_lists": (stage["gap_sha256"] == sha256_bytes(lines_blob(gap))
                                         and stage["n_gap"] == len(gap)),
        "wall_time_s": stage["wall_time_s"],
        "threads": stage["threads"],
        "stage_file": files.display(path),
    }
    rec["holds"] = bool(
        rec["ran_on_current_sources"] and rec["gap_list_matches_valid_lists"]
        and stage.get("method") == method == check.get("method")
        and stage.get("distance") == d == check.get("distance")
        and stage.get("max_weight") == d - 2 == check.get("max_weight")
        and stage["n_lower_bound_confirmed"] == len(gap) == check.get("n")
        and stage["all_lower_bounds_hold"] and stage["certcheck_rc"] == 0)
    return rec


def gap_record(files: ResultFiles, d: int, current: dict, valid_lists_certified: bool) -> dict:
    """Summary entry of the gap stage: minimum bad-set weight exactly d - 1 on V_{d-2} minus V_d.

    ``certified`` needs all of:

    * ``valid_lists_certified``: the list is V_{d-2} minus V_d and the upper
      bound d - 1 is the witness of the stream stage of distance d, so the
      statement means what it says only if both distances are certified;
    * the stage file of the block method, and it holds;
    * the stage file of the plain search, and it holds.

    Both methods are required for the same reason as for the counts: the block
    method shares its central idea with the untrusted generator.  The top-level
    keys describe the block run; ``plain_search_cross_check`` (the name is kept
    from the time when that run was optional) describes the plain-search run.
    """
    gap = gap_schedules(files, d)
    block = gap_method_record(files, d, "block", gap, current)
    plain = gap_method_record(files, d, "mitm", gap, current)
    rec = {
        "statement": f"every schedule valid at d={d - 2} but not at d={d} has minimum bad-set weight exactly {d - 1}",
        "n": len(gap),
        "gap_sha256": sha256_bytes(lines_blob(gap)),
        "max_weight": d - 2,
        "lower_bound_confirmed": block and block["lower_bound_confirmed"],
        "holds": bool(block and block["holds"]),
        "ran_on_current_sources": block and block["ran_on_current_sources"],
        "gap_list_matches_valid_lists": block and block["gap_list_matches_valid_lists"],
        "method": "block" if block else None,
        "wall_time_s": block and block["wall_time_s"],
        "threads": block and block["threads"],
        "stage_file": block and block["stage_file"],
        "plain_search_cross_check": plain and {key: plain[key] for key in (
            "lower_bound_confirmed", "holds", "ran_on_current_sources", "gap_list_matches_valid_lists",
            "wall_time_s", "threads", "stage_file")},
        "valid_lists_certified": bool(valid_lists_certified),
        "methods_required": "block method and plain search; both are required",
    }
    rec["certified"] = bool(valid_lists_certified and rec["holds"] and plain and plain["holds"])
    return rec


def difference_method_record(files: ResultFiles, d: int, method: str, schedules: list[str],
                             current: dict) -> dict | None:
    """What one run of the difference stage establishes; None if its stage file is missing.

    ``holds`` is true only if the stage file says all of this: certcheck ran
    with this method, at distance d, on the present sources, on exactly the
    list ``schedules``, with the bounds d - 3 and d - 2; it gave a verdict on
    every line in both runs; and in the run with the bound d - 3 every verdict
    is VALID.  The histogram is recomputed here from the verdict counts.
    """
    path = files.difference(d, method)
    if not path.exists():
        return None
    stage = read_json(path)
    n = len(schedules)
    low, high = difference_bounds(d)
    runs = stage.get("runs", {})

    def answered(bound: int) -> bool:
        run = runs.get(str(bound))
        if run is None:
            return False
        check = run.get("certcheck", {})
        return bool(run["max_weight"] == bound == check.get("max_weight")
                    and check.get("method") == method and check.get("distance") == d and check.get("n") == n
                    and run["answered_in_order"] and run["certcheck_rc"] == 0
                    and run["n_valid"] + run["n_bad"] == n)

    rec = {
        "ran_on_current_sources": stage.get("sources") == current,
        "list_matches_valid_lists": (stage["difference_sha256"] == sha256_bytes(lines_blob(schedules))
                                     and stage["n_difference"] == n),
    }
    for bound in (low, high):
        run = runs.get(str(bound), {})
        rec[f"valid_at_max_weight_{bound}"] = run.get("n_valid")
        rec[f"bad_at_max_weight_{bound}"] = run.get("n_bad")
    rec["holds"] = bool(
        rec["ran_on_current_sources"] and rec["list_matches_valid_lists"]
        and stage.get("method") == method and stage.get("distance") == d
        and answered(low) and answered(high) and runs[str(low)]["n_valid"] == n)
    rec["min_weight_histogram"] = ({str(d - 2): runs[str(high)]["n_bad"], str(d - 1): runs[str(high)]["n_valid"]}
                                   if rec["holds"] else None)
    rec["verdicts_sha256"] = {f"max_weight_{bound}": runs.get(str(bound), {}).get("verdicts_sha256")
                              for bound in (low, high)}
    rec["wall_times_s"] = {f"max_weight_{bound}": runs.get(str(bound), {}).get("wall_time_s")
                           for bound in (low, high)}
    rec["wall_time_s"] = stage["wall_time_s"]
    rec["threads"] = stage["threads"]
    rec["stage_file"] = files.display(path)
    return rec


def difference_record(files: ResultFiles, d: int, current: dict, valid_lists_certified: bool) -> dict:
    """Summary entry of the difference stage: minimum bad-set weights on V_{d-2} minus V_d.

    ``certified`` needs all of:

    * ``valid_lists_certified``: the list is V_{d-2} minus V_d and the upper
      bound d - 1 is the witness of the stream stage of distance d;
    * the stage file of the block method, and it holds;
    * the stage file of the plain search, and it holds;
    * the two methods gave the same verdict on every schedule at both bounds
      (equal verdict hashes) and the same histogram.

    ``min_weight_histogram`` is filled only when the statement is certified.
    """
    schedules = gap_schedules(files, d)
    block = difference_method_record(files, d, "block", schedules, current)
    plain = difference_method_record(files, d, "mitm", schedules, current)
    both_hold = bool(block and plain and block["holds"] and plain["holds"])
    agree = bool(both_hold and block["verdicts_sha256"] == plain["verdicts_sha256"]
                 and None not in block["verdicts_sha256"].values()
                 and block["min_weight_histogram"] == plain["min_weight_histogram"])
    certified = bool(valid_lists_certified and agree)
    low, high = difference_bounds(d)
    return {
        "statement": (f"every schedule valid at d={d - 2} but not at d={d} has minimum bad-set weight "
                      f"{d - 2} or {d - 1}; min_weight_histogram gives the number of schedules of each"),
        "n": len(schedules),
        "list_sha256": sha256_bytes(lines_blob(schedules)),
        "max_weights": [low, high],
        "min_weight_histogram": block["min_weight_histogram"] if certified else None,
        "block_method": block,
        "plain_search": plain,
        "methods_agree_on_every_schedule": agree,
        "valid_lists_certified": bool(valid_lists_certified),
        "methods_required": "block method and plain search; both are required",
        "certified": certified,
    }


def distance_record(files: ResultFiles, d: int, current: dict) -> dict:
    """Summary entry of distance d, from its stream stage file, valid list and shard files."""
    stream = read_json(files.stream(d))
    check = stream["certcheck"]
    valid_list = read_valid_list(files, d)
    block, block_proved = block_method_record(stream, d)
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


def gap_methods(rec: dict) -> dict[str, dict | None]:
    """The per-method parts of a ``gap_record``: method -> record with ``holds``, or None without a stage file."""
    return {"block": {"holds": rec["holds"]} if rec["method"] else None, "mitm": rec["plain_search_cross_check"]}


def difference_methods(rec: dict) -> dict[str, dict | None]:
    """The per-method parts of a ``difference_record``."""
    return {"block": rec["block_method"], "mitm": rec["plain_search"]}


# The statements beside the counts: (stage, key under distances.<d>, distances, summary entry, its per-method parts).
FURTHER_STATEMENTS = (
    ("gap", "gap_exact_weight", GAP_DISTANCES, gap_record, gap_methods),
    ("difference", "difference_min_weight", DIFFERENCE_DISTANCES, difference_record, difference_methods),
)
METHOD_NAMES = {"block": "block method", "mitm": "plain search"}


def further_statement_open_points(stage: str, d: int, rec: dict, methods_of) -> list[str]:
    """What keeps the statement of the ``gap`` or ``difference`` stage from being certified, with the stage to run."""
    if rec["certified"]:
        return []
    what = f"`{stage} --distance {d}`"
    points = []
    if not rec.get("valid_lists_nested", True):
        return [f"{what}: the valid list of d={d} is not inside the valid list of d={d - 2}"]
    if not rec["valid_lists_certified"]:
        points.append(f"{what}: the counts of d={d - 2} and d={d} are not both certified")
    for method, run in methods_of(rec).items():
        command = f"`{stage} --distance {d} --method {method}`"
        if run is None:
            points.append(f"{what}: no stage file of the {METHOD_NAMES[method]}: run {command}")
        elif not run["holds"]:
            points.append(f"{what}: the stage file of the {METHOD_NAMES[method]} does not hold (other sources, "
                          f"another list, bound or method, or a schedule without the required verdict): "
                          f"run {command} again")
    if not points:
        points.append(f"{what}: the two methods did not give the same verdict on every schedule")
    return points


def missing_stream_stages(files: ResultFiles) -> list[str]:
    """The stream stages whose stage file or valid list is not there; without them there is nothing to summarize."""
    return [f"no stream stage of d={d} in {files.display(files.root)}: run `stream --distance {d}`"
            for d in DISTANCES if not (files.stream(d).exists() and files.valid_list(d).exists())]


def stage_summarize(args) -> int:
    """Write the summary.  Exit status 0 iff the counts are certified (the top-level ``certified``).

    The two further statements (gap, difference) have their own ``certified``
    flags in the summary and in the printed report.
    """
    ensure_built()
    files = ResultFiles(args.results_dir)
    missing = missing_stream_stages(files)
    if missing:
        print(json.dumps({"certified": False, "summary_written": False, "not_certified_because": missing}))
        return 1
    version = subprocess.run([str(CERTCHECK_BIN), "--version"], capture_output=True, text=True).stdout.strip()
    selftest = subprocess.run([str(CERTCHECK_BIN), "--self-test"], capture_output=True, text=True)
    # Source files only: the run itself rewrites certify/results and twoflag/results.
    status = git("status", "--porcelain", "--", "certify", "twoflag",
                 ":(exclude)certify/results", ":(exclude)twoflag/results")
    current = source_hashes()
    records = {d: distance_record(files, d, current) for d in DISTANCES}
    further = {}       # summary path of each further statement -> certified
    further_open = []
    for stage, key, distances, make_record, methods_of in FURTHER_STATEMENTS:
        for d in distances:
            # Both counts must be certified, which includes a checker that passes its self-test.
            lists_certified = records[d]["certified"] and records[d - 2]["certified"] and selftest.returncode == 0
            try:
                rec = make_record(files, d, current, lists_certified)
            except RuntimeError as error:      # the valid lists are not nested
                rec = {"statement": str(error), "valid_lists_nested": False,
                       "valid_lists_certified": bool(lists_certified), "certified": False}
            records[d][key] = rec
            further[f"distances.{d}.{key}"] = rec["certified"]
            further_open += further_statement_open_points(stage, d, rec, methods_of)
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
            # This file, as it is when it writes the summary.  The stage files do not record it.
            "driver": {"source": "certify/run_certification.py", "source_sha256": sha256_file(Path(__file__))},
            "compiler": compiler_version(), "compile_flags": " ".join(COMPILE_FLAGS),
            "python": platform.python_version(),
        },
        "git": {"head": git("rev-parse", "HEAD"), "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
                "uncommitted_source_changes": bool(status)},
        "machine": {"platform": platform.platform(), "machine": platform.machine(), "cpus": os.cpu_count()},
        "generated": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }
    write_json(files.summary(), summary)
    report = {"certified": summary["certified"], "counts": summary["counts"], "further_statements": further}
    if not summary["certified"]:
        report["not_certified_because"] = [point for d, rec in records.items() for point in open_points(d, rec)]
        if selftest.returncode != 0:
            report["not_certified_because"].append("certcheck --self-test failed")
    if further_open:
        report["further_statements_not_certified_because"] = further_open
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
    # gap: d = 9 only.  At d = 7 the claim "exactly d - 1" is false: some of the schedules valid at
    # d = 5 but not at d = 7 have a bad set of 5 faults.  The difference stage counts them.
    for name, fn, distances in (("gap", stage_gap, GAP_DISTANCES),
                                ("difference", stage_difference, DIFFERENCE_DISTANCES)):
        p = sub.add_parser(name, parents=[common, worker])
        p.add_argument("--distance", type=int, choices=distances, required=True)
        p.add_argument("--method", choices=METHODS, default="block")
        p.set_defaults(fn=fn)
    sub.add_parser("summarize", parents=[common]).set_defaults(fn=stage_summarize)

    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
