"""Is a failure of (Guided) Frontier due to its criterion?  Frontier returns the most likely *class* of
errors: it compares the total probability of all errors with and without a logical flip, not the most
likely error of each kind.  This script collects the syndromes that the decoder gets wrong and computes
both totals exactly for all errors of at most six fault classes, by meet in the middle.  If the totals
favour the decoder's answer, the decoder did what it is made for and a wider search cannot help.

Usage:  python class_sum.py --variant own [--decoder "Guided Frontier"] [--prior 1e-5] [--procs 6] [--out FILE]
Circuit: Eq. (1), d = 7, with idle errors (at most 63 detectors are needed)."""
from __future__ import annotations

import argparse
import json
from itertools import combinations

import numpy as np

import declib as dl
import enumerate_sets as es
from settings import CHOSEN

FLIP = np.uint64(1) << np.uint64(63)      # the observable is stored as bit 63 of the syndrome


class ClassSums:
    """Sets of 1, 2 and 3 different fault classes with their effect and their odds."""

    def __init__(self, faults: dl.Faults, prior: float):
        assert faults.n_detectors <= 63
        q = faults.rate * prior
        key = dl.pack(faults.detectors)[:, 0] | (faults.observable.astype(np.uint64) << np.uint64(63))
        keep = np.flatnonzero(key != 0)   # without the trivial class
        self.none = float(np.log1p(-q[keep]).sum())
        key, odds = key[keep], (q / (1 - q))[keep]
        self.sets = {}
        for w in (1, 2, 3):
            members = np.array(list(combinations(range(len(key)), w)), dtype=np.int16)
            k, o = key[members[:, 0]].copy(), odds[members[:, 0]].copy()
            for j in range(1, w):
                k ^= key[members[:, j]]
                o *= odds[members[:, j]]
            order = np.argsort(k)
            self.sets[w] = members[order], k[order], o[order]

    def join(self, a: int, b: int, target: np.uint64) -> float:
        """Sum over pairs (a-set, b-set) without a common class whose effects add up to the target."""
        members_a, key_a, odds_a = self.sets[a]
        members_b, key_b, odds_b = self.sets[b]
        wanted = key_a ^ target
        left, right = np.searchsorted(key_b, wanted, "left"), np.searchsorted(key_b, wanted, "right")
        n = right - left
        i = np.repeat(np.arange(len(key_a)), n)
        j = np.repeat(left, n) + np.arange(len(i)) - np.repeat(np.cumsum(n) - n, n)
        apart = np.ones(len(i), dtype=bool)
        for x in range(a):
            for y in range(b):
                apart &= members_a[i, x] != members_b[j, y]
        return float((odds_a[i] * odds_b[j])[apart].sum())

    def total(self, target: np.uint64) -> list:
        """Total odds of the errors with this effect that have 1, ..., 6 classes."""
        direct = []
        for w in (1, 2, 3):
            _, key, odds = self.sets[w]
            direct.append(float(odds[np.searchsorted(key, target, "left"): np.searchsorted(key, target, "right")].sum()))
        # every set is found once for each ordered way to split it: 4 = 2 + 2, 5 = 3 + 2, 6 = 3 + 3
        return direct + [self.join(2, 2, target) / 6, self.join(3, 2, target) / 10, self.join(3, 3, target) / 20]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--variant", choices=("own", "XZ"), required=True)
    parser.add_argument("--decoder", default="Guided Frontier")
    parser.add_argument("--prior", type=float, default=1e-5)
    parser.add_argument("--procs", type=int, default=6)
    parser.add_argument("--out", default=str(dl.HERE / "results" / "class_sum.jsonl"))
    args = parser.parse_args()
    c = CHOSEN[args.decoder]
    es.FAULTS = faults = dl.fault_table(dl.memory_circuit(7, **dl.EQ1, p=1e-3, noise="standard", **es.VARIANTS[args.variant]))
    es.SETS = sets = dl.FaultSets(faults, 3)
    print(len(sets.unique), "syndromes", flush=True)
    prediction, _ = es.decode_all(c["decoder"], args.prior, c["options"], args.procs, 2000)
    print("failing sets", {w: r["failing_sets"] for w, r in sets.count_failures(prediction).items()}, flush=True)
    truth = {}                            # wrongly decoded syndrome -> the observable of its fault sets
    for w in sets.members:
        wrong = np.flatnonzero(prediction[sets.syndrome_id[w]] != sets.obs[w])
        for i in wrong[sets.multiplicity(sets.members[w][wrong]) > 0] if len(wrong) else ():
            truth[int(sets.syndrome_id[w][i])] = int(sets.obs[w][i])
    sums = ClassSums(faults, args.prior)
    wide = dl.make("frontier", faults, args.prior, **CHOSEN["Guided Frontier, wider window"]["options"])
    with open(args.out, "a") as handle:
        for i, o in sorted(truth.items()):
            s = sets.unique[i, 0]
            odds = [sums.total(s), sums.total(s | FLIP)]
            row = dict(d=7, variant=args.variant, noise="standard", label="Eq1", decoder=args.decoder, prior=args.prior,
                       syndrome=int(s), observable_of_the_fault_sets=o, decoder_says=int(prediction[i]),
                       wider_window_says=int(wide.decode(dl.unpack(sets.unique[i:i + 1], faults.n_detectors))[0]),
                       odds_by_weight=dict(right=odds[o], wrong=odds[1 - o]),
                       wrong_over_right=sum(odds[1 - o]) / sum(odds[o]))
            handle.write(json.dumps(row) + "\n")
            print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main()
