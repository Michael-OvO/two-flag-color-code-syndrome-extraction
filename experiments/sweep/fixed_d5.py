"""Finite supporting checks for FIXED_D5.md. Python 3.10+, no dependencies."""

from collections import Counter
from functools import reduce
from itertools import combinations, product
from operator import xor

ROWS = (
    (0, 1, 2, 3), (4, 5, 8, 9), (6, 7, 10, 11), (2, 3, 5, 6, 9, 10, 13, 14),
    (0, 2, 4, 5), (7, 11, 15, 16), (8, 9, 12, 13), (10, 11, 14, 15),
)
OCT = ROWS[3]
H = tuple(sum(1 << j for j, row in enumerate(ROWS) if q in row) for q in range(17))
Y = {sum(1 << i for i in subset) for subset in combinations([0, 1, 2, 4, 6], 4)}
T = [4 - min((m ^ y).bit_count() for y in Y | {255 ^ z for z in Y}) for m in range(256)]
WEAK = [m for m in range(256) if m.bit_count() == 3 and T[m] == 1]


def check(ok, detail):
    if not ok:
        raise AssertionError(detail)


def syndrome(m):
    return reduce(xor, (H[q] for i, q in enumerate(OCT) if m >> i & 1), 0)


def column_costs(word, order):
    """Minimum exact neutral costs for all gadget data masks."""
    n = len(order)
    columns = [1 << (n + i) for i in range(len(set(word) - {"D"}))]
    k, tail = n, 0
    for event in reversed(word):
        if event == "D":
            k -= 1
            tail ^= 1 << int(order[k])
        else:
            tail ^= int(event) << n
        columns.append(tail)
    price = {0: 0}
    for x in columns:
        for m, w in list(price.items()):
            price[m ^ x] = min(w + 1, price.get(m ^ x, 100))
    return [price[m] for m in range(1 << n)]


def check_masks():
    # Full or empty executions may be ignored. The only aggregate deficits
    # have total cost below four, with at least two nontrivial executions.
    for pattern, w in enumerate(column_costs("D1DD1D", "0123")):
        check(min(pattern.bit_count(), 4 - pattern.bit_count()) <= w, pattern)
    for row in ROWS:
        check(reduce(xor, (H[q] for q in row)) == 0 and len(row) % 2 == 0, row)
    for prices in ((1, 1), (1, 2), (2, 1), (1, 1, 1)):
        allowed = [[m for m in range(1, 255) if T[m] <= c] for c in prices]
        for masks in product(*allowed):
            if T[reduce(xor, masks)] > sum(prices):
                check(len(masks) == 2 and T[reduce(xor, masks)] == 4, (masks, prices))
                check(all(m in WEAK or 255 ^ m in WEAK for m in masks), (masks, prices))


def check_conflicts():
    counts = Counter(syndrome(a).bit_count() for a in WEAK)
    degree = max(col.bit_count() for col in H)
    check(len(WEAK) == 30 and min(counts) >= 3 and degree == 3, "syndrome bounds")
    hist = Counter()
    for a, b in combinations(WEAK, 2):
        if T[a ^ b] != 4:
            continue
        u, v = syndrome(a), syndrome(b)
        qs = [q for q, col in enumerate(H) if col == u ^ v]
        check(len(qs) == 1 and qs[0] not in OCT, (a, b, qs))
        # Over-approximate a fault on q during an intervening check
        # subround by arbitrary flips on checks touching q. This includes
        # the measurement flip correlated with a data error at a CNOT.
        common = u & v
        check(common.bit_count() >= 2 and not common & H[qs[0]], (a, b))
        hist[common.bit_count()] += 1
    check(sum(hist.values()) == 45, hist)
    print("Weak triples by syndrome weight", dict(sorted(counts.items())))
    print("Critical pairs by syndrome intersection size", dict(sorted(hist.items())))


def check_examples():
    first = column_costs("1DDD12DDDD2D", "03145267")
    second = column_costs("1DDD12DDDD2D", "23405167")
    third = column_costs("12DD1DDDDD2D", "05132476")
    for costs in (first, second, third):
        check(all(w >= t for w, t in zip(costs, T, strict=True)), "invalid example")
    check(first[0xf4] == second[0xe3] == 1 and third[0x1c] == 2, "witness masks")
    for costs, total in ((second, 3), (third, 4)):
        price = min(
            min(first[a], first[255 ^ a]) + min(costs[b], costs[255 ^ b])
            for a, b in product(WEAK, repeat=2) if T[a ^ b] == 4
        )
        check(1 + price == total, total)
    check(syndrome(0xf4 ^ 0xe3) == syndrome(0xf4 ^ 0x1c) == H[12], "readout")
    print("Two examples in Z memory, ZX then XZ", 3, 4)


if __name__ == "__main__":
    check_masks()
    check_conflicts()
    check_examples()
