"""Compare a re-run of the d = 5, 7, 9 certification with the committed certificate.

After a change to certcheck (or to the generator) the committed results in
``certify/results`` were made by the old sources, so ``summarize`` no longer
accepts them as current (``stages_ran_on_current_sources``).  The regression
check re-runs the stages with the new sources into a scratch directory, e.g.

    python -m certify.run_certification stream --distance 5 --results-dir certify/results_regression
    ... (every stage; see certify/README.md, "Regression after a change to certcheck")
    python -m certify.run_certification summarize --results-dir certify/results_regression

and then

    python -m certify.compare_regression certify/results_regression

compares every field that states a result: counts, coverage, histograms, the
SHA-256 of each witness stream and each valid list, the SHA-256 of each shard
slice, the verdict hashes of the difference stage (both methods) and the gap
list hash with its confirmed counts (both methods), and every ``certified``
flag.  It does not compare timings, thread counts, tool versions or source
hashes (these are meant to change).  Exit status 0 means every compared field is
identical; the lines printed name each field and both values.

This script reads JSON only; it imports nothing from the generator or from
certcheck and trusts nothing but the two directories it is given.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

COMMITTED = Path(__file__).resolve().parent / "results"

# Fields of distances.<d> that state a result.
PER_DISTANCE = (
    "space", "valid", "invalid", "witnesses_verified", "coverage", "witness_size_histogram",
    "stream_bytes", "stream_sha256", "valid_list_sha256", "valid_list_sha256_matches_hashlib",
    "matches_twoflag_results", "valid_proved_by_block_method", "valid_exhaustively_verified",
    "exhaustive.nshards", "exhaustive.shards_complete_and_match_list",
    "block_method.max_distinct_nonzero_columns", "exhaustive.max_distinct_nonzero_columns",
    "methods_agree_on_every_valid_schedule", "stages_ran_on_current_sources", "certified",
)
DIFFERENCE = (
    "n", "list_sha256", "max_weights", "min_weight_histogram",
    "block_method.valid_at_max_weight_4", "block_method.bad_at_max_weight_4",
    "block_method.valid_at_max_weight_5", "block_method.bad_at_max_weight_5",
    "block_method.verdicts_sha256", "block_method.holds", "block_method.ran_on_current_sources",
    "plain_search.valid_at_max_weight_4", "plain_search.bad_at_max_weight_4",
    "plain_search.valid_at_max_weight_5", "plain_search.bad_at_max_weight_5",
    "plain_search.verdicts_sha256", "plain_search.holds", "plain_search.ran_on_current_sources",
    "methods_agree_on_every_schedule", "valid_lists_certified", "certified",
)
GAP = (
    "n", "gap_sha256", "max_weight", "lower_bound_confirmed", "holds", "ran_on_current_sources",
    "gap_list_matches_valid_lists", "plain_search_cross_check.lower_bound_confirmed",
    "plain_search_cross_check.holds", "plain_search_cross_check.ran_on_current_sources",
    "valid_lists_certified", "certified",
)
SHARD = ("distance", "shard", "nshards", "n_lines", "slice_sha256", "n_valid_confirmed", "all_valid", "certcheck_rc")

MISSING = "<missing>"


def get(record: dict, dotted: str):
    for part in dotted.split("."):
        if not isinstance(record, dict) or part not in record:
            return MISSING
        record = record[part]
    return record


def compared_fields(committed: Path, rerun: Path) -> list[tuple[str, object, object]]:
    """Every compared field as (name, committed value, re-run value)."""
    old = json.loads((committed / "certificate_summary.json").read_text())
    new = json.loads((rerun / "certificate_summary.json").read_text())
    rows = [("certified", get(old, "certified"), get(new, "certified")),
            ("counts", get(old, "counts"), get(new, "counts"))]
    for d in sorted(old["distances"], key=int):
        prefix = f"distances.{d}."
        rows += [(prefix + f, get(old, prefix + f), get(new, prefix + f)) for f in PER_DISTANCE]
    for d, name, fields in (("7", "difference_min_weight", DIFFERENCE), ("9", "gap_exact_weight", GAP)):
        prefix = f"distances.{d}.{name}."
        rows += [(prefix + f, get(old, prefix + f), get(new, prefix + f)) for f in fields]
    shards = sorted(p.name for p in (committed / "shards").glob("*.json"))
    for name in shards:
        a = json.loads((committed / "shards" / name).read_text())
        path = rerun / "shards" / name
        b = json.loads(path.read_text()) if path.exists() else {}
        rows += [(f"shards/{name}:{f}", get(a, f), get(b, f)) for f in SHARD]
    return rows


def compare(committed: Path, rerun: Path) -> tuple[bool, list[str]]:
    rows = compared_fields(committed, rerun)
    lines, ok = [], True
    for name, a, b in rows:
        same = a == b and a != MISSING
        ok &= same
        lines.append(f"{'same' if same else 'DIFFERENT'}  {name}: {json.dumps(a)}" + ("" if same else f" -> {json.dumps(b)}"))
    lines.append(f"{len(rows)} fields compared; {'all identical' if ok else 'NOT all identical'}")
    return ok, lines


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("rerun", type=Path, help="results directory of the re-run (e.g. certify/results_regression)")
    parser.add_argument("--committed", type=Path, default=COMMITTED, help="default: certify/results")
    parser.add_argument("--quiet", action="store_true", help="print only the fields that differ")
    args = parser.parse_args()
    ok, lines = compare(args.committed, args.rerun)
    for line in lines:
        if not args.quiet or not line.startswith("same"):
            print(line)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
