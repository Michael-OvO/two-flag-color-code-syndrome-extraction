"""Verify the physical mask tests, including reflection and circuit replays."""
from itertools import product

from timing_masks import classify, reflect, replay, tests


def verify():
    total = replays = 0
    for d in (5, 7, 9, 11, 13, 15, 17, 21, 25, 31):
        length = (d - 3) // 2
        for a in range(length):
            b = length - 1 - a
            # Write the relations directly on physical labels.
            if length % 2 == 1:
                first, pair, triple, shape = a == 0, (0, 1), (2, 4, 6), (0, 1, 4, 6)
            else:
                first, pair, triple, shape = b == 0, (1, 0), (3, 5, 7), (1, 0, 5, 7)
            count = 0
            seen = set()
            for bits in product(range(2), repeat=8):
                if sum(bits) % 2:
                    continue
                k = sum(x << i for i, x in enumerate(bits))
                if first:
                    safe = sum(bits[i] for i in shape) % 2 == 0
                else:
                    safe = bits[pair[0]] == bits[pair[1]] and len({bits[i] for i in triple}) == 1
                answer = classify(d, a, b, k)
                if answer["passes_local_test"] != safe or reflect(reflect(k)) != k:
                    raise AssertionError((d, a, b, k))
                total += 1
                count += safe
                for failure in answer["failed"]:
                    if d <= 11 and failure not in seen:
                        replay(d, a, b, k, int(failure, 16))
                        seen.add(failure)
                        replays += 1
            if count != (64 if first else 16):
                raise AssertionError((d, a, count))
        if length > 1 and tests(d, 0, 0):
            raise AssertionError("interior block")
    for args in [(3, 0, 0, 0), (6, 0, 0, 0), (7, 1, 1, 0), (7, -1, 0, 0),
                 (7, 1, 0, 1), (5, 0, 0, 512)]:
        try:
            classify(*args)
        except ValueError:
            continue
        raise AssertionError(args)
    print("Static precedence tests", total, "replayed witnesses with controls", replays)


if __name__ == "__main__":
    verify()
