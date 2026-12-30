"""Verify the T6 obstructions with explicit Stim detectors in both memory bases.

Compile each fault set as unit-probability correlated errors on the indicated
physical locations. Reject any nondeterministic ideal detector or observable.
Compare the net sign changes from the detector error model with the prediction.
"""

import argparse
from collections import Counter

import stim
from crossing_all_d import SHAPES, build, check_prices, need

DUAL = {"CX": "CX", "R": "RX", "RX": "R", "M": "MX", "MX": "M"}


def instrument(case, dual=False, ideal=False):
    ops, injected, logical, rows = case
    data = 2 * len(rows) + 1
    need(len(logical) == len(injected) + 1, "logical and fault size")
    lines = []
    readout = []
    checks = []
    detectors = 0
    pauli = "Z" if dual else "X"
    for loc, (name, qs, key) in enumerate(ops):
        target = qs[::-1] if dual and name == "CX" else qs
        gate = DUAL[name] if dual else name
        fault = ""
        if not ideal and loc in injected:
            need(set(injected[loc]) <= set(qs), "out-of-location error")
            fault = "E(1) " + " ".join(pauli + str(q) for q in injected[loc])
        if fault and name in ("M", "MX"):
            lines.append(fault)
        lines.append(gate + " " + " ".join(map(str, target)))
        if fault and name not in ("M", "MX"):
            lines.append(fault)
        if key in ("check", "flag"):
            if key == "check":
                checks.append(detectors)
            lines.append("DETECTOR rec[-1]")
            detectors += 1
        if key == "readout":
            readout.extend(qs)
    need(readout == list(range(data)) and len(checks) == 2 * len(rows), "readout")
    need(all(key == "readout" for _, _, key in ops[-data:]), "nonterminal readout")
    records = [f"rec[{q-data}]" for q in range(data)]
    for row in rows:
        lines.append("DETECTOR " + " ".join(records[q] for q in row))
    lines.append("OBSERVABLE_INCLUDE(0) " + " ".join(records))
    return stim.Circuit("\n".join(lines)), checks


def signs(circuit):
    model = circuit.detector_error_model(allow_gauge_detectors=False).flattened()
    need(model.num_observables == 1, "observable")
    toggled = set()
    for effect in model:
        if effect.type != "error":
            continue
        need(effect.args_copy() == [1.0], "nondeterministic mechanism")
        for target in effect.targets_copy():
            need(not target.is_separator(), "unexpected decomposition")
            toggled.symmetric_difference_update([str(target)])
    return toggled


def check(case, dual, control, also_ideal):
    circuit, checks = instrument(case, dual=dual)
    if also_ideal:
        need(not signs(instrument(case, dual=dual, ideal=True)[0]), "ideal signature")
    actual = signs(circuit)
    # In a control the target is measured first among all faces. The failed
    # check is the same face in round one because the full pulse is visible.
    # All flags and final checks vanish.
    expected = {"L0", "D" + str(checks[0])} if control else {"L0"}
    need(actual == expected, ("signature", dual, control, actual, expected))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-d", type=int, default=11)
    parser.add_argument("--all-k", action="store_true")
    args = parser.parse_args()
    need(args.max_d >= 5 and args.max_d % 2 == 1, "odd maximum distance at least five")
    check_prices()
    print("Stim", stim.__version__)
    try:
        signs(stim.Circuit("RX 0\nM 0\nDETECTOR rec[-1]\nOBSERVABLE_INCLUDE(0) rec[-1]"))
    except ValueError as exc:
        need("non-deterministic" in str(exc), "unexpected error in negative control")
    else:
        raise AssertionError("a nondeterministic detector escaped")
    for L in range(1, (args.max_d-3)//2+1):
        counts = Counter()
        for i in range(L):
            for y in SHAPES if i else (0x53,):
                masks = [k for k in range(256) if not k.bit_count() % 2 and (k & y).bit_count() % 2]
                need(len(masks) == 64, "offending masks")
                if not args.all_k:
                    masks = [next(k for k in masks if (k & 11).bit_count() % 2 == p) for p in (0, 1)]
                for k in masks:
                    for control in (False, True):
                        case = build(L, i, y, k, control)
                        for dual in (False, True):
                            check(case, dual, control, k == masks[0])
                            counts[dual, control] += 1
        expected = (3 * L - 2) * (64 if args.all_k else 2)
        need(len(counts) == 4 and set(counts.values()) == {expected}, "coverage")
        print("d", 2*L+3, "witnesses per basis", expected, "controls per basis", expected,
              "signatures", sum(counts.values()), flush=True)


if __name__ == "__main__":
    main()
