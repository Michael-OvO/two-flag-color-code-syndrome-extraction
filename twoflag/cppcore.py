"""Build and drive the C++ fast path (``twoflag/cpp/twoflag.cpp``)."""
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


def compiler() -> str | None:
    return shutil.which(os.environ.get("CXX", "clang++")) or shutil.which("g++")


def ensure_built(force: bool = False) -> Path:
    """Compile the binary if it is missing or older than the source.

    The compiler writes to a unique temporary file in the build directory, which
    is then renamed onto ``BINARY`` (``os.replace`` is atomic on POSIX), so a
    concurrent caller (e.g. a parallel pytest worker) never runs a half-written
    binary; at worst two callers compile and the last rename wins.
    """
    if force or not BINARY.exists() or BINARY.stat().st_mtime < SOURCE.stat().st_mtime:
        cxx = compiler()
        if cxx is None:
            raise RuntimeError("no C++ compiler found (set CXX)")
        BINARY.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=BINARY.name + ".", suffix=".tmp", dir=BINARY.parent)
        os.close(fd)
        try:
            subprocess.run([cxx, "-std=c++20", "-O3", "-o", tmp, str(SOURCE)], check=True)
            os.replace(tmp, BINARY)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
    return BINARY


def _run(args: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run([str(ensure_built()), *args], check=True, capture_output=True, text=True, **kw)


def sweep(d: int, placements: str = "all", threads: int | None = None,
          out: str | os.PathLike | None = None, counts: str | os.PathLike | None = None) -> dict:
    """Full sweep over (placement) x (pi in S_8); returns the JSON summary."""
    args = ["--distance", str(d), "--placements", placements]
    if threads:
        args += ["--threads", str(threads)]
    if out:
        args += ["--out", str(out)]
    if counts:
        args += ["--counts", str(counts)]
    return json.loads(_run(args).stdout)


def min_weights(d: int, schedules, verdict_only: bool = False, threads: int | None = None) -> tuple[list[int], dict]:
    """Capped minimum bad-set weight for each (placement_id, pi) in ``schedules``."""
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "in.csv"
        dst = Path(tmp) / "out.csv"
        src.write_text("".join(f"{pid},{''.join(map(str, pi))}\n" for pid, pi in schedules))
        args = ["--distance", str(d), "--schedules", str(src), "--out", str(dst)]
        if verdict_only:
            args.append("--verdict-only")
        if threads:
            args += ["--threads", str(threads)]
        proc = _run(args)
        lines = dst.read_text().splitlines()[1:]
    return [int(line.split(",")[2]) for line in lines], json.loads(proc.stderr.strip().splitlines()[-1])


def list_placements() -> list[tuple[int, str, int]]:
    out = []
    for line in _run(["--list-placements"]).stdout.splitlines():
        a, b, c = line.split(",")
        out.append((int(a), b, int(c)))
    return out


def dump_code(d: int) -> tuple[int, list[tuple[int, ...]]]:
    lines = _run(["--dump-code", "--distance", str(d)]).stdout.splitlines()
    n, _r = map(int, lines[0].split())
    return n, [tuple(map(int, line.split())) for line in lines[1:]]
