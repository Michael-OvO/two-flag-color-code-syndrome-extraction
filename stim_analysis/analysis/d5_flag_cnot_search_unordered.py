#!/usr/bin/env python3
"""
Exhaustive D5 search (unordered flags, overlap allowed) with:
  - Single-process DB connection
  - Batched, transactional writes
  - Robust checkpointing (window-based)
  - Clear, readable structure
  - Proper DB indexes

This script enumerates:
  - All canonical unordered flag placements (two unordered pairs with repetition)
    over gaps 0..7, and optionally gap 8 ("after last CNOT")
  - All 8! permutations of the weight-8 stabilizer data-qubit order

Each unique (flags, permutation) is tested exactly once.

Dependencies from your codebase:
  - create_circuit_with_comprehensive_config(flag_positions, cnot_ordering, error_rate)
  - compute_distance(circuit)

Usage examples:
  python d5_flag_cnot_search_unordered.py --db results/d5_gap8.sqlite3 --chunk-size 50000 --workers 32
  python d5_flag_cnot_search_unordered.py --no-gap8 --db results/d5_nogap8.sqlite3 --chunk-size 25000 --workers 16
"""

from __future__ import annotations
import argparse
import itertools
import json
import os
import signal
import sqlite3
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass
from typing import Iterable, Iterator, List, Sequence, Tuple
import re

# ---- integrate with your repo layout ----
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from d5_flag_cnot_search import create_circuit_with_comprehensive_config  # your builder
from circuits.base import compute_distance  # your distance routine
import stim  # for preflights and detector error model checks

# --------------------------------------------------------------------------------------
# Shared "Ken" configuration (import these in your test to guarantee exact consistency)
# --------------------------------------------------------------------------------------
# CNOT order maps D5_X_STABILIZERS[7] = [2,3,5,6,9,10,13,14] to [2,5,9,13,3,6,10,14]
KEN_CNOT: tuple[int, ...]  = (0, 2, 4, 6, 1, 3, 5, 7)
# Flags as gaps: (flag1_before, flag1_after, flag2_before, flag2_after)
# Here "unordered flags" is a conceptual equivalence class; we still pass a 4-tuple to the builder.
KEN_FLAGS: tuple[int, ...] = (0, 1, 1, 2)

# Precompute all permutations once (deterministic order)
ALL_PERMS: List[tuple[int, ...]] = list(itertools.permutations(range(8)))  # 40,320

# --------------------------------------------------------------------------------------
# Graceful interrupt handling
# --------------------------------------------------------------------------------------
INTERRUPT = False
def _sigint_handler(_sig, _frm):
    global INTERRUPT
    INTERRUPT = True
signal.signal(signal.SIGINT, _sigint_handler)

# --------------------------------------------------------------------------------------
# Unordered flags with overlap: canonicalization utilities
# --------------------------------------------------------------------------------------
def _canon_pair(a: int, b: int) -> tuple[int, int]:
    return (a, b) if a <= b else (b, a)

def _canon_two_pairs(p1: tuple[int, int], p2: tuple[int, int]) -> tuple[tuple[int, int], tuple[int, int]]:
    # sort pairs; then sort the pair-of-pairs
    p1 = _canon_pair(*p1)
    p2 = _canon_pair(*p2)
    return (p1, p2) if p1 <= p2 else (p2, p1)

def canon_flag_positions(flag_positions: Sequence[int]) -> tuple[tuple[int, int], tuple[int, int]]:
    """Canonicalize a 4-tuple flag position into unordered pairs (with repetition), unordered across flags."""
    assert len(flag_positions) == 4
    p1 = _canon_pair(flag_positions[0], flag_positions[1])
    p2 = _canon_pair(flag_positions[2], flag_positions[3])
    return _canon_two_pairs(p1, p2)

