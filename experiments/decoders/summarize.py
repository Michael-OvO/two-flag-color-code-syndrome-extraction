"""Tables from the result files: results/tables.md and results/summary.json.
Usage:  python summarize.py"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from settings import CHOSEN

RESULTS = Path(__file__).resolve().parent / "results"
ORDER = list(CHOSEN)
PRIORS = (1e-2, 1e-3, 3e-4, 1e-4, 1e-5, 1e-6, None)
VARIANT = {"own": "flags on X-type gadgets", "XZ": "flags on both types, sector detectors",
           "XZall": "flags on both types, all detectors", "XZ_X": "flags on both types, sector detectors, X basis"}


def lines(*patterns):
    seen = {}
    for file in sorted(f for pattern in patterns for f in RESULTS.glob(pattern)):
        for text in open(file):
            row = json.loads(text)
            key = (row["d"], row["variant"], row["noise"], row["label"], row["decoder"], row.get("p"), row["prior"],
                   row.get("detectors_used"), max(row.get("by_weight", "0")))
            seen[key] = row
    return list(seen.values())


def prior_name(p):
    return "uniform" if p is None else f"{p:g}"


def enumeration():
    groups = defaultdict(list)
    for row in lines("enum_*.jsonl", "relay_*.jsonl"):
        groups[row["d"], row["variant"], row["decoder"], prior_name(row["prior"]), max(row["by_weight"])].append(row)
    out = []
    for (d, variant, decoder, prior, weight), rows in groups.items():
        failing = lambda r: sum(v["failing_sets"] for v in r["by_weight"].values())
        eq1 = {r["noise"]: r for r in rows if r["label"] == "Eq1"}
        entry = dict(d=d, variant=variant, decoder=decoder, prior=prior, max_weight=int(weight),
                     schedules=len({r["label"] for r in rows}), circuits=len(rows),
                     circuits_with_zero_failures=sum(failing(r) == 0 for r in rows),
                     minimum_weight_failures=sum(sum(r["minimum_weight_failing_sets"].values()) for r in rows),
                     eq1={noise: {w: v["failing_sets"] for w, v in r["by_weight"].items()} for noise, r in eq1.items()},
                     eq1_sets={noise: {w: v["sets"] for w, v in r["by_weight"].items()} for noise, r in eq1.items()},
                     worst={w: max(r["by_weight"][w]["failing_sets"] for r in rows) for w in rows[0]["by_weight"]},
                     best={w: min(r["by_weight"][w]["failing_sets"] for r in rows) for w in rows[0]["by_weight"]},
                     give_up_syndromes=sum(v["give_up_syndromes"] for r in rows for v in r["by_weight"].values()),
                     ms=round(sum(r["ms_per_syndrome"] for r in rows) / len(rows), 3))
        out.append(entry)
    return sorted(out, key=lambda e: (e["d"], list(VARIANT).index(e["variant"]), -e["max_weight"], ORDER.index(e["decoder"]),
                                      -1 if e["prior"] == "uniform" else -float(e["prior"])))


def table_enumeration(entries):
    text = []
    for d in (5, 7):
        for variant, top in [(v, w) for v in VARIANT for w in (3, 2)]:
            rows = [e for e in entries if (e["d"], e["variant"], e["max_weight"]) == (d, variant, top)]
            if not rows:
                continue
            weights = sorted(rows[0]["worst"])
            text += [f"\n### d = {d}, {VARIANT[variant]}, sets of at most {top} faults\n",
                     "| decoder | prior p | circuits with no failing set | " + " | ".join(
                         f"Eq. (1), {n}: failing sets of {'/'.join(weights)} faults" for n in ("with idle", "without idle"))
                     + " | largest number over all circuits | ms per syndrome |", "|---|---|---|---|---|---|---|"]
            for e in rows:
                eq1 = [" / ".join(f"{e['eq1'][n][w]:,}" for w in weights) if n in e["eq1"] else "" for n in ("standard", "noidle")]
                text.append(f"| {e['decoder']} | {e['prior']} | {e['circuits_with_zero_failures']} of {e['circuits']} | {eq1[0]} | {eq1[1]} | "
                            + " / ".join(f"{e['worst'][w]:,}" for w in weights) + f" | {e['ms']} |")
    return text


def table_samples(rows):
    text = []
    groups = defaultdict(list)
    for r in rows:
        groups[r["d"], r["variant"], r["noise"], r["label"]].append(r)
    for (d, variant, noise, label), group in sorted(groups.items(), key=lambda kv: (kv[0][0], list(VARIANT).index(kv[0][1]), kv[0][2] != "standard")):
        ps = sorted({r["p"] for r in group})
        decoders = list(dict.fromkeys(r["decoder"] for r in group))
        shots = {r["p"]: r["shots"] for r in group}
        text += [f"\n### d = {d}, {VARIANT[variant]}, {'with' if noise == 'standard' else 'without'} idle errors, {label}\n",
                 "| decoder | " + " | ".join(f"p = {p:g} ({shots[p]:.0e} shots)" for p in ps) + " |", "|---|" + "---|" * len(ps)]
        for name in decoders:
            cells = []
            for p in ps:
                r = next((r for r in group if r["p"] == p and r["decoder"] == name), None)
                cells.append("" if r is None else f"{r['failures']:,}: {r['rate']:.2e} [{r['low']:.2e}, {r['high']:.2e}]")
            text.append(f"| {name} | " + " | ".join(cells) + " |")
    return text


def table_tune():
    scan = {}
    for file in sorted(RESULTS.glob("tune*.jsonl")):
        for r in map(json.loads, open(file)):
            scan.setdefault((r["decoder"], json.dumps(r["settings"])), {})[r["prior"]] = r
    text = ["| decoder, settings (rest: package default) | " + " | ".join(prior_name(p) for p in PRIORS) + " | ms per syndrome, p = 1e-4 |",
            "|---|" + "---|" * (len(PRIORS) + 1)]
    for (decoder, settings), by_prior in scan.items():
        cells = []
        for p in PRIORS:
            r = by_prior.get(p)
            singles = "" if r is None or not r["singles"]["failing_sets"] else f" (+{r['singles']['failing_sets']} single)"
            cells.append("" if r is None else f"{r['pairs']['failing_sets']:,}{singles}")
        ms = by_prior[1e-4]["ms_per_syndrome"] if 1e-4 in by_prior else ""
        text.append(f"| {decoder} {settings} | " + " | ".join(cells) + f" | {ms} |")
    return text


def table_threshold():
    rows = json.loads((RESULTS / "prior_threshold.json").read_text())
    text = ["| circuits (d = 5) | schedules | smallest p at which a pair fails, over the schedules | Eq. (1): zero up to |", "|---|---|---|---|"]
    for variant in ("own", "XZ"):
        for noise in ("standard", "noidle"):
            group = [r for r in rows if (r["variant"], r["noise"]) == (variant, noise)]
            fails = [r["failures_at"] for r in group if r["failures_at"]]
            eq1 = next(r["zero_failures_at"] for r in group if r["label"] == "Eq1")
            text.append(f"| {VARIANT[variant]}, {'with' if noise == 'standard' else 'without'} idle errors | {len(group)} | "
                        + (f"between {min(r['zero_failures_at'] for r in group):.2g} and {min(fails):.2g}" if fails else "none up to 1e-2") + f" | {eq1:.2g} |")
    return text


def table_explain():
    text = []
    for file in sorted(RESULTS.glob("explain_*.jsonl")):
        for r in map(json.loads, open(file)):
            top = max(r["failing_sets"])
            text.append(f"- **{r['decoder']}**, prior {prior_name(r['prior'])}, d = {r['d']}, `{r['variant']}`, {r['noise']}, {r['label']}: "
                        f"{r['failing_sets'][top]:,} failing sets of {top} faults, {r['wrong_syndromes']} syndromes ({r['give_ups']} give-ups). Still wrong with: "
                        + "; ".join(f"{name}: {v['wrong']}" for name, v in r["still_wrong"].items()) + ".")
    return text


def main():
    entries, samples = enumeration(), lines("sample_*.jsonl")
    text = ["# Tables (generated by summarize.py)", "\n## Settings scan: Eq. (1), d = 5, with idle errors; number of failing pairs for each prior p\n"]
    text += table_tune() + ["\n## Exact enumeration of fault sets"] + table_enumeration(entries)
    text += ["\n## Prior above which the most likely error is no longer the fewest faults (prior_threshold.py)\n"] + table_threshold()
    text += ["\n## Why the remaining failures happen (explain.py)\n"] + table_explain()
    text += ["\n## Logical error rates by sampling: failures, rate, 95 % interval"] + table_samples(samples)
    (RESULTS / "tables.md").write_text("\n".join(text) + "\n")
    (RESULTS / "summary.json").write_text(json.dumps(dict(enumeration=entries), indent=1))
    print("\n".join(text))


if __name__ == "__main__":
    main()
