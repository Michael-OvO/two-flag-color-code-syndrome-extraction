"""Command line: python -m twoflag {codes,count,check,sweep}."""
from __future__ import annotations

import argparse
import json
import sys

from . import bruteforce, cppcore
from .codes import DISTANCES, get_code, validate_code
from .legacy714 import canonical_to_legacy, legacy_pairs, legacy_to_canonical
from .permutations import N_PERMS
from .placements import all_placements
from .schedule import Schedule
from .verify import Verifier

NOT_IN_LEGACY714 = -1  # printed by `count --list` for the 240 placements the legacy encoding lacks


def cmd_codes(args) -> int:
    all_ok = True
    for d in ([args.distance] if args.distance else DISTANCES):
        report = validate_code(get_code(d))
        all_ok &= report.ok
        print(json.dumps({**report.__dict__, "ok": report.ok}))
    return 0 if all_ok else 1


def cmd_count(args) -> int:
    placements = all_placements()
    covered = set(legacy_to_canonical())
    print(json.dumps({
        "placements_canonical": len(placements),
        "legacy_pairs": len(legacy_pairs()),
        "legacy_distinct_canonical": len(covered),
        "not_covered_by_legacy": len(placements) - len(covered),
        "schedules_full": len(placements) * N_PERMS,
        "schedules_legacy": len(legacy_to_canonical()) * N_PERMS,
    }))
    if args.list:
        legacy_pair = canonical_to_legacy()
        for placement_id, placement in enumerate(placements):
            print(placement_id, placement, legacy_pair.get(placement_id, NOT_IN_LEGACY714))
    return 0


def schedule_from_args(args) -> Schedule | None:
    """The schedule named by --legacy-index or by --placement-id and --pi, if any.

    Only the digits of --pi are read, so ``0,3,1,5,2,4,7,6`` is accepted too.
    """
    if args.legacy_index is not None:
        return Schedule.from_legacy714(args.legacy_index)
    if args.placement_id is not None and args.pi:
        return Schedule.from_ids(args.placement_id, [int(c) for c in args.pi if c.isdigit()])
    return None


def cmd_check(args) -> int:
    code = get_code(args.distance)
    schedule = schedule_from_args(args)
    if code.weight8 and schedule is None:
        print("need --legacy-index or --placement-id with --pi", file=sys.stderr)
        return 2
    weight = Verifier(code).min_bad_weight(schedule)
    result = {"distance": args.distance, "min_bad_weight_capped": weight, "preserves": weight >= args.distance}
    if schedule is not None:
        result.update(placement_id=schedule.placement_id, placement=schedule.placement,
                      pi="".join(map(str, schedule.pi)), legacy_config_index=schedule.legacy714_index)
    if args.bruteforce:
        pi, placement = (schedule.pi, schedule.placement) if schedule else (None, None)
        result["bruteforce"] = bruteforce.min_bad_weight(code, pi, placement)
    print(json.dumps(result))
    return 0


def cmd_sweep(args) -> int:
    summary = cppcore.sweep(args.distance, args.placements, args.threads, args.out, args.counts)
    print(json.dumps(summary, indent=1))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m twoflag", description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)

    codes = commands.add_parser("codes", help="validate the codes (commutation, rank, k, exact distance)")
    codes.add_argument("--distance", type=int, choices=DISTANCES)
    codes.set_defaults(run=cmd_codes)

    count = commands.add_parser("count", help="placement counts (954 canonical / 714 legacy)")
    count.add_argument("--list", action="store_true", help="also list id, placement, legacy pair")
    count.set_defaults(run=cmd_count)

    check = commands.add_parser("check", help="exact verdict for one schedule (Python decomposition)")
    check.add_argument("--distance", type=int, required=True, choices=DISTANCES)
    check.add_argument("--legacy-index", type=int, help="legacy714 config index")
    check.add_argument("--placement-id", type=int)
    check.add_argument("--pi", help="data CNOT order, e.g. 03152476")
    check.add_argument("--bruteforce", action="store_true", help="also run the independent MITM checker")
    check.set_defaults(run=cmd_check)

    sweep = commands.add_parser("sweep", help="full sweep with the C++ core")
    sweep.add_argument("--distance", type=int, required=True, choices=(5, 7, 9))
    sweep.add_argument("--placements", choices=("all", "legacy714"), default="all")
    sweep.add_argument("--threads", type=int,
                       help=f"generator threads (default: ${cppcore.THREADS_ENV}, else every core)")
    sweep.add_argument("--out", help="valid list CSV (placement_id,legacy_config_index,pi)")
    sweep.add_argument("--counts", help="per-placement counts CSV")
    sweep.set_defaults(run=cmd_sweep)
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    return args.run(args)


if __name__ == "__main__":
    sys.exit(main())
