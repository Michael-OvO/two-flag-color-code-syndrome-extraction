"""Independent replay of the two-round witnesses for prescribed static self orders.

From repository root run PYTHONPATH=. .venv/bin/python experiments/sweep/audit_static_K.py
Uses the physical project qubit ordering and actual (unreflected) gadget orders.
"""
from functools import cache
from itertools import combinations
from random import Random

from twoflag.family import build
from twoflag.schedule import W4_EVENTS, Schedule
from twoflag.tables import KAPPA_UNCAPPED, schedule_kappa_direct

TARGETS = (0x17, 0x47, 0x53)
U = 0x0b
ORDERS = {U: "01325467", 0x1c: "24305167", 0x4c: "26305417", 0x58: "46325017"}
SAFE = Schedule(tuple(map(int, "06723145")), "12DDD1DDDD2D")
RNG = Random(878819)


def ok(condition, *why):
    if not condition:
        raise AssertionError(why)


def mask(points):
    return sum(1 << q for q in points)


def rho(e, flip):
    return (((e & 85) << 1) | ((e & 170) >> 1)) if flip else e


@cache
def gadget(trigger, flip):
    if trigger == 0:
        return SAFE.events()
    return Schedule(tuple(int(digit) ^ flip for digit in ORDERS[trigger]), "1DDD12DDDD2D").events()


def check_tolls():
    for flip in (0, 1):
        ys = [rho(mask(pts), flip) for pts in combinations((0, 1, 2, 4, 6), 4)]
        for text in ORDERS.values():
            g = Schedule(tuple(int(i) ^ flip for i in text), "1DDD12DDDD2D")
            costs = schedule_kappa_direct(g, KAPPA_UNCAPPED)
            for e, c in enumerate(costs):
                ok(int(c) >= max(abs(4 - (y ^ e).bit_count()) for y in ys), "boundary price")
        costs = schedule_kappa_direct(SAFE, KAPPA_UNCAPPED)
        for e, c in enumerate(costs):
            for j in (6, 7):
                for pts in combinations((0, 1, 2, 4, j), 4):
                    y = rho(mask(pts), flip)
                    ok(int(c) >= abs(4 - (y ^ e).bit_count()), "ordinary price")
    for shapes in [(0x53,), TARGETS]:
        passing = [k for k in range(256) if k.bit_count() % 2 == 0 and
                   all((k & y).bit_count() % 2 == 0 for y in shapes)]
        ok(len(passing) == (64 if len(shapes) == 1 else 16), "counts")


def completion(i, b, shape):
    """Compute the support directly, with every translation already applied."""
    if i == 0:
        points = [(8, -5 - 10 * b)]
    else:
        dx, dy = -10 * (i - 1), -10 * b
        end = {0x17: (-5, -12), 0x47: (-5, -8), 0x53: (-2, -5)}[shape]
        points = [(x + dx, y + dy) for x, y in [(5, -2), (2, -5), end]]
    for n in range(i - 1):
        dx, dy = -10 * (i - 2 - n), -10 * (b + n)
        points.extend([(dx + 8, dy - 5), (dx + 5, dy - 2)])
    for n in range(b):
        dx, dy = -10 * (i + n), -10 * (b - 1 - n)
        points.extend([(dx - 2, dy + 5), (dx - 5, dy + 8)])
    return points


def setup(d, i, shape, patch):
    L, flip = (d - 3) // 2, (d - 5) // 2 % 2
    b = L - 1 - i
    rows = patch.faces
    qid = {(y, x) if flip else (x, y): q for q, (x, y) in enumerate(patch.xy)}
    first = ("oct", b, i) if flip else ("oct", i, b)
    if i:
        prior = ("oct", b, i - 1) if flip else ("oct", i - 1, b)
    else:
        prior = ("top", b) if flip else ("right", b)
    square = ("sq", L, b if flip else i + 1)
    pts = completion(i, b, shape)
    q_star = qid[pts[0]]
    data = {qid[p] for p in pts}
    ok(len(pts) == len(data) == d - 4 and q_star in rows[prior], "extra points")
    logical = data | {q for j, q in enumerate(rows[first]) if shape >> (j ^ flip) & 1}
    ok(len(logical) == d and all(len(logical.intersection(r)) % 2 == 0 for r in rows.values()),
       "logical", d, i, shape)
    first_set = {q for j, q in enumerate(rows[first]) if U >> (j ^ flip) & 1}
    ok({g for g, r in rows.items() if len(first_set.intersection(r)) % 2}
       == {first, prior, square}, "first syndrome")
    return first, prior, square, data, q_star, logical, flip


