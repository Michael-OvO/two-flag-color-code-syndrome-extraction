"""Command line: python -m twoflag {codes,count,check,sweep}."""
from __future__ import annotations

import argparse
import json
import sys
from typing import TYPE_CHECKING

from . import DENSE_DISTANCES, cppcore

if TYPE_CHECKING:
    from .schedule import Schedule

NOT_IN_LEGACY714 = -1  # printed by `count --list` for the 240 placements the legacy encoding lacks


def cmd_codes(args) -> int:
    from .codes import get_code, validate_code

    all_ok = True
    for d in ([args.distance] if args.distance else DENSE_DISTANCES):
        report = validate_code(get_code(d))
        all_ok &= report.ok
        print(json.dumps({**report.__dict__, "ok": report.ok}))
    return 0 if all_ok else 1


def cmd_count(args) -> int:
    from .legacy714 import canonical_to_legacy, legacy_pairs, legacy_to_canonical
    from .permutations import N_PERMS
    from .placements import all_placements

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
    from .schedule import N_PERMS, Schedule, all_placements, legacy_pairs

    if args.legacy_index is not None:
        if not 0 <= args.legacy_index < len(legacy_pairs()) * N_PERMS:
            raise ValueError("legacy index out of range")
        return Schedule.from_legacy714(args.legacy_index)
    if args.placement_id is not None and args.pi:
        if not 0 <= args.placement_id < len(all_placements()):
            raise ValueError("placement id out of range")
        return Schedule.from_ids(args.placement_id, [int(c) for c in args.pi if c.isdigit()])
    return None


def cmd_check(args) -> int:
    d = args.distance
    if d < 3 or d % 2 == 0:
        print("check requires an odd distance of at least 3", file=sys.stderr)
        return 2
    if args.bruteforce and d not in DENSE_DISTANCES:
        print("bruteforce supports d = 3, 5, 7 and 9", file=sys.stderr)
        return 2
    engine = args.engine or ("python" if d in DENSE_DISTANCES else "frontier")
    if engine == "python" and d not in DENSE_DISTANCES:
        print("choose frontier for exact high-distance weights or chain for verdicts", file=sys.stderr)
        return 2
    try:
        schedule = schedule_from_args(args)
        if d > 3 and schedule is None:
            raise ValueError("need --legacy-index or --placement-id with --pi")
        result = {"distance": d}
        if schedule is not None:
            result.update(placement_id=schedule.placement_id, placement=schedule.placement,
                          pi="".join(map(str, schedule.pi)), legacy_config_index=schedule.legacy714_index)
        if d == 3 or engine == "python":
            from .verify import Verifier

            weight = Verifier.for_distance(d).min_bad_weight(schedule)
        elif engine in ("chain", "compact"):
            from .linear_witness import find_witness

            witness = find_witness(d, schedule.placement, result["pi"], compact=engine == "compact")
            weight = d if witness is None else witness.weight
            if witness is not None:
                result.update(witness_weight=weight, block=[witness.a, witness.b],
                              pattern=witness.pattern, shape=witness.shape)
        else:
            values, _ = cppcore.min_weights(d, [(schedule.placement_id, schedule.pi)], engine=engine)
            weight = values[0]
    except (IndexError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 2
    result["preserves"] = weight >= d
    if engine not in ("chain", "compact") or weight == d:
        result["min_bad_weight_capped"] = weight
    if args.bruteforce:
        from . import bruteforce
        from .codes import get_code

        pi, placement = (schedule.pi, schedule.placement) if schedule else (None, None)
        result["bruteforce"] = bruteforce.min_bad_weight(get_code(d), pi, placement)
    print(json.dumps(result))
    return 0


def cmd_sweep(args) -> int:
    if args.distance < 5:
        print("sweep requires an odd distance of at least 5", file=sys.stderr)
        return 2
    try:
        summary = cppcore.sweep(args.distance, args.placements, args.threads, args.out, args.counts,
                                engine=args.engine)
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 2
    print(json.dumps(summary, indent=1))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m twoflag", description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)

    codes = commands.add_parser("codes", help="validate the codes (commutation, rank, k, exact distance)")
    codes.add_argument("--distance", type=int, choices=DENSE_DISTANCES)
    codes.set_defaults(run=cmd_codes)

    count = commands.add_parser("count", help="placement counts (954 canonical / 714 legacy)")
    count.add_argument("--list", action="store_true", help="also list id, placement, legacy pair")
    count.set_defaults(run=cmd_count)

    check = commands.add_parser("check", help="check one schedule")
    check.add_argument("--distance", type=int, required=True, help="odd code distance, at least 3")
    check.add_argument("--engine", choices=("python", "frontier", "chain", "compact"),
                       help="exact minimum via Python (default d <= 9) or frontier (default d >= 11), "
                            "or a single-block witness bound via chain (best) or compact (first among 21)")
    check.add_argument("--legacy-index", type=int, help="legacy714 config index")
    check.add_argument("--placement-id", type=int)
    check.add_argument("--pi", help="data CNOT order, e.g. 03152476")
    check.add_argument("--bruteforce", action="store_true", help="also run the independent MITM checker")
    check.set_defaults(run=cmd_check)

    sweep = commands.add_parser("sweep", help="full sweep with the C++ core")
    sweep.add_argument("--distance", type=int, required=True, help="odd code distance, at least 5")
    sweep.add_argument("--engine", choices=("frontier", "chain", "compact", "reference"), default="frontier",
                       help="explicit patch (default), chain proof, compact 21-test sweep, or reference DP (d <= 9)")
    sweep.add_argument("--placements", choices=("all", "legacy714"), default="all")
    sweep.add_argument("--threads", type=int,
                       help=f"generator threads (default: ${cppcore.THREADS_ENV}, else 1 for fast sweeps, all cores for reference)")
    sweep.add_argument("--out", help="valid list CSV (placement_id,legacy_config_index,pi)")
    sweep.add_argument("--counts", help="per-placement counts CSV")
    sweep.set_defaults(run=cmd_sweep)
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    return args.run(args)


if __name__ == "__main__":
    sys.exit(main())
