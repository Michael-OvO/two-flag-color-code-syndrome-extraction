"""Why does a decoder fail on a circuit?  Collect the syndromes that it decodes wrongly and decode only
these again: with the unpruned search for the most likely error (if that is wrong too, the prior is the
reason and not the search), with other priors and with more expensive settings of the same decoder.

Usage:  python explain.py --d 7 --variant own --label V9-0 --noise standard --decoder "Tesseract, long beam"
                          --prior 1e-5 [--procs 48] [--out results/explain.jsonl]
--label takes several labels separated by commas; --prior takes a number or 'uniform'."""
from __future__ import annotations

import argparse
import json

import numpy as np

import declib as dl
import enumerate_sets as es
from settings import CHOSEN

UNPRUNED = dict(beam=None, no_revisit=False, pqlimit=10_000_000)


def checks(decoder: str, options: dict, prior):
    """(name, decoder, options, prior) of the second runs."""
    for p in (prior, 1e-6, 1e-7, None):
        yield f"most likely error, unpruned, prior {p or 'uniform'}", "tesseract", UNPRUNED, p
    for p in (1e-6, None):
        yield f"same settings, prior {p or 'uniform'}", decoder, options, p
    if decoder == "relay":
        for n in (300, 1000):
            yield f"{n} solutions", decoder, dict(options, num_sets=3 * n, stop_nconv=n), prior
    if decoder == "tesseract":
        for beam in (10, 15, 20):
            yield f"beam {beam}", decoder, dict(options, beam=beam), prior
        yield "long beam", decoder, CHOSEN["Tesseract, long beam"]["options"], prior
    if decoder == "frontier":
        for deltas in ((40.0, 80.0), (80.0, 160.0)):
            yield f"window {deltas}, K = 65536", decoder, dict(options, deltas=deltas, K=65536), prior


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--d", type=int, required=True)
    parser.add_argument("--variant", choices=es.VARIANTS, required=True)
    parser.add_argument("--label", required=True)
    parser.add_argument("--noise", default="standard")
    parser.add_argument("--decoder", required=True, help="label of settings.CHOSEN")
    parser.add_argument("--prior", required=True)
    parser.add_argument("--procs", type=int, default=6)
    parser.add_argument("--out", default=str(dl.HERE / "results" / "explain.jsonl"))
    args = parser.parse_args()
    prior = None if args.prior == "uniform" else float(args.prior)
    c = CHOSEN[args.decoder]
    table = {s["label"]: s for s in es.schedules(args.d, "all")}
    for label in args.label.split(","):
        s = table[label]
        es.FAULTS = dl.fault_table(dl.memory_circuit(args.d, s["placement"], s["pi"], 1e-3, noise=args.noise, **es.VARIANTS[args.variant]))
        es.SETS = sets = dl.FaultSets(es.FAULTS, (args.d - 1) // 2)
        prediction, _ = es.decode_all(c["decoder"], prior, c["options"], args.procs, max(20, min(2000, len(sets.unique) // (8 * args.procs))))
        failing = {w: r["failing_sets"] for w, r in sets.count_failures(prediction).items()}
        right = {}                       # wrongly decoded syndrome -> the observable of its fault sets
        for w in sets.members:
            wrong = np.flatnonzero(prediction[sets.syndrome_id[w]] != sets.obs[w])
            for i in wrong[sets.multiplicity(sets.members[w][wrong]) > 0] if len(wrong) else ():
                assert right.setdefault(int(sets.syndrome_id[w][i]), int(sets.obs[w][i])) == sets.obs[w][i]
        ids = np.array(sorted(right), dtype=np.int64)
        truth = np.array([right[i] for i in ids], dtype=np.int8)
        row = dict(label=label, d=args.d, variant=args.variant, noise=args.noise, decoder=args.decoder, prior=prior,
                   failing_sets=failing, wrong_syndromes=len(ids), give_ups=int((prediction[ids] == dl.GIVE_UP).sum()), still_wrong={})
        everything = sets.unique
        sets.unique = everything[ids]    # the workers decode sets.unique
        for name, decoder, options, p in checks(c["decoder"], c["options"], prior) if len(ids) else ():
            again, ms = es.decode_all(decoder, p, options, min(args.procs, len(ids)), 1)
            row["still_wrong"][name] = dict(wrong=int((again != truth).sum()), give_ups=int((again == dl.GIVE_UP).sum()), ms=round(ms, 1))
        sets.unique = everything
        with open(args.out, "a") as handle:
            handle.write(json.dumps(row) + "\n")
        print(label, args.variant, args.noise, args.decoder, prior, failing, f"{len(ids)} syndromes, {row['give_ups']} give-ups", flush=True)
        for name, r in row["still_wrong"].items():
            print(f"    {name:55s} still wrong {r['wrong']:4d}  (give-ups {r['give_ups']}, {r['ms']} ms)", flush=True)


if __name__ == "__main__":
    main()
