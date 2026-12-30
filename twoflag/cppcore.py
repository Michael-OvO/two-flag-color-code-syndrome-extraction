"""Build and run the C++ generator and the fast sweeps.

The binary is compiled on first use into ``twoflag/cpp/build/``.  Compiler:
``$CXX`` if it is set, else ``clang++``; ``g++`` if that one is not found.  The checker
(``certify.run_certification``) and the DEM search (``twoflag_stim.distance``)
compile their programs by the same rule, with the same flags and the same
atomic rename, each in its own few lines: the three packages do not import
one another.

Thread count: the ``threads`` argument if given, else ``$TWOFLAG_THREADS``,
else one thread for the fast sweeps, every core for the reference.
The results do not depend on the thread count.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

CPP_DIR = Path(__file__).resolve().parent / "cpp"
SOURCE = CPP_DIR / "twoflag.cpp"
BINARY = CPP_DIR / "build" / "twoflag"
FRONTIER_SOURCE = CPP_DIR / "fast_sweep.cpp"
COMPACT_SOURCE = CPP_DIR / "compact_sweep.cpp"
FRONTIER_HEADERS = tuple(sorted(CPP_DIR.glob("*.hpp")))
FRONTIER_BINARY = CPP_DIR / "build" / "fast_sweep"
COMPACT_BINARY = CPP_DIR / "build" / "compact_sweep"
COMPILE_FLAGS = ("-std=c++20", "-O3", "-pthread")
THREADS_ENV = "TWOFLAG_THREADS"


def compiler() -> str | None:
    return shutil.which(os.environ.get("CXX", "clang++")) or shutil.which("g++")


def ensure_built(force: bool = False, *, frontier: bool = False, compact: bool = False) -> Path:
    """Compile the binary if it is missing or older than the source.

    The compiler writes to a unique temporary file in the build directory,
    which is then renamed onto the target.  The rename is atomic, so a
    concurrent caller (e.g. a parallel pytest worker) never runs a
    half-written binary; at worst two callers compile and the last rename
    wins.
    """
    # Both fast paths share the original permutation and CSV conventions.
    if compact:
        source, binary = COMPACT_SOURCE, COMPACT_BINARY
        inputs = (source, FRONTIER_SOURCE, SOURCE, *FRONTIER_HEADERS)
    elif frontier:
        source, binary = FRONTIER_SOURCE, FRONTIER_BINARY
        inputs = (source, SOURCE, *FRONTIER_HEADERS)
    else:
        source, binary = SOURCE, BINARY
        inputs = (source,)
    if not force and binary.exists() and binary.stat().st_mtime_ns >= max(p.stat().st_mtime_ns for p in inputs):
        return binary
    cxx = compiler()
    if cxx is None:
        raise RuntimeError("no C++ compiler found (set CXX)")
    binary.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=binary.name + ".", suffix=".tmp", dir=binary.parent)
    os.close(fd)
    try:
        subprocess.run([cxx, *COMPILE_FLAGS, "-o", tmp, str(source)], check=True)
        os.replace(tmp, binary)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return binary


def _run(args: list[str], *, frontier: bool = False, compact: bool = False) -> subprocess.CompletedProcess:
    binary = ensure_built(frontier=frontier, compact=compact)
    return subprocess.run([str(binary), *args], check=True, capture_output=True, text=True)


def _thread_args(threads: int | None) -> list[str]:
    if not threads and os.environ.get(THREADS_ENV):
        threads = int(os.environ[THREADS_ENV])
    return ["--threads", str(threads)] if threads else []


def _validate(d: int, engine: str, *, report_d3: bool = False) -> None:
    if engine not in ("frontier", "chain", "compact", "reference"):
        raise ValueError("engine must be frontier, chain, compact or reference")
    if d == 3 and report_d3:
        return
    maximum = 2**31 - 1 if engine in ("chain", "compact") else 32767
    if d < 5 or d % 2 == 0 or d > maximum:
        raise ValueError(f"distance must be odd and between 5 and {maximum}")
    elif d > 9 and engine == "reference":
        raise ValueError(f"the reference engine supports 5, 7 and 9. Use --engine frontier for d={d}")


def sweep(d: int, placements: str = "all", threads: int | None = None,
          out: str | os.PathLike | None = None, counts: str | os.PathLike | None = None,
          *, engine: str = "frontier") -> dict:
    """Verdict of every schedule (placement, pi); returns the generator's JSON summary.

    ``placements`` is ``"all"`` (954) or ``"legacy714"``.  ``out`` receives the
    valid schedules as CSV (placement_id, legacy_config_index, pi), ``counts``
    the number of valid schedules per placement. The frontier engine checks
    the single-block thresholds jointly at the requested odd distance.
    Both chain and compact use the all-distance theorem. Compact evaluates
    21 fixed suffix tests per placement, then counts compatible triples.
    Its orbit statistics are computed only when counts is supplied.
    Reference (5, 7, 9) preserves the original DP and timing fields.
    Distance 3 has no schedules and keeps its original report.
    """
    _validate(d, engine, report_d3=True)
    if d == 3:
        engine = "reference"
    thread_args = _thread_args(threads)
    if engine != "reference" and not thread_args:
        thread_args = ["--threads", "1"]
    args = ["--distance", str(d), "--placements", placements, *thread_args]
    if engine == "chain":
        args.append("--chain")
    if out:
        args += ["--out", str(out)]
    if counts:
        args += ["--counts", str(counts)]
    proc = _run(args, frontier=engine in ("chain", "frontier"), compact=engine == "compact")
    return json.loads(proc.stdout)


def min_weights(d: int, schedules, verdict_only: bool = False, threads: int | None = None,
                *, engine: str | None = None) -> tuple[list[int], dict]:
    """Capped minimum bad-set weight of each ``(placement_id, pi)``, and the generator's JSON summary.

    The default preserves the original native verifier at d <= 9 and uses
    the frontier solver above it. Chain and compact require verdict_only.
    With verdict_only a weight below d is an upper bound on the minimum.
    """
    if engine is None:
        engine = "reference" if d <= 9 else "frontier"
    _validate(d, engine)
    if engine in ("chain", "compact") and not verdict_only:
        raise ValueError(f"{engine} requires verdict_only=True for individual schedules")
    with tempfile.TemporaryDirectory() as tmp:
        schedule_csv = Path(tmp) / "in.csv"
        result_csv = Path(tmp) / "out.csv"
        schedule_csv.write_text("".join(f"{pid},{''.join(map(str, pi))}\n" for pid, pi in schedules))
        args = ["--distance", str(d), "--schedules", str(schedule_csv), "--out", str(result_csv)]
        if verdict_only:
            args.append("--verdict-only")
        if engine == "chain":
            args.append("--chain")
        proc = _run(args + _thread_args(threads), frontier=engine in ("chain", "frontier"),
                    compact=engine == "compact")
        rows = result_csv.read_text().splitlines()[1:]  # header: placement_id,pi,min_weight,preserves
    # In this mode the generator prints its summary as the last line of stderr.
    summary = json.loads(proc.stderr.strip().splitlines()[-1])
    return [int(row.split(",")[2]) for row in rows], summary


def list_placements() -> list[tuple[int, str, int]]:
    """The generator's own ``(placement id, placement, legacy pair index or -1)`` list."""
    rows = []
    for line in _run(["--list-placements"]).stdout.splitlines():
        placement_id, placement, legacy_pair = line.split(",")
        rows.append((int(placement_id), placement, int(legacy_pair)))
    return rows


def dump_code(d: int) -> tuple[int, list[tuple[int, ...]]]:
    """The generator's own ``(n, check supports)`` of the distance-d code."""
    lines = _run(["--dump-code", "--distance", str(d)]).stdout.splitlines()
    n, _n_checks = map(int, lines[0].split())
    return n, [tuple(map(int, line.split())) for line in lines[1:]]
