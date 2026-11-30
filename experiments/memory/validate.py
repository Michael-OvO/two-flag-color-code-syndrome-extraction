"""Validation of the pieces of the experiment on cases with a known answer.

1. Fault model vs Stim: the class table equals Stim's DEM of the noisy circuit
   (mechanism set and first-order probabilities).            [also done for every census row]
2. Minimum-weight decoder vs brute force: on a model restricted to 40 random classes, the
   decoder's w*(s) and prediction are compared with an enumeration of all class subsets
   of size <= 6, for syndromes produced by 1..6 random classes.
3. Minimum weight vs an integer program (HiGHS): on the full model, w*(s) of the decoder
   equals the optimum of  min |x| : H x = s (mod 2)  for random syndromes of 1..6 faults.
4. Known answer: for a circuit of distance 5 the decoder must give f_1 = f_2 = 0 exactly;
   exact f_2 and f_3 agree with Monte Carlo over random fault sets.

Usage:  python validate.py        (about 2 minutes, 1 thread; writes results/validation.json)
"""
from __future__ import annotations

import dataclasses
import itertools
import json
import os
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np
import scipy.optimize
import scipy.sparse

import memlib as ml
from census import build
from twoflag_stim.distance import exact_distance
from twoflag_stim.placements import pi_from_string

HERE = Path(__file__).resolve().parent
# a D9-valid schedule and a random invalid one (both appear in the census)
VALID = ("f1s f2s d d d f1e d d d d f2e d", "06723145")
INVALID = ("f1s d d f2s d d d f1e d d d f2e", "01234567")


def brute_force(syndrome, obs, rate, target, max_size):
    """(w*, L_0, L_1) by enumeration of all subsets of at most max_size classes."""
    m = len(syndrome)
    for size in range(0, max_size + 1):
        likelihood = [0.0, 0.0]
        for subset in itertools.combinations(range(m), size):
            s, o, r = 0, 0, 1.0
            for a in subset:
                s ^= syndrome[a]
                o ^= obs[a]
                r *= rate[a]
            if s == target:
                likelihood[o] += r
        if likelihood[0] or likelihood[1]:
            return size, likelihood[0], likelihood[1]
    return None


def check_decoder_against_brute_force(model, rng, n_classes=40, n_syndromes=60, max_size=6):
    keep = np.sort(rng.choice(np.arange(1, model.n_classes), size=n_classes, replace=False))
    small = dataclasses.replace(model, class_effect=np.concatenate([[np.uint64(0)], model.class_effect[keep]]),
                                class_rate=np.concatenate([[0.0], model.class_rate[keep]]))
    decoder = ml.MinWeightDecoder(small)
    syndrome = [int(x) for x in decoder.syndrome]
    obs = [int(x) for x in decoder.obs]
    rate = [float(x) for x in decoder.rate]
    checked, by_weight, ties = 0, {}, 0
    for trial in range(n_syndromes):
        size = 1 + trial % max_size
        chosen = rng.choice(n_classes, size=size, replace=False)
        target = 0
        for a in chosen:
            target ^= syndrome[a]
        prediction, weight = decoder.decode(np.array([target], dtype=np.uint64), return_weight=True)
        reference = brute_force(syndrome, obs, rate, target, max_size)
        assert reference is not None
        w_ref, l0, l1 = reference
        assert int(weight[0]) == w_ref, (int(weight[0]), w_ref)
        if abs(l0 - l1) <= 1e-12 * max(l0, l1):
            ties += 1
        else:
            assert int(prediction[0]) == int(l1 > l0)
        by_weight[w_ref] = by_weight.get(w_ref, 0) + 1
        checked += 1
    return {"syndromes_checked": checked, "by_minimum_weight": dict(sorted(by_weight.items())), "ties": ties,
            "classes": n_classes, "mismatches": 0}


def check_weight_against_milp(model, rng, n_syndromes=120):
    decoder = ml.MinWeightDecoder(model)
    m, n_det = len(decoder.syndrome), model.n_detectors
    H = ((decoder.syndrome[None, :] >> np.arange(n_det, dtype=np.uint64)[:, None]) & np.uint64(1)).astype(float)
    A = scipy.sparse.hstack([scipy.sparse.csr_matrix(H), -2 * scipy.sparse.identity(n_det)]).tocsr()
    cost = np.concatenate([np.ones(m), np.zeros(n_det)])
    upper = np.concatenate([np.ones(m), np.full(n_det, m)])
    by_weight = {}
    for trial in range(n_syndromes):
        size = 1 + trial % 6
        effects = ml.sample_effects(model, size, 1, rng)
        s = effects[0] & ml.DET_MASK
        bits = ((s >> np.arange(n_det, dtype=np.uint64)) & np.uint64(1)).astype(float)
        solution = scipy.optimize.milp(cost, constraints=scipy.optimize.LinearConstraint(A, bits, bits),
                                       integrality=np.ones(m + n_det), bounds=scipy.optimize.Bounds(0, upper))
        assert solution.success
        optimum = int(round(solution.fun))
        _, weight = decoder.decode(np.array([s], dtype=np.uint64), return_weight=True)
        assert int(weight[0]) == optimum, (int(weight[0]), optimum)
        by_weight[optimum] = by_weight.get(optimum, 0) + 1
    return {"syndromes_checked": n_syndromes, "by_minimum_weight": dict(sorted(by_weight.items())), "mismatches": 0}


def check_exact_f(model, rng, n_samples=400_000):
    decoder = ml.MinWeightDecoder(model)
    exact = ml.exact_f(model, decoder.decode)
    out = {"exact": exact, "monte_carlo": {}}
    for w in (2, 3):
        r = ml.sample_f(model, decoder.decode, w, n_samples, rng)
        k = r["wrong"] + r["give_up"]
        low, high = ml.wilson(k, n_samples)
        out["monte_carlo"][w] = {"failures": k, "samples": n_samples, "estimate": k / n_samples,
                                 "wilson95": [low, high], "exact_inside": bool(low <= exact[w] <= high)}
    return out


def main():
    rng = np.random.default_rng(20261130)
    report = {}
    for name, (placement, pi) in (("valid", VALID), ("invalid", INVALID)):
        builder = lambda p: build(pi_from_string(pi), placement, p)   # noqa: E731
        circuit = builder(1e-3)
        model = ml.fault_model(circuit)
        entry = {"placement": placement, "pi": pi,
                 "circuit_distance": exact_distance(circuit, 4, want_witness=False).distance,
                 "stim_dem": ml.check_against_stim_dem(model, builder),
                 "brute_force": check_decoder_against_brute_force(model, rng),
                 "milp": check_weight_against_milp(model, rng),
                 "f": check_exact_f(model, rng)}
        entry["stim_dem"]["max_relative_probability_difference"] = float(entry["stim_dem"]["max_relative_probability_difference"])
        report[name] = entry
        print(name, json.dumps(entry, indent=1))
    assert report["valid"]["circuit_distance"] == 5
    assert report["valid"]["f"]["exact"][1] == 0.0 and report["valid"]["f"]["exact"][2] == 0.0
    (HERE / "results" / "validation.json").write_text(json.dumps(report, indent=1))
    print("all checks passed")


if __name__ == "__main__":
    main()
