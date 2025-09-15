#!/usr/bin/env python3
"""
Exhaustive D5 search with unordered flags (overlap allowed), SQLite results, and robust checkpointing.

- Flags are unordered pairs with repetition; the two flags are interchangeable. We canonicalize to avoid duplicates.
- Exhaustive over all 8! permutations by default.
- Ken's configuration is evaluated and recorded upfront.
- Results are persisted to SQLite with a UNIQUE primary key per (flags, perm).
- Windowed checkpoints ensure resume safety without large in-memory state.

Usage (single machine):
  python d5_flag_cnot_search_unordered.py --db results/d5_unordered.sqlite3 --chunk-size 50000 --workers 32

Note: This script reuses the builder and distance computation from the repository:
  - create_circuit_with_comprehensive_config(flag_positions, cnot_ordering, error_rate)
  - compute_distance(circuit)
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
from typing import Iterator, List, Sequence, Tuple, Optional

# Ensure imports resolve when run as a script
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(os.path.dirname(CURRENT_DIR))
sys.path.append(CURRENT_DIR)         # for importing sibling analysis modules
sys.path.append(os.path.dirname(CURRENT_DIR))  # stim_analysis as module root

from d5_flag_cnot_search import create_circuit_with_comprehensive_config  # type: ignore
from circuits.base import compute_distance  # type: ignore


# -------------------------
# Ken's configuration (guaranteed to be tested and stored first)
# -------------------------
KEN_CNOT: Tuple[int, ...] = (0, 2, 4, 6, 1, 3, 5, 7)
KEN_FLAGS: Tuple[int, ...] = (0, 1, 1, 2)


# Precompute all permutations lexicographically for deterministic indexing
ALL_PERMS: List[Tuple[int, ...]] = list(itertools.permutations(range(8)))  # 40,320


# Graceful interrupt handling
_INTERRUPT = False


def _sigint_handler(_sig, _frm):
    global _INTERRUPT
    _INTERRUPT = True


signal.signal(signal.SIGINT, _sigint_handler)


# -------------------------
# Flag canonicalization (unordered flags with repetition)
# -------------------------
def _canon_pair(a: int, b: int) -> Tuple[int, int]:
    return (a, b) if a <= b else (b, a)


def canon_flag_pairs(a: int, b: int, c: int, d: int) -> Tuple[Tuple[int, int], Tuple[int, int]]:
    """Canonical form of two unordered pairs with repetition, with the two pairs also unordered."""
    p1 = _canon_pair(a, b)
    p2 = _canon_pair(c, d)
    return (p1, p2) if p1 <= p2 else (p2, p1)


def canon_flag_positions(flag_positions: Sequence[int]) -> Tuple[Tuple[int, int], Tuple[int, int]]:
    assert len(flag_positions) == 4
    return canon_flag_pairs(flag_positions[0], flag_positions[1], flag_positions[2], flag_positions[3])


def _pairs_with_repetition(gaps: Sequence[int]) -> List[Tuple[int, int]]:
    out: List[Tuple[int, int]] = []
    for i, g1 in enumerate(gaps):
        for g2 in gaps[i:]:
            out.append((g1, g2))
    return out


def enumerate_flag_canon(include_trailing_gap_8: bool = True) -> List[Tuple[Tuple[int, int], Tuple[int, int]]]:
    """Enumerate canonical unordered two-flag placements (pairs-of-pairs with repetition)."""
    gaps = list(range(9)) if include_trailing_gap_8 else list(range(8))
    pairs = _pairs_with_repetition(gaps)
    out: List[Tuple[Tuple[int, int], Tuple[int, int]]] = []
    for i, p1 in enumerate(pairs):
        for p2 in pairs[i:]:
            out.append(canon_flag_pairs(p1[0], p1[1], p2[0], p2[1]))
    return sorted(set(out))


@dataclass(frozen=True)
class CanonFlag:
    p1: Tuple[int, int]
    p2: Tuple[int, int]

    def to_ordered_four(self) -> Tuple[int, int, int, int]:
        # Choose canonical order consistently
        return (self.p1[0], self.p1[1], self.p2[0], self.p2[1])

    @staticmethod
    def from_four(flag_positions: Sequence[int]) -> "CanonFlag":
        p1, p2 = canon_flag_positions(flag_positions)
        return CanonFlag(p1, p2)

    def key(self) -> str:
        return f"F{self.p1[0]}-{self.p1[1]}__{self.p2[0]}-{self.p2[1]}"


def ken_canon_flag() -> CanonFlag:
    return CanonFlag.from_four(KEN_FLAGS)


# -------------------------
# SQLite persistence
# -------------------------
def init_db(db_path: str) -> None:
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
    with sqlite3.connect(db_path) as con:
        cur = con.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS results (
                flag_p1_a INTEGER NOT NULL,
                flag_p1_b INTEGER NOT NULL,
                flag_p2_a INTEGER NOT NULL,
                flag_p2_b INTEGER NOT NULL,
                perm TEXT NOT NULL,
                distance INTEGER,
                exec_time REAL,
                error TEXT,
                ts REAL NOT NULL,
                PRIMARY KEY (flag_p1_a, flag_p1_b, flag_p2_a, flag_p2_b, perm)
            );
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS checkpoint (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                run_params TEXT NOT NULL,
                next_index INTEGER NOT NULL,
                window_start INTEGER NOT NULL,
                window_end INTEGER NOT NULL,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            );
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS meta (
                k TEXT PRIMARY KEY,
                v TEXT NOT NULL
            );
            """
        )
        con.commit()