def run(patch, shape, k, setup_data, mode, control):
    first, prior, square, data, q_star, logical, flip = setup_data
    rows = patch.faces
    reverse = (k & U).bit_count() % 2
    pulses = [U, U ^ shape][::1 - 2 * reverse]
    order = [g for g in rows if g not in (first, prior)]
    RNG.shuffle(order)
    order.insert(0 if reverse else len(order), prior)
    order.insert(0, first)
    static = {}
    for g in rows:
        width = len(rows[g])
        if mode == 0:
            v = 0
        elif mode == 1:
            v = (1 << width) - 1
        else:
            v = RNG.randrange(1 << width)
        static[g] = v ^ (v.bit_count() % 2)
    static[first] = 255 if control else rho(k, flip)
    ok(all(v.bit_count() % 2 == 0 for v in static.values()), "crossing")
    # All contacts on different supports have a common direction at all
    # shared sites and in both rounds, because the ordered pairs are fixed.
    last_face = {q: g for g in order for q in rows[g]}
    errors = data - {q_star} if reverse else set()
    count = len(errors)
    outcomes = []
    for t, pulse in enumerate(pulses):
        for g in order:
            row = rows[g]
            seq = W4_EVENTS if len(row) == 4 else gadget(pulse if g == first else 0, flip)
            ancx = ancz = flags = 0
            for step, (event, j) in enumerate(seq):
                if event == "f":
                    # X flag is a target. There are no faults on Z flags.
                    flags ^= ancx << j
                else:
                    q = row[j]
                    for x in ("XZ" if static[g] >> j & 1 else "ZX"):
                        if x == "X":
                            if ancx:
                                errors.symmetric_difference_update({q})
                        else:
                            ancz ^= q in errors
                            if t == 0 and g == prior and q == q_star:
                                errors.symmetric_difference_update({q})
                                ancz ^= not reverse
                                count += 1
                    if t == 0 and not reverse and q in data and q != q_star and g == last_face[q]:
                        # Immediately after the second CNOT on q in its last pair.
                        errors.symmetric_difference_update({q})
                        count += 1
                if g == first and step == 4:
                    ok(event == "f", "location")
                    ancx ^= 1
                    count += 1
            if t == 0 and g == square:
                ancz ^= 1
                count += 1
            if ancz:
                outcomes.append((t, g))
            ok(not flags, "raised flag")
    ok(outcomes == ([(0, first)] if control else []), "measurement", outcomes, k)
    ok(count == patch.d - 1 and errors == logical, "wrong weight or support")


def main():
    check_tolls()
    for d in (5, 7, 9, 11, 13, 17, 21, 31):
        patch = build(d)
        L = (d - 3) // 2
        n4 = sum(len(row) == 4 for row in patch.faces.values())
        ok(n4 == (L + 1) * (L + 6) // 2, "count of small faces")
        tests = 0
        for i in range(L):
            for y in TARGETS if i else (0x53,):
                seed = setup(d, i, y, patch)
                for par in (0, 1):
                    ks = [k for k in range(256) if k.bit_count() % 2 == 0 and
                          (k & y).bit_count() % 2 and (k & U).bit_count() % 2 == par]
                    ok(len(ks) == 32, "bad direction count")
                    RNG.shuffle(ks)
                    for j, k in enumerate(ks if d <= 11 else ks[:3]):
                        for negative_control in (False, True):
                            run(patch, y, k, seed, min(2, j), negative_control)
                        tests += 1
        print("distance", d, "witnesses and controls", tests)


if __name__ == "__main__":
    main()
