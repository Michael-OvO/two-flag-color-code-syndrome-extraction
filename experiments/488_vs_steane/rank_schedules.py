"""S8: rank valid D9 two-flag schedules for the 4.8.8-vs-Steane comparison.

Every valid schedule (w* = 9) decodes all combinations of at most 4 faults, so
schedules differ only from the 5-fault term on. We rank them by the one-round
5-fault failure fraction that `lut488 --sample5` estimates: random sets of 5
distinct fault columns, decoded exactly as the baseline's LUT+MIM space decoder
does. It is a ranking proxy, not a logical error rate.

The ranked set is a seeded uniform sample of the 14,592 valid schedules
(twoflag/results/d9_valid.csv.gz), fixed before any result is seen, so the
choice of the best and median schedules is reproducible.

  python rank_schedules.py make --n 200 --seed 2026 --out DIR
      writes DIR/<placement>_<pi>.json (p = 1e-3) and DIR/list.txt
  python rank_schedules.py summarize LOG [LOG ...] [--json OUT]
      parses the SAMPLE5 lines and prints the ranking, best, median and worst
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import random
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

VALID_CSV = ROOT / "twoflag" / "results" / "d9_valid.csv.gz"


def valid_schedules() -> list[tuple[str, str]]:
    from twoflag.placements import placement_string

    with gzip.open(VALID_CSV, "rt") as f:
        rows = list(csv.DictReader(f))
    return [(placement_string(int(r["placement_id"])), r["pi"]) for r in rows]


def cmd_make(args) -> int:
    from schema488 import schema

    allv = valid_schedules()
    assert len(allv) == 14592, len(allv)
    rng = random.Random(args.seed)
    chosen = rng.sample(allv, args.n)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    names = []
    for placement, pi in chosen:
        name = f"{placement}_{pi}"
        with open(out / f"{name}.json", "w") as f:
            json.dump(schema(placement, pi, args.p), f)
        names.append(name)
    (out / "list.txt").write_text("\n".join(names) + "\n")
    print(f"wrote {len(names)} schemas to {out} (seed {args.seed}, p {args.p})")
    return 0


LINE = re.compile(r"SAMPLE5 (\S+) (\d+) n=(\d+) seed=(\d+) fail=(\d+) frac=\S+ se=\S+ unresolved=(\d+)")


def cmd_summarize(args) -> int:
    rows = {}
    for log in args.logs:
        for m in LINE.finditer(Path(log).read_text()):
            placement, pi, n, seed, fail, unres = m.groups()
            key = (placement, pi)
            r = rows.setdefault(key, {"placement": placement, "pi": pi, "n": 0, "fail": 0, "unresolved": 0})
            r["n"] += int(n)
            r["fail"] += int(fail)
            r["unresolved"] += int(unres)
    ranked = sorted(rows.values(), key=lambda r: r["fail"] / r["n"])
    for r in ranked:
        f = r["fail"] / r["n"]
        r["frac"] = f
        r["se"] = (f * (1 - f) / r["n"]) ** 0.5
    if not ranked:
        print("no SAMPLE5 lines found")
        return 1
    fr = [r["frac"] for r in ranked]
    med = ranked[len(ranked) // 2]
    print(f"{len(ranked)} schedules; frac min {fr[0]:.4e} median {statistics.median(fr):.4e} max {fr[-1]:.4e}")
    for label, r in (("best", ranked[0]), ("median", med), ("worst", ranked[-1])):
        print(f"{label:6s} {r['placement']} {r['pi']}  frac {r['frac']:.4e} +- {r['se']:.1e}  (n {r['n']})")
    if args.json:
        Path(args.json).write_text(json.dumps(
            {"best": ranked[0], "median": med, "worst": ranked[-1], "ranked": ranked}, indent=1))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    mk = sub.add_parser("make")
    mk.add_argument("--n", type=int, default=200)
    mk.add_argument("--seed", type=int, default=2026)
    mk.add_argument("-p", type=float, default=1e-3)
    mk.add_argument("--out", required=True)
    sm = sub.add_parser("summarize")
    sm.add_argument("logs", nargs="+")
    sm.add_argument("--json")
    args = ap.parse_args(argv)
    return cmd_make(args) if args.cmd == "make" else cmd_summarize(args)


if __name__ == "__main__":
    raise SystemExit(main())