def write_checkpoint(con: sqlite3.Connection, params: dict, next_index: int, window_start: int, window_end: int) -> None:
    now = time.time()
    params_json = json.dumps(params, sort_keys=True)
    cur = con.cursor()
    cur.execute("SELECT 1 FROM checkpoint WHERE id=1;")
    exists = cur.fetchone() is not None
    if exists:
        cur.execute(
            """
            UPDATE checkpoint SET run_params=?, next_index=?, window_start=?, window_end=?, updated_at=?
            WHERE id=1
            """,
            (params_json, next_index, window_start, window_end, now),
        )
    else:
        cur.execute(
            """
            INSERT INTO checkpoint (id, run_params, next_index, window_start, window_end, created_at, updated_at)
            VALUES (1, ?, ?, ?, ?, ?, ?)
            """,
            (params_json, next_index, window_start, window_end, now, now),
        )
    con.commit()


def read_checkpoint(con: sqlite3.Connection) -> Optional[Tuple[dict, int, int, int]]:
    cur = con.cursor()
    cur.execute("SELECT run_params, next_index, window_start, window_end FROM checkpoint WHERE id=1;")
    row = cur.fetchone()
    if not row:
        return None
    params = json.loads(row[0])
    return params, int(row[1]), int(row[2]), int(row[3])


