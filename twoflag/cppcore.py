"""Build and run the C++ generator (``twoflag/cpp/twoflag.cpp``).

The binary is compiled on first use into ``twoflag/cpp/build/``.  Compiler:
``$CXX`` if it is set, else ``clang++``; ``g++`` if that one is not found.  The checker
(``certify.run_certification``) and the DEM search (``twoflag_stim.distance``)
compile their programs by the same rule, with the same flags and the same
atomic rename, each in its own few lines: the three packages do not import
one another.

Thread count: the ``threads`` argument if given, else ``$TWOFLAG_THREADS``,
else the binary's own default (every core).  The results do not depend on it.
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
COMPILE_FLAGS = ("-std=c++20", "-O3")
THREADS_ENV = "TWOFLAG_THREADS"


def compiler() -> str | None:
    return shutil.which(os.environ.get("CXX", "clang++")) or shutil.which("g++")


def ensure_built(force: bool = False) -> Path:
    """Compile the binary if it is missing or older than the source.

    The compiler writes to a unique temporary file in the build directory,
    which is then renamed onto ``BINARY``.  The rename is atomic, so a
    concurrent caller (e.g. a parallel pytest worker) never runs a
    half-written binary; at worst two callers compile and the last rename
    wins.
    """
    if not force and BINARY.exists() and BINARY.stat().st_mtime >= SOURCE.stat().st_mtime:
        return BINARY
    cxx = compiler()
    if cxx is None:
        raise RuntimeError("no C++ compiler found (set CXX)")
    BINARY.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=BINARY.name + ".", suffix=".tmp", dir=BINARY.parent)
    os.close(fd)
    try:
        subprocess.run([cxx, *COMPILE_FLAGS, "-o", tmp, str(SOURCE)], check=True)
        os.replace(tmp, BINARY)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return BINARY


def _run(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run([str(ensure_built()), *args], check=True, capture_output=True, text=True)


def _thread_args(threads: int | None) -> list[str]:
    if not threads and os.environ.get(THREADS_ENV):
        threads = int(os.environ[THREADS_ENV])
    return ["--threads", str(threads)] if threads else []


def sweep(d: int, placements: str = "all", threads: int | None = None,
          out: str | os.PathLike | None = None, counts: str | os.PathLike | None = None) -> dict:
    """Verdict of every schedule (placement, pi); returns the generator's JSON summary.

    ``placements`` is ``"all"`` (954) or ``"legacy714"``.  ``out`` receives the
    valid schedules as CSV (placement_id, legacy_config_index, pi), ``counts``
    the number of valid schedules per placement.
    """
    args = ["--distance", str(d), "--placements", placements, *_thread_args(threads)]
    if out:
        args += ["--out", str(out)]
    if counts:
        args += ["--counts", str(counts)]
    return json.loads(_run(args).stdout)


def min_weights(d: int, schedules, verdict_only: bool = False, threads: int | None = None) -> tuple[list[int], dict]:
    """Capped minimum bad-set weight of each ``(placement_id, pi)``, and the generator's JSON summary.

    With ``verdict_only`` the generator stops at the first bad set of fewer
    than d faults, so a weight below d is an upper bound rather than the minimum.
    """
    with tempfile.TemporaryDirectory() as tmp:
        schedule_csv = Path(tmp) / "in.csv"
        result_csv = Path(tmp) / "out.csv"
        schedule_csv.write_text("".join(f"{pid},{''.join(map(str, pi))}\n" for pid, pi in schedules))
        args = ["--distance", str(d), "--schedules", str(schedule_csv), "--out", str(result_csv)]
        if verdict_only:
            args.append("--verdict-only")
        proc = _run(args + _thread_args(threads))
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
