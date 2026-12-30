"""Test static same-face precedence on one octagon. See CROSSING_ALL_D.md.

Use physical coordinates and vertex numbers from twoflag.family. A set bit
means the X CNOT comes first. Every octagon must pass for the universal
guarantee, under fixed distinct-face precedences and locally passing schedules.
A failure permits some bad circuit. It does not diagnose a particular circuit.
"""
from __future__ import annotations

import argparse
import json


def reflect(mask):
    return ((mask & 0x55) << 1) | ((mask & 0xaa) >> 1)


def tests(d, a, b):
    """Required parity masks in the original (unreflected) coordinates."""
    if d < 5 or d % 2 != 1:
        raise ValueError("expected an odd distance of at least 5")
    length = (d - 3) // 2
    if min(a, b) < 0 or a + b >= length:
        raise ValueError("need a full octagon with a,b >= 0 and a+b < (d-3)/2")
    if a + b < length - 1:
        return ()
    flipped = length % 2 == 0
    index = b if flipped else a
    shapes = (0x17, 0x47, 0x53) if index else (0x53,)
    return tuple(map(reflect, shapes)) if flipped else shapes


def classify(d, a, b, x_first):
    masks = tests(d, a, b)
    if not 0 <= x_first < 256 or x_first.bit_count() % 2:
        raise ValueError("X-first mask must be an 8-bit integer of even weight")
    failed = [y for y in masks if (y & x_first).bit_count() % 2]
    result = {
        "d": d, "octagon": [a, b], "x_first": hex(x_first),
        "required_even_intersections": list(map(hex, masks)),
        "allowed_even_masks": 128 >> len(masks),
        "passes_local_test": not failed, "failed": list(map(hex, failed)),
    }
    if failed:
        result["possible_two_round_distance"] = d - 1
    return result


def replay(d, a, b, k, failed):
    """Construct a failing instance and a control, explicitly building a patch."""
    from crossing_all_d import build, verify

    length = (d - 3) // 2
    if length % 2 == 0:
        a, k, failed = b, reflect(k), reflect(failed)
    for control in (False, True):
        verify(build(length, a, failed, k, control), control, None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("d", type=int)
    parser.add_argument("a", type=int)
    parser.add_argument("b", type=int)
    parser.add_argument("x_first", type=lambda x: int(x, 0), help="8-bit mask, e.g. 0x05")
    parser.add_argument("--replay", action="store_true",
                        help="on failure, build a witness and control, for small distances")
    args = parser.parse_args()
    d, a, b, k = args.d, args.a, args.b, args.x_first
    try:
        out = classify(d, a, b, k)
    except ValueError as exc:
        parser.error(str(exc))
    if args.replay and out["failed"]:
        replay(d, a, b, k, int(out["failed"][0], 16))
        out["witness_and_control_checked"] = True
    print(json.dumps(out))


if __name__ == "__main__":
    main()