def upsert_result(
    con: sqlite3.Connection,
    flag: CanonFlag,
    perm: Tuple[int, ...],
    distance: int,
    exec_time: float,
    error: Optional[str],
) -> None:
    cur = con.cursor()
    cur.execute(
        """
        INSERT OR REPLACE INTO results
        (flag_p1_a, flag_p1_b, flag_p2_a, flag_p2_b, perm, distance, exec_time, error, ts)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (flag.p1[0], flag.p1[1], flag.p2[0], flag.p2[1], json.dumps(perm), distance, exec_time, error, time.time()),
    )
    con.commit()


def has_result(con: sqlite3.Connection, flag: CanonFlag, perm: Tuple[int, ...]) -> bool:
    cur = con.cursor()
    cur.execute(
        """
        SELECT 1 FROM results
        WHERE flag_p1_a=? AND flag_p1_b=? AND flag_p2_a=? AND flag_p2_b=? AND perm=? LIMIT 1
        """,
        (flag.p1[0], flag.p1[1], flag.p2[0], flag.p2[1], json.dumps(perm)),
    )
    return cur.fetchone() is not None


# -------------------------
# Exhaustive index space
# -------------------------
@dataclass(frozen=True)
class Space:
    flags: List[CanonFlag]
    perms: List[Tuple[int, ...]]

    @property
    def F(self) -> int:
        return len(self.flags)

    @property
    def P(self) -> int:
        return len(self.perms)

    @property
    def N(self) -> int:
        return self.F * self.P

    def deindex(self, idx: int) -> Tuple[CanonFlag, Tuple[int, ...]]:
        f_idx = idx // self.P
        p_idx = idx % self.P
        return self.flags[f_idx], self.perms[p_idx]


def build_space(include_gap8: bool) -> Space:
    flags_canon = [CanonFlag(*fp) for fp in enumerate_flag_canon(include_trailing_gap_8=include_gap8)]
    return Space(flags_canon, ALL_PERMS)


# -------------------------
# Worker task
# -------------------------
def eval_config_task(args: Tuple[CanonFlag, Tuple[int, ...], float]) -> Tuple[int, float, Optional[str]]:
    flag, perm, err_rate = args
    fp4 = flag.to_ordered_four()
    start = time.time()
    try:
        circuit = create_circuit_with_comprehensive_config(list(fp4), list(perm), error_rate=err_rate)
        dist = compute_distance(circuit)
        return dist, time.time() - start, None
    except Exception as e:  # pylint: disable=broad-except
        return -1, time.time() - start, str(e)


# -------------------------
# Forcing Ken upfront
# -------------------------
def force_run_ken(db_path: str, error_rate: float) -> None:
    flag = ken_canon_flag()
    perm = tuple(KEN_CNOT)
    init_db(db_path)
    with sqlite3.connect(db_path) as con:
        if has_result(con, flag, perm):
            return
    dist, exec_time, err = eval_config_task((flag, perm, error_rate))
    with sqlite3.connect(db_path) as con:
        upsert_result(con, flag, perm, dist, exec_time, err)


# -------------------------
# Main search
# -------------------------
def run_search(
    db_path: str,
    include_gap8: bool = True,
    error_rate: float = 0.001,
    chunk_size: int = 50000,
    max_workers: Optional[int] = None,
    resume: bool = True,
    force_ken: bool = True,
) -> None:
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
    init_db(db_path)

    if force_ken:
        force_run_ken(db_path, error_rate)

    space = build_space(include_gap8)
    total = space.N
    print(f"flags={space.F} perms={space.P} total={total}")

    params = {
        "include_gap8": include_gap8,
        "error_rate": error_rate,
        "chunk_size": chunk_size,
        "perm_count": space.P,
        "flag_count": space.F,
    }

    with sqlite3.connect(db_path) as con:
        ckpt = read_checkpoint(con) if resume else None

        if ckpt is None:
            next_index = 0
            window_start = 0
            window_end = min(total, chunk_size)
        else:
            saved_params, next_index, window_start, window_end = ckpt
            if json.dumps(saved_params, sort_keys=True) != json.dumps(params, sort_keys=True):
                # Start a new window but keep DB results
                next_index = 0
                window_start = 0
                window_end = min(total, chunk_size)

        while window_start < total and not _INTERRUPT:
            t0 = time.time()
            write_checkpoint(con, params, next_index, window_start, window_end)

            # Build payloads for this window
            indices = list(range(window_start, window_end))
            payloads: List[Tuple[CanonFlag, Tuple[int, ...], float]] = []
            for idx in indices:
                flag, perm = space.deindex(idx)
                payloads.append((flag, perm, error_rate))

            done = 0
            successes = 0
            failures = 0
            max_dist = -1
            sum_dist = 0
            sum_count = 0

            if payloads:
                if max_workers is None:
                    try:
                        import multiprocessing as mp  # local import to avoid overhead on import
                        computed_workers = max(mp.cpu_count() - 1, 1)
                    except Exception:  # pylint: disable=broad-except
                        computed_workers = 1
                    max_workers = min(computed_workers, 32)

                with ProcessPoolExecutor(max_workers=max_workers) as pool:
                    futures = {pool.submit(eval_config_task, pl): pl for pl in payloads}
                    for fut in as_completed(futures):
                        flag, perm, _ = futures[fut]
                        dist, exec_time, err = fut.result()
                        with sqlite3.connect(db_path) as con2:
                            upsert_result(con2, flag, perm, dist, exec_time, err)

                        done += 1
                        if err is None and dist > 0:
                            successes += 1
                            max_dist = max(max_dist, dist)
                            sum_dist += dist
                            sum_count += 1
                        else:
                            failures += 1

                        if done % 1000 == 0:
                            elapsed = time.time() - t0
                            rate = done / elapsed if elapsed > 0 else 0.0
                            eta = (len(payloads) - done) / rate if rate > 0 else float("inf")
                            mean_dist = (sum_dist / sum_count) if sum_count else 0.0
                            # All values printed are computed
                            print(
                                f"window=[{window_start},{window_end}) done={done} rate={rate:.0f}/s "
                                f"eta_min={eta/60:.1f} succ={successes} fail={failures} best={max_dist} mean={mean_dist:.2f}"
                            )

                        if _INTERRUPT:
                            break

            if _INTERRUPT:
                # Preserve window; resume will reattempt and DB will dedupe
                break

            # Advance to next window atomically
            window_start = window_end
            window_end = min(total, window_start + chunk_size)
            next_index = window_start
            write_checkpoint(con, params, next_index, window_start, window_end)

            elapsed = time.time() - t0
            print(f"window_advanced_to={window_start} elapsed_sec={elapsed:.1f}")

        # Summary (computed values only)
        cur = con.cursor()
        cur.execute("SELECT COUNT(1) FROM results;")
        total_rows = int(cur.fetchone()[0])
        cur.execute("SELECT MAX(distance) FROM results;")
        row = cur.fetchone()
        best = None if row is None else row[0]
        print(f"rows={total_rows} best_distance={best}")
        if best is not None:
            cur.execute(
                "SELECT distance, COUNT(1) FROM results WHERE distance IS NOT NULL GROUP BY distance ORDER BY distance;"
            )
            rows = cur.fetchall()
            histogram = ", ".join(f"{int(d)}:{int(c)}" for d, c in rows)
            print(f"histogram={histogram}")


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Exhaustive D5 search with unordered flags, robust checkpointing, and SQLite results."
    )
    ap.add_argument("--db", type=str, default="results/d5_unordered.sqlite3", help="SQLite DB path")
    ap.add_argument("--no-gap8", action="store_true", help="Exclude trailing gap 8")
    ap.add_argument("--error-rate", type=float, default=0.001, help="Gate error rate")
    ap.add_argument("--chunk-size", type=int, default=50000, help="Configs per chunk window")
    ap.add_argument(
        "--workers",
        type=int,
        default=None,
        help="Process pool size (default: CPUs-1, capped at 32)",
    )
    ap.add_argument("--no-resume", action="store_true", help="Ignore checkpoint and start fresh window")
    ap.add_argument("--no-force-ken", action="store_true", help="Do not force-run Ken upfront")
    args = ap.parse_args()

    run_search(
        db_path=args.db,
        include_gap8=(not args.no_gap8),
        error_rate=args.error_rate,
        chunk_size=args.chunk_size,
        max_workers=args.workers,
        resume=(not args.no_resume),
        force_ken=(not args.no_force_ken),
    )


if __name__ == "__main__":
    main()


