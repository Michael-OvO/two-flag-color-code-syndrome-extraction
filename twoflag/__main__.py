"""Command line: python -m twoflag {codes,count,check,sweep}."""
from __future__ import annotations

import argparse
import json
import sys

from .codes import DISTANCES, get_code, validate_code
from .schedule import (N_PERMS, Schedule, all_placements, canonical_to_legacy, legacy_pairs,
                       legacy_to_canonical, placement)


def cmd_codes(a) -> int:
    ok = True
    for d in ([a.distance] if a.distance else DISTANCES):
        rep = validate_code(get_code(d))
        ok &= rep.ok
        print(json.dumps({**rep.__dict__, "ok": rep.ok}))
    return 0 if ok else 1


def cmd_count(a) -> int:
    P = all_placements()
    leg = legacy_to_canonical()
    print(json.dumps({
        "placements_canonical": len(P),
        "legacy_pairs": len(legacy_pairs()),
        "legacy_distinct_canonical": len(set(leg)),
        "not_covered_by_legacy": len(P) - len(set(leg)),
        "schedules_full": len(P) * N_PERMS,
        "schedules_legacy": len(leg) * N_PERMS,
    }))
    if a.list:
        c2l = canonical_to_legacy()
        for pid, seq in enumerate(P):
            print(pid, seq, c2l.get(pid, -1))
    return 0


def _schedule(a) -> Schedule | None:
    if a.legacy_index is not None:
        return Schedule.from_legacy(a.legacy_index)
    if a.placement_id is not None and a.pi:
        return Schedule.from_ids(a.placement_id, [int(c) for c in a.pi if c.isdigit()])
    return None


def cmd_check(a) -> int:
    from .verify import Verifier

    code = get_code(a.distance)
    s = _schedule(a)
    if code.weight8 and s is None:
        print("need --legacy-index or --placement-id with --pi", file=sys.stderr)
        return 2
    V = Verifier(code)
    w = V.min_bad_weight(s)
    out = {"distance": a.distance, "min_bad_weight_capped": w, "preserves": w >= a.distance}
    if s is not None:
        out.update(placement_id=s.placement_id, placement=s.placement, pi="".join(map(str, s.pi)),
                   legacy_config_index=s.legacy_index)
    if a.bruteforce:
        from . import bruteforce
        out["bruteforce"] = bruteforce.min_bad_weight(code, s.pi if s else None, s.placement if s else None)
    print(json.dumps(out))
    return 0


def cmd_sweep(a) -> int:
    from . import cppcore

    summary = cppcore.sweep(a.distance, a.placements, a.threads, a.out, a.counts)
    print(json.dumps(summary, indent=1))
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m twoflag", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("codes", help="validate the codes (commutation, rank, k, exact distance)")
    c.add_argument("--distance", type=int, choices=DISTANCES)
    c.set_defaults(fn=cmd_codes)
    c = sub.add_parser("count", help="placement counts (954 canonical / 714 legacy)")
    c.add_argument("--list", action="store_true", help="also list id, placement, legacy pair")
    c.set_defaults(fn=cmd_count)
    c = sub.add_parser("check", help="exact verdict for one schedule (Python decomposition)")
    c.add_argument("--distance", type=int, required=True, choices=DISTANCES)
    c.add_argument("--legacy-index", type=int)
    c.add_argument("--placement-id", type=int)
    c.add_argument("--pi", help="data CNOT order, e.g. 03152476")
    c.add_argument("--bruteforce", action="store_true", help="also run the independent MITM checker")
    c.set_defaults(fn=cmd_check)
    c = sub.add_parser("sweep", help="full sweep with the C++ core")
    c.add_argument("--distance", type=int, required=True, choices=(5, 7, 9))
    c.add_argument("--placements", choices=("all", "legacy714"), default="all")
    c.add_argument("--threads", type=int)
    c.add_argument("--out", help="valid list CSV (placement_id,legacy_config_index,pi)")
    c.add_argument("--counts", help="per-placement counts CSV")
    c.set_defaults(fn=cmd_sweep)
    a = p.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
