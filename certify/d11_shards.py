"""The d = 11 valid claims in shards: prepare, run one shard, merge and verify.

The d = 11 question for the valid side is: is every schedule of the D9-valid
list (14,592 schedules, ``certify/results/d9_valid.txt.gz``) free of bad sets of
at most 10 faults at d = 11?  certcheck answers it per schedule with both exact
methods (block method and plain search), each run as an array of shards
(``hpc/certify_d11.sbatch``).  This module is the bookkeeping around those runs:

    python -m certify.d11_shards prepare --work-dir DIR
    python -m certify.d11_shards run   --work-dir DIR --method mitm --shard I --nshards N
    python -m certify.d11_shards merge --work-dir DIR
    python -m certify.d11_shards stream --work-dir DIR      (the other inclusion; see below)

* ``prepare`` builds certcheck, writes the list as plain text to
  ``DIR/d11/list.txt`` and records in ``DIR/d11/run_info.json`` the list's
  SHA-256 and line count, the SHA-256 of ``certify/certcheck.cpp`` and certcheck's
  self-test result.  It refuses to run if ``run_info.json`` exists with another
  list or another certcheck source (start a new work dir for a new run).
* ``run`` runs certcheck on one shard, ``--check-list DIR/d11/list.txt --shard
  I/N``, and writes ``DIR/d11/<method>/shard<I>of<N>.txt`` (certcheck's verdict
  lines) and ``.json`` (certcheck's summary line plus the exit status, wall time,
  host and the certcheck source hash at run time).  Both are written to a
  temporary name first and renamed, the ``.txt`` before the ``.json``; a shard is
  finished exactly when its ``.json`` exists.  A finished shard is skipped, so a
  task that SLURM requeues after a preemption (or that is submitted again) redoes
  only unfinished shards.  certcheck is deterministic given the list and the
  shard (its output order is the list order whatever the thread count), so a
  repeated shard prints the same lines.
* ``merge`` verifies every shard of every method against the list (see
  ``verify_method``), concatenates the verdicts in list order, and writes
  ``DIR/d11/merged.json`` and ``DIR/d11/<method>_verdicts.txt``.  The verdict
  hash is the SHA-256 of the lines ``<schedule> VALID`` / ``<schedule> BAD``
  (without the fault set), the same convention as ``verdicts_sha256`` in
  ``certify/run_certification.py``; the two methods agree on every schedule
  exactly when their verdict hashes are equal.  Exit status 0 means: every
  shard of both methods present and verified, same verdict hash, every verdict
  VALID.

What this certifies when ``merge`` exits 0: every schedule of the D9-valid list
has no bad set of at most 10 faults at d = 11, by both methods (V9 is contained
in V11).

``stream`` covers the other inclusion.  It pipes the untrusted generator
``twoflag/cpp/kdp11.cpp --distance 11 --sweep --stream`` (one line per schedule
of the 954 x 8! space: ``V`` or ``W`` and a bad set) into ``certcheck
--distance 11 --defer-exhaustive``, which verifies every witness by XOR, requires
fewer than 11 faults, checks that every schedule occurs exactly once and writes
the list of ``V`` claims.  It records ``DIR/d<d>/stream.json``.  The stream is
accepted when certcheck reports ok, coverage is complete, witnesses plus ``V``
claims fill the space, and the ``V`` list is byte for byte the reference list:
at d = 11 the prepared D9-valid list (so every schedule outside it has a
verified bad set of at most 10 faults: V11 is contained in V9); at d = 5, 7, 9
(a cross-check of the generator only) the certified list of that distance.  When
``DIR/d11/stream.json`` is accepted and ``merge`` certifies the valid side,
``merge`` also reports ``v11_equals_v9_certified``.  The stream (about 2.3 GB)
is piped, never stored.

Like the rest of ``certify``, this imports nothing from ``twoflag``.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

from certify import run_certification as rc

DISTANCE = 11
MAX_WEIGHT = DISTANCE - 1
DEFAULT_LIST = rc.DEFAULT_RESULTS / "d9_valid.txt.gz"
METHODS = rc.METHODS


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def run_dir(work_dir: Path) -> Path:
    return work_dir / "d11"


def shard_base(work_dir: Path, method: str, shard: int, nshards: int) -> Path:
    return run_dir(work_dir) / method / f"shard{shard}of{nshards}"


def read_list(path: Path) -> list[str]:
    """The non-empty lines of a list, .gz or plain (certcheck skips empty lines too)."""
    raw = gzip.decompress(path.read_bytes()) if path.suffix == ".gz" else path.read_bytes()
    return [line for line in raw.decode().splitlines() if line.strip()]


def write_atomic(path: Path, text: str) -> None:
    tmp = path.with_name(path.name + f".tmp{os.getpid()}")
    tmp.write_text(text)
    os.replace(tmp, path)


def prepare(work_dir: Path, list_path: Path, distance: int = DISTANCE) -> dict:
    rc.ensure_built()
    self_test = subprocess.run([str(rc.CERTCHECK_BIN), "--self-test"], capture_output=True, text=True)
    if self_test.returncode != 0:
        raise SystemExit(f"certcheck self-test failed:\n{self_test.stderr}")
    lines = read_list(list_path)
    text = "".join(line + "\n" for line in lines)
    info = {
        "distance": distance,
        "max_weight": distance - 1,
        "list_source": str(list_path),
        "list_lines": len(lines),
        "list_sha256": sha256_text(text),
        "certcheck_source_sha256": rc.sha256_file(rc.CERTCHECK_SRC),
        "certcheck_self_test": json.loads(self_test.stderr.strip().splitlines()[-1] if self_test.stderr.strip()
                                          else self_test.stdout.strip().splitlines()[-1]),
    }
    out = run_dir(work_dir)
    out.mkdir(parents=True, exist_ok=True)
    info_path = out / "run_info.json"
    if info_path.exists():
        old = json.loads(info_path.read_text())
        for key in ("distance", "list_sha256", "certcheck_source_sha256"):
            if old.get(key) != info[key]:
                raise SystemExit(f"{info_path} was prepared with another {key}; use a new --work-dir")
    write_atomic(out / "list.txt", text)
    write_atomic(info_path, json.dumps(info, indent=1) + "\n")
    return info


def run_shard(work_dir: Path, method: str, shard: int, nshards: int, threads: int) -> int:
    info = json.loads((run_dir(work_dir) / "run_info.json").read_text())
    if rc.sha256_file(rc.CERTCHECK_SRC) != info["certcheck_source_sha256"]:
        raise SystemExit("certify/certcheck.cpp changed since prepare; use a new --work-dir")
    rc.ensure_built()
    base = shard_base(work_dir, method, shard, nshards)
    base.parent.mkdir(parents=True, exist_ok=True)
    done = base.with_suffix(".json")
    if done.exists():
        print(f"{done} exists: shard already finished, skipped")
        return 0
    command = [str(rc.CERTCHECK_BIN), "--distance", str(info["distance"]), "--threads", str(threads),
               "--method", method, "--max-weight", str(info["max_weight"]),
               "--check-list", str(run_dir(work_dir) / "list.txt"), "--shard", f"{shard}/{nshards}"]
    t0 = time.time()
    proc = subprocess.run(command, capture_output=True, text=True)
    wall = time.time() - t0
    try:
        summary = json.loads(proc.stderr.strip().splitlines()[-1])
    except (IndexError, json.JSONDecodeError):
        summary = {}
    record = {"certcheck": summary, "certcheck_rc": proc.returncode, "wall_time_s": round(wall, 3),
              "host": socket.gethostname(), "threads": threads, "command": command[1:],
              "certcheck_source_sha256": rc.sha256_file(rc.CERTCHECK_SRC)}
    expected = summary.get("end_line", -1) - summary.get("first_line", 0)
    if proc.returncode != 0 or len(proc.stdout.splitlines()) != expected:
        failed = base.with_suffix(".failed.json")
        write_atomic(failed, json.dumps(record, indent=1) + "\n")
        print(f"certcheck failed (rc {proc.returncode}); see {failed}\n{proc.stderr}", file=sys.stderr)
        return 1
    write_atomic(base.with_suffix(".txt"), proc.stdout)
    write_atomic(done, json.dumps(record, indent=1) + "\n")
    print(json.dumps({"shard": shard, "nshards": nshards, "method": method, "n": expected, "wall_time_s": record["wall_time_s"]}))
    return 0


def verify_method(work_dir: Path, method: str, info: dict, lines: list[str]) -> dict:
    """Every shard of ``method`` against the list; returns the merged record.

    A method is complete when, for one N (the shard files must all have the
    same N), shards 0..N-1 all exist and each one
    * ran certcheck with exit status 0 at the prepared distance and bound, with
      this method, from the prepared certcheck source;
    * names shard I of N of a list with the prepared line count and SHA-256, and
      the slice [I*L/N, (I+1)*L/N), whose SHA-256 is recomputed here from list.txt;
    * printed exactly one verdict per schedule of the slice, in order, each
      ``<schedule> VALID`` or ``<schedule> BAD <faults>``.
    """
    directory = run_dir(work_dir) / method
    names = sorted(p.name for p in directory.glob("shard*of*.json") if ".failed" not in p.name) if directory.exists() else []
    problems: list[str] = []
    counts = {int(n.split("of")[1].split(".")[0]) for n in names}
    if len(counts) != 1:
        return {"complete": False, "problems": [f"shard files with N in {sorted(counts)} (need exactly one N)"]}
    (nshards,) = counts
    total = len(lines)
    digest = hashlib.sha256()
    verdicts: list[str] = []
    n_valid = n_bad = 0
    bad_sizes: dict[int, int] = {}
    tools: set[str] = set()
    wall = 0.0
    core_s = 0.0
    for shard in range(nshards):
        base = shard_base(work_dir, method, shard, nshards)
        if not base.with_suffix(".json").exists() or not base.with_suffix(".txt").exists():
            problems.append(f"shard {shard} of {nshards}: missing")
            continue
        record = json.loads(base.with_suffix(".json").read_text())
        cc = record.get("certcheck", {})
        first, end = shard * total // nshards, (shard + 1) * total // nshards
        expected = {"distance": info["distance"], "max_weight": info["max_weight"], "method": method,
                    "shard": shard, "nshards": nshards, "list_lines": total, "list_sha256": info["list_sha256"],
                    "first_line": first, "end_line": end, "n": end - first,
                    "slice_sha256": sha256_text("".join(s + "\n" for s in lines[first:end]))}
        bad = [f"{k}={cc.get(k)!r} (expected {v!r})" for k, v in expected.items() if cc.get(k) != v]
        if record.get("certcheck_rc") != 0:
            bad.append(f"certcheck_rc={record.get('certcheck_rc')}")
        if record.get("certcheck_source_sha256") != info["certcheck_source_sha256"]:
            bad.append("certcheck source differs from run_info.json")
        out = base.with_suffix(".txt").read_text().splitlines()
        if len(out) != end - first:
            bad.append(f"{len(out)} verdict lines for {end - first} schedules")
        for schedule, line in zip(lines[first:end], out):
            if line == schedule + " VALID":
                n_valid += 1
                verdicts.append(line)
                digest.update(f"{schedule} VALID\n".encode())
            elif line.startswith(schedule + " BAD "):
                n_bad += 1
                size = len(line[len(schedule) + 5:].split())
                bad_sizes[size] = bad_sizes.get(size, 0) + 1
                verdicts.append(f"{schedule} BAD")
                digest.update(f"{schedule} BAD\n".encode())
            else:
                bad.append(f"line {line!r} is not a verdict on {schedule!r}")
                break
        if bad:
            problems.append(f"shard {shard} of {nshards}: " + "; ".join(bad[:5]))
        tools.add(cc.get("tool", "?"))
        wall += record.get("wall_time_s", 0.0)
        core_s += record.get("wall_time_s", 0.0) * record.get("threads", 1)
    if len(tools) > 1:
        problems.append(f"shards ran different certcheck versions: {sorted(tools)}")
    complete = not problems and n_valid + n_bad == total
    write_atomic(run_dir(work_dir) / f"{method}_verdicts.txt", "".join(v + "\n" for v in verdicts))
    return {"complete": complete, "nshards": nshards, "n_valid": n_valid, "n_bad": n_bad,
            "bad_set_size_histogram": {str(k): bad_sizes[k] for k in sorted(bad_sizes)},
            "verdicts_sha256": digest.hexdigest() if complete else None, "tool": sorted(tools),
            "sum_wall_time_s": round(wall, 1), "core_hours": round(core_s / 3600, 2), "problems": problems[:20]}


KDP11_SRC = rc.ROOT / "twoflag" / "cpp" / "kdp11.cpp"
KDP11_BIN = rc.BUILD / "kdp11"
STREAM_TIMEOUT_S = 6 * 3600


def stream_reference(work_dir: Path, distance: int) -> tuple[str, int, str]:
    """(SHA-256, line count, source) of the list the V claims must equal."""
    if distance == DISTANCE:
        info = json.loads((run_dir(work_dir) / "run_info.json").read_text())
        return info["list_sha256"], info["list_lines"], info["list_source"]
    path = rc.DEFAULT_RESULTS / f"d{distance}_valid.txt.gz"
    text = "".join(line + "\n" for line in read_list(path))
    return sha256_text(text), text.count("\n"), str(path)


def stream(work_dir: Path, threads: int, distance: int = DISTANCE) -> dict:
    """kdp11 | certcheck --defer-exhaustive over the whole space; writes DIR/d<d>/stream.json."""
    rc.ensure_built()
    rc.compile_atomic(KDP11_SRC, KDP11_BIN)
    ref_sha, ref_lines, ref_source = stream_reference(work_dir, distance)
    out = work_dir / f"d{distance}"
    out.mkdir(parents=True, exist_ok=True)
    valid_txt = out / f"stream_valid.txt.tmp{os.getpid()}"
    producer = [str(KDP11_BIN), "--distance", str(distance), "--sweep", "--stream", "--threads", str(threads)]
    consumer = [str(rc.CERTCHECK_BIN), "--distance", str(distance), "--threads", str(threads),
                "--defer-exhaustive", "--valid-out", str(valid_txt)]
    t0 = time.time()
    gen_run, check_run = rc.run_pipeline([producer, consumer], STREAM_TIMEOUT_S)
    wall = time.time() - t0
    check = rc.last_json(check_run.stdout)
    data = valid_txt.read_bytes()
    valid_txt.unlink()
    gen_json = [json.loads(ln) for ln in gen_run.stderr.splitlines() if ln.startswith("{")]
    cov_ok = (check.get("lines") == rc.SPACE and check.get("missing") == 0 and check.get("duplicated") == 0
              and check.get("malformed_or_bad_lines") == 0)
    rec = {
        "distance": distance,
        "statement": (f"every schedule of the {rc.SPACE} outside the reference list has a verified bad set of "
                      f"fewer than {distance} faults at d = {distance}"),
        "wall_time_s": round(wall, 1),
        "threads": threads,
        "host": socket.gethostname(),
        "generator": {"source": "twoflag/cpp/kdp11.cpp", "source_sha256": rc.sha256_file(KDP11_SRC),
                      "trusted": False, "rc": gen_run.returncode, "reports": gen_json},
        "certcheck_source_sha256": rc.sha256_file(rc.CERTCHECK_SRC),
        "certcheck_rc": check_run.returncode,
        "certcheck": check,
        "valid_list_sha256_hashlib": hashlib.sha256(data).hexdigest(),
        "valid_list_lines": data.count(b"\n"),
        "reference": {"source": ref_source, "sha256": ref_sha, "lines": ref_lines},
    }
    rec["accepted"] = bool(
        gen_run.returncode == 0 and check_run.returncode == 0 and check.get("ok") is True
        and check.get("distance") == distance and check.get("exhaustive_deferred") is True and cov_ok
        and check.get("witnesses_verified", -1) + check.get("valid_claims", -1) == rc.SPACE
        and rec["valid_list_sha256_hashlib"] == check.get("valid_list_sha256") == ref_sha
        and rec["valid_list_lines"] == ref_lines == check.get("valid_claims"))
    write_atomic(out / "stream.json", json.dumps(rec, indent=1) + "\n")
    return rec


def equality_preconditions(info: dict) -> dict:
    """What "V11 = V9 certified" needs of the run itself, beyond complete and agreeing shards and an
    accepted stream: the run is at d = 11 with bound 10, and its list is the certified D9 list (hash
    taken from certify/results/certificate_summary.json, not from the run)."""
    summary = json.loads((rc.DEFAULT_RESULTS / "certificate_summary.json").read_text())
    return {"distance_is_11": info.get("distance") == 11,
            "max_weight_is_10": info.get("max_weight") == 10,
            "list_is_certified_d9_list": info.get("list_sha256") == summary["distances"]["9"]["valid_list_sha256"]}


def merge(work_dir: Path, methods=METHODS) -> dict:
    info = json.loads((run_dir(work_dir) / "run_info.json").read_text())
    lines = (run_dir(work_dir) / "list.txt").read_text().splitlines()
    if len(lines) != info["list_lines"] or sha256_text("".join(s + "\n" for s in lines)) != info["list_sha256"]:
        raise SystemExit("list.txt does not match run_info.json")
    by_method = {m: verify_method(work_dir, m, info, lines) for m in methods}
    complete = all(r["complete"] for r in by_method.values())
    hashes = {r.get("verdicts_sha256") for r in by_method.values()}
    agree = complete and len(hashes) == 1
    all_valid = bool(lines) and agree and all(r.get("n_valid") == len(lines) for r in by_method.values())
    result = {
        "statement": (f"every schedule of the list ({info['list_source']}, {len(lines)} schedules) has no bad set "
                      f"of at most {info['max_weight']} faults at d = {info['distance']}, by "
                      + " and by ".join(methods)),
        "run_info": info,
        "methods": by_method,
        "methods_agree_on_every_schedule": agree,
        "all_valid": all_valid,
        "certified": all_valid and set(methods) == set(METHODS),
    }
    stream_path = run_dir(work_dir) / "stream.json"
    if stream_path.exists():
        st = json.loads(stream_path.read_text())
        stream_ok = (st.get("accepted") is True and st.get("distance") == info["distance"]
                     and st.get("reference", {}).get("sha256") == info["list_sha256"]
                     and st.get("certcheck_source_sha256") == info["certcheck_source_sha256"])
        result["stream"] = {k: st.get(k) for k in ("accepted", "wall_time_s", "valid_list_sha256_hashlib",
                                                    "certcheck_source_sha256")} | {
            "generator_source_sha256": st.get("generator", {}).get("source_sha256"),
            "witnesses_verified": st.get("certcheck", {}).get("witnesses_verified"),
            "witness_size_histogram": st.get("certcheck", {}).get("witness_size_histogram"),
            "consistent_with_run_info": stream_ok}
        result["equality_preconditions"] = equality_preconditions(info)
        result["v11_equals_v9_certified"] = bool(result["certified"] and stream_ok
                                                 and all(result["equality_preconditions"].values()))
    write_atomic(run_dir(work_dir) / "merged.json", json.dumps(result, indent=1) + "\n")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("prepare", "run", "merge", "stream"):
        p = sub.add_parser(name)
        p.add_argument("--work-dir", type=Path, required=True)
        if name == "prepare":
            p.add_argument("--list", type=Path, default=DEFAULT_LIST, help="default: certify/results/d9_valid.txt.gz")
            p.add_argument("--distance", type=int, default=DISTANCE, help=argparse.SUPPRESS)  # tests only
        if name == "run":
            p.add_argument("--method", choices=METHODS, required=True)
            p.add_argument("--shard", type=int, required=True)
            p.add_argument("--nshards", type=int, required=True)
            p.add_argument("--threads", type=int, default=rc.threads_default())
        if name == "stream":
            p.add_argument("--threads", type=int, default=rc.threads_default())
            p.add_argument("--distance", type=int, choices=(5, 7, 9, 11), default=DISTANCE,
                           help="5, 7, 9: cross-check the generator against the certified list of that distance")
        if name == "merge":
            p.add_argument("--methods", default=",".join(METHODS), help="comma-separated (default: both)")
    args = parser.parse_args()
    if args.command == "prepare":
        print(json.dumps(prepare(args.work_dir, args.list, args.distance)))
        return 0
    if args.command == "run":
        if not 0 <= args.shard < args.nshards:
            parser.error("need 0 <= shard < nshards")
        return run_shard(args.work_dir, args.method, args.shard, args.nshards, args.threads)
    if args.command == "stream":
        rec = stream(args.work_dir, args.threads, args.distance)
        print(json.dumps({k: rec[k] for k in ("distance", "accepted", "wall_time_s", "valid_list_lines",
                                              "certcheck_rc")} | {"generator_rc": rec["generator"]["rc"]}))
        return 0 if rec["accepted"] else 1
    result = merge(args.work_dir, tuple(args.methods.split(",")))
    print(json.dumps({k: v for k, v in result.items() if k != "run_info"}, indent=1))
    return 0 if result["certified"] else 1


if __name__ == "__main__":
    sys.exit(main())
