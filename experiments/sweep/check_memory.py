"""Compute exact circuit distances with different schedules per round and block.

The physical layout, CNOT packing and noise come from twoflag_stim. In
particular the distance solver sees the full detector error model, without
a suggested fault set. Each flag outcome is a separate detector.
"""
from __future__ import annotations

import argparse
import json
from itertools import product

from check_mixed import FIRST, SECOND

from twoflag_stim.circuits import Noise, _Builder, make_layout
from twoflag_stim.distance import exact_distance
from twoflag_stim.placements import string_to_tokens


def memory(d, basis, orders, schedules, kind, stagger=False):
    layouts = [make_layout(d, list(map(int, pi)), string_to_tokens(word), flagged="XZ")
               for word, pi in schedules]
    noise = Noise(kind)
    builder = _Builder(layouts[0], basis)
    builder.reset(basis, builder.data, noise)
    builder.emit("TICK")
    for t, order in enumerate(orders):
        # The number and indices of ancillas and flags do not depend on
        # the schedule. Install each chosen list of events on the same wires.
        combined = make_layout(d, list(range(8)), string_to_tokens(schedules[0][0]), flagged="XZ")
        for sector in "XZ":
            block = 0
            for j, face in enumerate(combined.supports):
                if len(face) == 8:
                    k = (t + (block if stagger else 0)) % len(layouts)
                    combined.gadgets[sector][j] = layouts[k].gadgets[sector][j]
                    block += 1
        builder.layout = combined
        builder.round(noise, t, order)
    builder.final_readout(noise, len(orders))
    return builder.circuit()


def check(d, basis, orders, schedules, expected, full=True, stagger=False):
    kind = "depolarize" if full else {"X": "z", "Z": "x"}[basis]
    circuit = memory(d, basis, orders, schedules, kind, stagger)
    result = exact_distance(circuit, d, want_witness=expected < d, timeout=180)
    if result.distance != expected:
        raise AssertionError((d, basis, orders, schedules, result, expected))
    print(json.dumps({"d": d, "basis": basis, "orders": orders, "schedules": schedules,
                      "noise": kind, "stagger": stagger, "detectors": circuit.num_detectors,
                      "d_circuit": result.distance, "witness": result.witness}), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--max-distance", type=int, choices=[5, 7, 9], default=7)
    args = p.parse_args()
    pair = [(FIRST[0], pi) for pi in FIRST[1]]
    # The first gadget supplies a unit triple and the second supplies
    # its conflicting triple at cost two. There is no cost-one conflict.
    cost_three = [("1DDD12DDDD2D", "03145267"), ("12DD1DDDDD2D", "05132476")]
    passing = [(SECOND[0], pi) for pi in SECOND[1]]
    for basis in ("Z", "X"):
        gap = ("ZX", "XZ") if basis == "Z" else ("XZ", "ZX")
        for orders in product(("XZ", "ZX"), repeat=2):
            check(5, basis, orders, pair, 3 if orders == gap else 5)
            check(5, basis, orders, pair[::-1], 3 if orders == gap else 5)
            check(5, basis, orders, cost_three, 4 if orders == gap else 5)
            check(5, basis, orders, passing, 5)
        for schedule in pair:
            check(5, basis, gap, [schedule], 5)
        for order in ("XZ", "ZX"):
            check(5, basis, [order]*3, pair, 5)
    for d in range(7, args.max_distance + 1, 2):
        for basis in ("Z", "X"):
            gap = ("ZX", "XZ") if basis == "Z" else ("XZ", "ZX")
            check(d, basis, gap, passing, d, full=False)
            check(d, basis, (*gap, gap[0]), passing, d, full=False, stagger=True)
        if d == 7:
            check(d, "Z", ("ZX", "XZ"), passing, d, full=True, stagger=True)


if __name__ == "__main__":
    main()
