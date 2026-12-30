"""Exact local checks for CHANGING_K.md. No schedule lists required."""
from collections import Counter
from itertools import product

from check_mixed import D5, check_one_round, events, mask, need, suffixes

MASKS = tuple(k for k in range(256) if k.bit_count() % 2 == 0)
Y = 0x53
TRIPLES = {0x0B: "01325467", 0x58: "34605127", 0x83: "01723465", 0xD0: "46703125"}
PLACEMENT = "1DDD12DDDD2D"
ROWS = tuple(map(mask, D5))
ANCHOR = D5[7]


def parity(x):
    return x.bit_count() % 2


def visible(k, e):
    return parity(k & e)


def state(k):
    return tuple(visible(k, e) for e in (0x0B, 0x83, Y))


def allowed(u, v):
    """Three-bit recurrence from the proof."""
    a, b, e = u
    c, d, f = v
    if not e and not f:
        return a >= c and b >= d
    if not e:
        return a == b == 1
    if not f:
        return c == d == 0
    return a != c and b != d


def example(a):
    """Return actual local masks and independently check the other detector bits."""
    b = Y ^ a
    first = suffixes(events(PLACEMENT, TRIPLES[a]))[5]
    second = suffixes(events(PLACEMENT, TRIPLES[b]))[5]
    need(first == 255 ^ a and second == 255 ^ b, "neutral suffixes")

    def embed(v):
        return mask(q for i, q in enumerate(ANCHOR) if v >> i & 1)

    # The first Z layer sees the first pulse, a data error on q4 after the
    # earlier of rows 1 and 2, and a measurement error on row 5 or 6.
    earlier = 1 if a in (0x58, 0xD0) else 2
    wrong = 5 if a in (0x58, 0x0B) else 6
    before = embed(first)
    for j in ([0, 1, 2, 3, 4, 5, 6] if earlier == 1 else [0, 2, 1, 3, 4, 5, 6]):
        need(visible(ROWS[j], before) == (j == wrong), "weight-four readout")
        if j == earlier:
            need(4 in D5[j], "physical data fault")
            before ^= 1 << 4
    after = before ^ embed(second)
    need(parity(after) == 1 and not any(visible(row, after) for row in ROWS), "logical")
    return first, second


def main():
    for order in TRIPLES.values():
        check_one_round(PLACEMENT, order)
    examples = {a: example(a) for a in TRIPLES}
    classes = Counter(map(state, MASKS))
    need(len(classes) == 8 and set(classes.values()) == {16}, "state classes")
    counts = Counter()
    for k, j in product(MASKS, repeat=2):
        u, v = state(k), state(j)
        silent = False
        for a, (first, second) in examples.items():
            z1 = visible(k, first)
            z2 = parity(first) ^ visible(j, second)
            bad = visible(k, a) < visible(j, Y ^ a)
            need(bad == (z1 == z2 == 0), "octagon readout")
            silent |= bad
        safe = allowed(u, v)
        need(safe == (not silent), "classification")
        joint = safe and allowed(state(255 ^ k), state(255 ^ j))
        need(joint == (v == (u[0] ^ u[2], u[1] ^ u[2], u[2])), "dual conditions")
        counts[safe, joint] += 1
    need(counts == {(True, True): 2048, (True, False): 3328, (False, False): 11008}, "pair counts")
    print("Ordered pairs of even masks by (Z guarantee, both guarantees)", dict(counts))
    paths = {u: 1 for u in classes}
    for r in range(1, 101):
        need(sum(paths.values()) == (r+1)*(3*r+1), "path count")
        paths = {v: sum(w for u, w in paths.items() if allowed(u, v)) for v in classes}
    print("All four witness orders and 16,384 mask pairs agree, count recurrence agrees through R=100")


if __name__ == "__main__":
    main()
