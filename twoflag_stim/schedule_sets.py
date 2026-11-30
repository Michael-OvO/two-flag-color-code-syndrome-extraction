"""The schedule sets of the confirmation campaigns and the distance predicted for each schedule.

A schedule is a row ``(placement id, legacy-714 config index or None, pi string)``, the
row format of ``twoflag/results/d*_valid.csv.gz``.  ``build_set`` returns the rows of a
named set together with the circuit distance that the canonical kappa-table verifier
(``twoflag``) predicts for each of them.  ``twoflag`` appears here only as the thing
being checked: its valid lists are read, and its C++ verifier supplies the predicted
weights of random schedules.
"""
from __future__ import annotations

import csv
import gzip
import random
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from .placements import (N_PERMUTATIONS, legacy714_placement_ids, lehmer_unrank, pi_from_string,
                         placement_strings)

REPO_ROOT = Path(__file__).resolve().parent.parent
VALID_LISTS_DIR = REPO_ROOT / "twoflag" / "results"

Row = tuple[int, int | None, str]


@dataclass(frozen=True)
class ScheduleSet:
    summary: str
    code_distance: int                       # distance d of the code the circuits are built for
    valid_list: int | None = None            # rows come from d<valid_list>_valid.csv.gz; None: random rows
    default_sample_size: int | None = None   # None: the whole valid list
    # Predicted distance of a row that is not in d<code_distance>_valid.csv.gz.  Only needed
    # when valid_list != code_distance.
    predicted_if_not_valid: int | None = None


SETS = {
    "d7valid@7": ScheduleSet("all D7-valid schedules at d = 7", 7, valid_list=7),
    # Every D7-valid schedule that is not D9-valid has minimum bad-set weight 8 at d = 9.
    "d7valid@9": ScheduleSet("all D7-valid schedules at d = 9; predicted 9 if the schedule is also "
                             "D9-valid, else 8", 9, valid_list=7, predicted_if_not_valid=8),
    "d9valid@9": ScheduleSet("all D9-valid schedules at d = 9", 9, valid_list=9),
    "d5valid@5": ScheduleSet("stratified sample of the D5-valid schedules covering every placement "
                             "that has one (all 212), at d = 5", 5, valid_list=5, default_sample_size=20000),
    "d5rand@5": ScheduleSet("uniformly random (placement, pi) over the 954 x 8! space at d = 5; predicted: "
                            "the exact minimum bad-set weight (capped at 5) of the twoflag C++ verifier",
                            5, default_sample_size=20000),
    "d7rand@7": ScheduleSet("the same at d = 7", 7, default_sample_size=2000),
}


# ------------------------------------------------------------------ valid lists
def load_valid(d: int) -> list[Row]:
    """The rows of d{d}_valid.csv.gz."""
    with gzip.open(VALID_LISTS_DIR / f"d{d}_valid.csv.gz", "rt") as f:
        reader = csv.reader(f)
        assert next(reader) == ["placement_id", "legacy_config_index", "pi"]
        return [(int(placement), int(config) if config else None, pi) for placement, config, pi in reader]


def check_valid_mapping(rows: list[Row]) -> dict:
    """Check the placement-id convention of a valid list against the legacy-714 encoding.

    For every row with a legacy config index, the placement id (index into our own
    ASCII-sorted canonical string list) must equal the id of the legacy triple, and pi
    must equal the Lehmer unranking of the index.  Returns counts and mismatches.
    """
    legacy_ids = legacy714_placement_ids()
    n_legacy_rows, bad = 0, []
    for placement, config, pi in rows:
        if not 0 <= placement < len(placement_strings()):
            bad.append((placement, config, pi, "placement id out of range"))
            continue
        pi_from_string(pi)
        if config is None:
            continue
        n_legacy_rows += 1
        triple_index, pi_rank = divmod(config, N_PERMUTATIONS)
        if legacy_ids[triple_index] != placement or "".join(map(str, lehmer_unrank(pi_rank))) != pi:
            bad.append((placement, config, pi, "legacy mismatch"))
    return {"rows": len(rows), "legacy_rows_checked": n_legacy_rows, "mismatches": bad[:20],
            "n_mismatches": len(bad),
            "placements": len({row[0] for row in rows}),
            "legacy_ids_in_714": len(set(legacy_ids)) == 714}


# ------------------------------------------------------------------ sampling
def stratified_sample(rows: list[Row], n: int, seed: int) -> list[Row]:
    """At least ceil(n / #placements) rows of every placement (all if fewer), then
    topped up uniformly at random to n rows."""
    rng = random.Random(seed)
    rows_of_placement = defaultdict(list)
    for row in rows:
        rows_of_placement[row[0]].append(row)
    per_placement = -(-n // len(rows_of_placement))
    chosen = []
    for placement in sorted(rows_of_placement):
        group = rows_of_placement[placement]
        chosen += group if len(group) <= per_placement else rng.sample(group, per_placement)
    taken = set(chosen)
    rest = [row for row in rows if row not in taken]
    if len(chosen) < n:
        chosen += rng.sample(rest, n - len(chosen))
    return chosen


def random_schedules(n: int, seed: int) -> list[Row]:
    """n uniformly random (placement, pi).  The first rows do not depend on n."""
    rng = random.Random(seed)
    rows = []
    for _ in range(n):
        pi = list(range(8))
        rng.shuffle(pi)
        rows.append((rng.randrange(len(placement_strings())), None, "".join(map(str, pi))))
    return rows


def random_subset(rows: list, n: int, seed: int) -> list:
    """n of the rows, chosen at random, in their original order."""
    indices = sorted(random.Random(seed).sample(range(len(rows)), n))
    return [rows[i] for i in indices]


# ------------------------------------------------------------------ predicted distances
def twoflag_reference(d: int, rows: list[Row]) -> list[int]:
    """Capped exact minimum bad-set weight from the canonical twoflag C++ verifier."""
    sys.path.insert(0, str(REPO_ROOT))
    from twoflag.cppcore import min_weights  # imported only here: the thing being checked
    weights, _ = min_weights(d, [(placement, pi_from_string(pi)) for placement, _, pi in rows])
    return [int(w) for w in weights]


def build_set(name: str, limit: int | None, seed: int) -> tuple[int, list[Row], list[int], dict | None]:
    """Return (code distance, rows, predicted distance per row, mapping check of the
    full valid list the rows were drawn from, if any).

    ``limit`` is the sample size of the sampled sets (default: their default sample
    size) and a seeded random subset of the sets that are a whole valid list.
    """
    if name not in SETS:
        raise ValueError(f"unknown set {name!r}")
    spec = SETS[name]
    d = spec.code_distance
    if spec.valid_list is None:
        rows = random_schedules(limit or spec.default_sample_size, seed)
        return d, rows, twoflag_reference(d, rows), None

    rows = load_valid(spec.valid_list)
    mapping = check_valid_mapping(rows)
    if mapping["n_mismatches"]:
        raise SystemExit(f"placement mapping check failed: {mapping['mismatches'][:3]}")
    if spec.default_sample_size is not None:
        rows = stratified_sample(rows, limit or spec.default_sample_size, seed)
    elif limit is not None and limit < len(rows):
        rows = random_subset(rows, limit, seed)
    if spec.valid_list == d:
        predicted = [d] * len(rows)
    else:
        valid_at_d = {(placement, pi) for placement, _, pi in load_valid(d)}
        predicted = [d if (placement, pi) in valid_at_d else spec.predicted_if_not_valid
                     for placement, _, pi in rows]
    return d, rows, predicted, mapping
