"""Integer lower bounds from local tolls for the one-round 4.8.8 model."""

from fractions import Fraction
from itertools import combinations_with_replacement, product


def lower_bound(d, prices):
    """Prices c1,..,c4 include the option of using k data faults for value k."""
    if d < 5 or d % 2 != 1 or len(prices) != 4 or any(not 1 <= c <= k for k, c in enumerate(prices, 1)):
        raise ValueError((d, prices))
    prices = (0,) + tuple(prices)
    m = min(range(1, 5), key=lambda k: Fraction(prices[k], k))
    others = [k for k in range(1, 5) if k != m]
    answer = d
    for size in range(m):
        for items in combinations_with_replacement(others, size):
            rest = d - sum(items)
            for value in (rest, rest + 2):
                if value >= 0 and value % m == 0:
                    answer = min(answer, sum(prices[k] for k in items) + value // m * prices[m])
    return answer


def brute_check(upper=1001):
    """Check the closed form against a dynamic program including all overshoots."""
    count = 0
    for prices in product(range(1, 2), range(1, 3), range(1, 4), range(1, 5)):
        # Data alone costs d. Every optimum uses at most d positive-cost items.
        # Each item contributes at most 4. Thus 4*upper suffices for all targets.
        exact = [0]
        for n in range(1, 4 * upper + 1):
            exact.append(min(exact[n - k] + c for k, c in enumerate(prices, 1) if k <= n))
        suffix = [10 * upper] * (len(exact) + 2)
        for n in range(len(exact) - 1, -1, -1):
            suffix[n] = min(exact[n], suffix[n + 2])
        for d in range(5, upper + 1, 2):
            result = lower_bound(d, prices)
            if result != suffix[d]:
                raise AssertionError((prices, d, result, suffix[d]))
            count += 1
    print(f"All 24 price tables, odd d from 5 to {upper}, {count} matches.")


if __name__ == "__main__":
    brute_check()