@dataclass(frozen=True)
class CanonFlag:
    """Canonical unordered-flag representation."""
    p1: tuple[int, int]
    p2: tuple[int, int]

    def to_ordered_four(self) -> tuple[int, int, int, int]:
        """
        Convert canonical unordered representation into the 4-gap vector
        the builder expects: (flag1_before, flag1_after, flag2_before, flag2_after).
        We simply map canonical p1 -> flag1 and p2 -> flag2 deterministically.
        """
        return (self.p1[0], self.p1[1], self.p2[0], self.p2[1])

    @staticmethod
    def from_four(flag_positions: Sequence[int]) -> "CanonFlag":
        p1, p2 = canon_flag_positions(flag_positions)
        return CanonFlag(p1, p2)

    def key(self) -> str:
        return f"F{self.p1[0]}-{self.p1[1]}__{self.p2[0]}-{self.p2[1]}"

def _pairs_with_repetition(gaps: Sequence[int]) -> list[tuple[int, int]]:
    """All unordered pairs with repetition over 'gaps' (a<=b)."""
    out = []
    for i, g1 in enumerate(gaps):
        for g2 in gaps[i:]:
            out.append((g1, g2))
    return out

def enumerate_flag_canon(include_trailing_gap_8: bool = True) -> list[CanonFlag]:
    """
    Enumerate all canonical two-pair flag placements (unordered, overlap allowed).
    Gaps are 0..7; optionally include 8 (after last CNOT).
    Returns a sorted list of CanonFlag objects without duplicates.
    """
    gaps = list(range(9)) if include_trailing_gap_8 else list(range(8))
    pairs = _pairs_with_repetition(gaps)  # 45 if include 8 else 36
    canon: set[tuple[tuple[int, int], tuple[int, int]]] = set()
    for i, p1 in enumerate(pairs):
        for p2 in pairs[i:]:  # unordered across flags (with repetition)
            canon.add(_canon_two_pairs(p1, p2))
    items = sorted(canon)
    return [CanonFlag(*fp) for fp in items]  # 1035 if include gap8 else 666

# --------------------------------------------------------------------------------------
# SQLite: schema, indices, checkpointing, batched writes
# --------------------------------------------------------------------------------------
def init_db(con: sqlite3.Connection) -> None:
    """
    Initialize tables and indices.
    One connection is held for the entire run (batched writes).
    """
    cur = con.cursor()
    cur.executescript("""
    CREATE TABLE IF NOT EXISTS results (
        flag_p1_a INTEGER NOT NULL,
        flag_p1_b INTEGER NOT NULL,
        flag_p2_a INTEGER NOT NULL,
        flag_p2_b INTEGER NOT NULL,
        perm TEXT NOT NULL,         -- JSON array string of 8 ints
        distance INTEGER,
        exec_time REAL,
        error TEXT,
        ts REAL NOT NULL,
        PRIMARY KEY (flag_p1_a, flag_p1_b, flag_p2_a, flag_p2_b, perm)
    );

    CREATE TABLE IF NOT EXISTS checkpoint (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        run_params TEXT NOT NULL,   -- JSON of parameters used for this run
        next_index INTEGER NOT NULL,
        window_start INTEGER NOT NULL,
        window_end INTEGER NOT NULL,
        created_at REAL NOT NULL,
        updated_at REAL NOT NULL
    );

    CREATE TABLE IF NOT EXISTS meta (
        k TEXT PRIMARY KEY,
        v TEXT NOT NULL
    );

    -- Helpful indices for analysis:
    CREATE INDEX IF NOT EXISTS idx_results_distance ON results(distance);
    CREATE INDEX IF NOT EXISTS idx_results_ts       ON results(ts);
    """)
    con.commit()

def write_checkpoint(con: sqlite3.Connection, params: dict, next_index: int, window_start: int, window_end: int) -> None:
    now = time.time()
    params_json = json.dumps(params, sort_keys=True)
    cur = con.cursor()
    cur.execute("SELECT 1 FROM checkpoint WHERE id=1;")
    exists = cur.fetchone() is not None
    if exists:
        cur.execute("""
            UPDATE checkpoint SET run_params=?, next_index=?, window_start=?, window_end=?, updated_at=?
            WHERE id=1
        """, (params_json, next_index, window_start, window_end, now))
    else:
        cur.execute("""
            INSERT INTO checkpoint (id, run_params, next_index, window_start, window_end, created_at, updated_at)
            VALUES (1, ?, ?, ?, ?, ?, ?)
        """, (params_json, next_index, window_start, window_end, now, now))
    con.commit()

def read_checkpoint(con: sqlite3.Connection) -> tuple[dict, int, int, int] | None:
    cur = con.cursor()
    cur.execute("SELECT run_params, next_index, window_start, window_end FROM checkpoint WHERE id=1;")
    row = cur.fetchone()
    if not row:
        return None
    params = json.loads(row[0])
    return params, int(row[1]), int(row[2]), int(row[3])

def batch_upsert_results(
    con: sqlite3.Connection,
    batch: list[tuple[int, int, int, int, str, int, float, str | None, float]]
) -> None:
    """
    Insert a batch of results in a single transaction.
    Uses INSERT OR IGNORE so re-runs don't thrash the DB.
    """
    if not batch:
        return
    cur = con.cursor()
    cur.executemany("""
        INSERT OR IGNORE INTO results
        (flag_p1_a, flag_p1_b, flag_p2_a, flag_p2_b, perm, distance, exec_time, error, ts)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, batch)
    con.commit()

def has_result(con: sqlite3.Connection, flag: CanonFlag, perm: tuple[int, ...]) -> bool:
    cur = con.cursor()
    cur.execute("""
        SELECT 1 FROM results
        WHERE flag_p1_a=? AND flag_p1_b=? AND flag_p2_a=? AND flag_p2_b=? AND perm=?
        LIMIT 1
    """, (flag.p1[0], flag.p1[1], flag.p2[0], flag.p2[1], json.dumps(list(perm))))
    return cur.fetchone() is not None

# --------------------------------------------------------------------------------------
# Evaluation (run in workers), returns data for batched write by main process
# --------------------------------------------------------------------------------------
def eval_config_task(args: tuple[CanonFlag, tuple[int, ...], float]) -> tuple[CanonFlag, tuple[int, ...], int, float, str | None]:
    """
    Evaluate a single configuration with Stim preflights.
    Returns (flag, perm, distance, exec_time, error)
    error carries short tags like STIM_CDS:/STIM_DEM:/DISTANCE_NEG1/NO_DETECTORS etc.
    """
    flag, perm, err_rate = args
    fp4 = flag.to_ordered_four()
    t0 = time.time()
    try:
        circuit = create_circuit_with_comprehensive_config(list(fp4), list(perm), error_rate=err_rate)

        # Sanity checks
        try:
            num_det = getattr(circuit, "num_detectors", 0)
            num_obs = getattr(circuit, "num_observables", 0)
        except Exception as e:  # pragma: no cover
            return flag, perm, -1, time.time() - t0, f"CIRCUIT_META:{e}"

        if num_det <= 0:
            return flag, perm, -1, time.time() - t0, "NO_DETECTORS"
        if num_obs <= 0:
            return flag, perm, -1, time.time() - t0, "NO_OBSERVABLES"

        # Stim preflight: detector sampler
        try:
            _ = circuit.compile_detector_sampler()
        except Exception as e:
            return flag, perm, -1, time.time() - t0, f"STIM_CDS:{e}"

        # Stim DEM conversion
        dem_warn = None
        try:
            _ = circuit.detector_error_model(
                decompose_errors=True,
                approximate_disjoint_errors=False
            )
        except Exception as e:
            # If it's the common "non-graphlike" case, warn and continue.
            msg = str(e)
            if "Failed to decompose errors into graphlike" in msg:
                dem_warn = "WARN:DEM_NON_GRAPHLIKE"
                # Proceed by ignoring decomposition failures.
                try:
                    _ = circuit.detector_error_model(
                        decompose_errors=True,
                        approximate_disjoint_errors=False,
                        ignore_decomposition_failures=True
                    )
                except Exception as e2:
                    # Truly fatal DEM failure
                    return flag, perm, -1, time.time() - t0, f"STIM_DEM_FATAL:{e2}"
            else:
                # Other DEM failures are treated as fatal.
                return flag, perm, -1, time.time() - t0, f"STIM_DEM:{e}"

        # Distance
        try:
            dist = compute_distance(circuit)
        except Exception as e:
            return flag, perm, -1, time.time() - t0, f"DIST_EXC:{e}"

        if dist < 0:
            # Your distance routine couldn't compute it, but the circuit passed preflights.
            # You can keep this as a fatal condition.
            return flag, perm, -1, time.time() - t0, "DISTANCE_NEG1"

        # Success. If we had a DEM warning, propagate it as a *warning*, not a fatal error.
        return flag, perm, dist, time.time() - t0, dem_warn  # dem_warn is None or 'WARN:...'

    except Exception as e:
        return flag, perm, -1, time.time() - t0, f"BUILD_EXC:{e.__class__.__name__}:{e}"


def debug_config(flag_positions: List[int], cnot_ordering: List[int], err_rate: float) -> None:
    """Build and analyze a single config with detailed Stim diagnostics."""
    print(f"DEBUG flags={flag_positions} perm={cnot_ordering}")
    
    # Create results/debug folder if it doesn't exist
    import os
    debug_dir = os.path.join("stim_analysis", "analysis", "results", "debug")
    os.makedirs(debug_dir, exist_ok=True)
    
    # Create configuration-based filename
    config_name = f"flags{flag_positions}_cnot{cnot_ordering}"
    
    try:
        circuit = create_circuit_with_comprehensive_config(flag_positions, cnot_ordering, error_rate=err_rate)
        print(f"qubits={circuit.num_qubits} detectors={circuit.num_detectors} observables={circuit.num_observables}")

        try:
            circuit.compile_detector_sampler()
            print("compile_detector_sampler=OK")
        except Exception as e:
            print(f"compile_detector_sampler=FAIL msg={e}")

        try:
            _ = circuit.detector_error_model(decompose_errors=True, approximate_disjoint_errors=False)
            print("detector_error_model=OK")
        except Exception as e:
            print(f"detector_error_model=FAIL msg={e}")
            # Try to dump a detslice SVG focusing on the referenced detector (e.g., D65)
            try:
                m = re.search(r"D(\d+)", str(e))
                if m:
                    d = int(m.group(1))
                    svg = circuit.diagram('detslice-with-ops-svg', filter_coords=[f'D{d}'])
                    detslice_path = os.path.join(debug_dir, f"{config_name}_detslice_D{d}.svg")
                    with open(detslice_path, "w") as fsvg:
                        fsvg.write(str(svg))
                    print(f"saved={detslice_path}")
            except Exception:
                pass

        try:
            dist = compute_distance(circuit)
            print(f"distance={dist}")
        except Exception as e:
            print(f"distance_exc={e}")

        # Save Stim circuit file
        stim_path = os.path.join(debug_dir, f"{config_name}.stim")
        try:
            with open(stim_path, "w") as f:
                f.write(str(circuit))
            print(f"saved={stim_path}")
        except Exception as e:
            print(f"Failed to save Stim file: {e}")

        # Generate and save timeline SVG diagram
        svg_path = os.path.join(debug_dir, f"{config_name}_timeline.svg")
        try:
            svg_diagram = circuit.diagram("timeline-svg")
            with open(svg_path, "w") as f:
                f.write(str(svg_diagram))
            print(f"saved={svg_path}")
        except Exception as e:
            print(f"Failed to save timeline SVG: {e}")

        # Generate and save detector slice SVG diagram
        detslice_svg_path = os.path.join(debug_dir, f"{config_name}_detslice.svg")
        try:
            detslice_svg = circuit.diagram("detslice-svg")
            with open(detslice_svg_path, "w") as f:
                f.write(str(detslice_svg))
            print(f"saved={detslice_svg_path}")
        except Exception as e:
            print(f"Failed to save detector slice SVG: {e}")

    except Exception as e:
        print(f"build_exc={e}")

# --------------------------------------------------------------------------------------
# Force-run Ken once (sanity)
# --------------------------------------------------------------------------------------
def force_run_ken(con: sqlite3.Connection, error_rate: float) -> None:
    flag = CanonFlag.from_four(KEN_FLAGS)
    perm = tuple(KEN_CNOT)
    if has_result(con, flag, perm):
        return
    f, p, dist, exec_time, err = eval_config_task((flag, perm, error_rate))
    row = (f.p1[0], f.p1[1], f.p2[0], f.p2[1], json.dumps(list(p)), dist, exec_time, err, time.time())
    batch_upsert_results(con, [row])

# --------------------------------------------------------------------------------------
# Build search space (flags × permutations)
# --------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Space:
    flags: list[CanonFlag]
    perms: list[tuple[int, ...]]

    @property
    def F(self) -> int: return len(self.flags)
    @property
    def P(self) -> int: return len(self.perms)
    @property
    def N(self) -> int: return self.F * self.P

    def deindex(self, idx: int) -> tuple[CanonFlag, tuple[int, ...]]:
        f_idx = idx // self.P
        p_idx = idx %  self.P
        return self.flags[f_idx], self.perms[p_idx]

def build_space(include_gap8: bool) -> Space:
    return Space(enumerate_flag_canon(include_trailing_gap_8=include_gap8), ALL_PERMS)

# --------------------------------------------------------------------------------------
# Main search loop (no sharding; single connection; batched writes)
# --------------------------------------------------------------------------------------
def run_search(
    db_path: str,
    include_gap8: bool = True,
    error_rate: float = 0.001,
    chunk_size: int = 50_000,
    batch_write_size: int = 2_000,
    max_workers: int | None = None,
    resume: bool = True,
    force_ken_first: bool = True,
    dump_bad_dir: str | None = None,
    dump_bad_limit: int = 0
) -> None:
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)

    # Keep one connection for the entire run
    with sqlite3.connect(db_path) as con:
        init_db(con)

        if force_ken_first:
            force_run_ken(con, error_rate)

        space = build_space(include_gap8)
        total = space.N
        print(f"Flags: {space.F} | Perms: {space.P} | Total: {total:,} "
              f"(~{total/1e6:.1f}M) | include_gap8={include_gap8}")

        params = {
            "include_gap8": include_gap8,
            "error_rate": error_rate,
            "chunk_size": chunk_size,
            "batch_write_size": batch_write_size,
            "perm_count": space.P,
            "flag_count": space.F
        }

        ckpt = read_checkpoint(con) if resume else None
        if ckpt is None:
            next_index = 0
            window_start = 0
            window_end = min(total, chunk_size)
        else:
            saved_params, next_index, window_start, window_end = ckpt
            if json.dumps(saved_params, sort_keys=True) != json.dumps(params, sort_keys=True):
                print("WARNING: run parameters changed since last checkpoint; starting fresh window.")
                next_index = 0
                window_start = 0
                window_end = min(total, chunk_size)

        # Setup optional bad-circuit dumping
        bad_dumped = 0
        if dump_bad_dir:
            os.makedirs(dump_bad_dir, exist_ok=True)

        while window_start < total and not INTERRUPT:
            t0 = time.time()
            write_checkpoint(con, params, next_index, window_start, window_end)

            # Prepare tasks for this window
            indices = list(range(window_start, window_end))
            payloads = [(space.deindex(i)[0], space.deindex(i)[1], error_rate) for i in indices]

            # Process with workers; buffer writes and commit in batches
            done = 0
            successes = 0
            failures = 0
            max_dist = -1
            min_pos_dist = None
            sum_dist = 0
            sum_count = 0
            write_buffer: list[tuple[int, int, int, int, str, int, float, str | None, float]] = []

            if payloads:
                if max_workers is None:
                    import multiprocessing as mp
                    max_workers = min(max(mp.cpu_count() - 1, 1), 32)

                with ProcessPoolExecutor(max_workers=max_workers) as pool:
                    futures = [pool.submit(eval_config_task, pl) for pl in payloads]
                    for fut in as_completed(futures):
                        flag, perm, dist, exec_time, err = fut.result()

                        # Accumulate into write buffer
                        write_buffer.append((
                            flag.p1[0], flag.p1[1], flag.p2[0], flag.p2[1],
                            json.dumps(list(perm)), dist, exec_time, err, time.time()
                        ))
                        if len(write_buffer) >= batch_write_size:
                            batch_upsert_results(con, write_buffer)
                            write_buffer.clear()

                        done += 1
                        is_warn = (err is not None) and err.startswith("WARN:")
                        if (err is None or is_warn) and dist > 0:
                            successes += 1
                            max_dist = max(max_dist, dist)
                            if (min_pos_dist is None) or (dist < min_pos_dist):
                                min_pos_dist = dist
                            sum_dist += dist
                            sum_count += 1
                        else:
                            failures += 1

                        # Optional: dump failing circuits for triage
                        if dump_bad_dir and err is not None and bad_dumped < dump_bad_limit:
                            try:
                                circuit_dbg = create_circuit_with_comprehensive_config(
                                    list(flag.to_ordered_four()), list(perm), error_rate=error_rate
                                )
                                base = f"distm1_{flag.p1[0]}-{flag.p1[1]}__{flag.p2[0]}-{flag.p2[1]}__{'-'.join(map(str,perm))}"
                                stim_path = os.path.join(dump_bad_dir, base + ".stim")
                                meta_path = os.path.join(dump_bad_dir, base + ".json")
                                with open(stim_path, "w") as f:
                                    f.write(str(circuit_dbg))
                                with open(meta_path, "w") as f:
                                    json.dump({
                                        "flags": list(flag.to_ordered_four()),
                                        "perm": list(perm),
                                        "error": err
                                    }, f, indent=2)
                                # Try to dump a detslice SVG if error references a detector
                                try:
                                    m = re.search(r"D(\d+)", str(err))
                                    if m:
                                        d = int(m.group(1))
                                        svg = circuit_dbg.diagram('detslice-with-ops-svg', filter_coords=[f'D{d}'])
                                        svg_path = os.path.join(dump_bad_dir, base + "_detslice.svg")
                                        with open(svg_path, "w") as fsvg:
                                            fsvg.write(str(svg))
                                except Exception:
                                    pass
                                bad_dumped += 1
                            except Exception:
                                pass

                        if done % 1000 == 0:
                            elapsed = time.time() - t0
                            rate = done / elapsed if elapsed > 0 else 0.0
                            eta = (len(payloads) - done) / rate if rate > 0 else float('inf')
                            mean_dist = (sum_dist / sum_count) if sum_count else 0.0
                            print(f"[{window_start:,}-{window_end:,}) "
                                  f"done {done:,}/{len(payloads):,} | rate {rate:.0f}/s | "
                                  f"ETA {eta/60:.1f}m | succ {successes:,} fail {failures:,} "
                                  f"| best {max_dist} worst {min_pos_dist if min_pos_dist is not None else 0} mean {mean_dist:.2f}")

                        if INTERRUPT:
                            break

            # Flush any remaining buffered writes for this window
            if write_buffer:
                batch_upsert_results(con, write_buffer)
                write_buffer.clear()

            if INTERRUPT:
                print("\nInterrupted. Window preserved in checkpoint; resume will re-attempt this window.")
                break

            # Advance window atomically
            window_start = window_end
            window_end = min(total, window_start + chunk_size)
            next_index = window_start
            write_checkpoint(con, params, next_index, window_start, window_end)

            elapsed = time.time() - t0
            print(f"Chunk [{window_start:,}/{total:,}] completed in {elapsed/60:.1f} min.")

        # Short summary
        cur = con.cursor()
        cur.execute("SELECT COUNT(1) FROM results;")
        total_rows = cur.fetchone()[0]
        cur.execute("SELECT MAX(distance) FROM results;")
        best = cur.fetchone()[0]
        cur.execute("SELECT MIN(distance) FROM results WHERE distance > 0;")
        worst = cur.fetchone()[0]
        print("\nSearch complete or interrupted.")
        print(f"DB rows: {total_rows:,} | best distance: {best} | worst distance: {worst}")
        if best is not None:
            cur.execute("""
                SELECT distance, COUNT(1) FROM results
                WHERE distance IS NOT NULL
                GROUP BY distance ORDER BY distance
            """)
            rows = cur.fetchall()
            print("Distance histogram:", ", ".join(f"{d}:{c}" for d, c in rows))

# --------------------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(
        description="Exhaustive D5 search with unordered flags, batched SQLite writes, and robust checkpointing."
    )
    ap.add_argument("--db", type=str, default="results/d5_unordered.sqlite3", help="SQLite DB path")
    ap.add_argument("--no-gap8", action="store_true", help="Exclude trailing gap 8 (after last CNOT)")
    ap.add_argument("--error-rate", type=float, default=0.001, help="Gate error rate")
    ap.add_argument("--chunk-size", type=int, default=50_000, help="Configs per chunk window")
    ap.add_argument("--batch-write-size", type=int, default=2_000, help="Rows per DB batch insert")
    ap.add_argument("--workers", type=int, default=None, help="Process pool size (default: CPUs-1, capped at 32)")
    ap.add_argument("--no-resume", action="store_true", help="Ignore checkpoint and start fresh window")
    ap.add_argument("--no-force-ken", action="store_true", help="Skip forced Ken evaluation (not recommended)")
    ap.add_argument("--dump-bad-dir", type=str, default=None, help="Folder to dump failing circuits (.stim + .json)")
    ap.add_argument("--dump-bad-limit", type=int, default=0, help="Max number of bad circuits to dump (0=off)")
    ap.add_argument("--debug-ken", action="store_true", help="Debug Ken's configuration and exit")
    ap.add_argument("--debug-config", nargs=12, type=int, metavar="N",
                    help="Debug specific config: 4 gaps then 8 permutation indices")
    args = ap.parse_args()

    # Debug modes
    if args.debug_ken:
        debug_config(list(KEN_FLAGS), list(KEN_CNOT), args.error_rate)
        return
    if args.debug_config:
        if len(args.debug_config) != 12:
            print("debug_config: need exactly 12 ints: 4 gaps + 8 perm indices")
            return
        debug_flags = args.debug_config[:4]
        debug_perm = args.debug_config[4:]
        debug_config(debug_flags, debug_perm, args.error_rate)
        return

    run_search(
        db_path=args.db,
        include_gap8=(not args.no_gap8),
        error_rate=args.error_rate,
        chunk_size=args.chunk_size,
        batch_write_size=args.batch_write_size,
        max_workers=args.workers,
        resume=(not args.no_resume),
        force_ken_first=(not args.no_force_ken),
        dump_bad_dir=args.dump_bad_dir,
        dump_bad_limit=args.dump_bad_limit
    )

if __name__ == "__main__":
    main()
