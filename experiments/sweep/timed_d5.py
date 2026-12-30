"""Exact Z-memory distance for a timed D5 circuit under CHANGING_K.md.

The caller supplies valid T6 rounds. At each round, give the X octagon
placement and permutation, X octagon CNOT times in local label order,
and a list of eight dictionaries mapping each physical data qubit in
a Z check to that check's CNOT time on it. The checks use D5 order.
"""
from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations, product

from check_mixed import D5, events, mask, need, suffixes, threshold


def parity(x):
    return x.bit_count() % 2


TOLL = threshold(5)
F = D5[7]
CONTACT = tuple(mask(i for i, q in enumerate(F) if q in row) for row in D5)
WEAK = tuple(a for a in range(256) if a.bit_count() == 3 and TOLL[a] == 1)
POINTS = {mask(j for j, row in enumerate(D5) if q in row): q for q in range(17) if q not in F}


def syndrome(a):
    return mask(j for j, r in enumerate(CONTACT) if parity(a & r))


CONFLICTS = tuple(
    (a, b, POINTS[syndrome(a ^ b)]) for a, b in product(WEAK, repeat=2)
    if TOLL[a ^ b] == 4
)
need(len(POINTS) == 9 and len(CONFLICTS) == 90, "D5 geometry")


@lru_cache(maxsize=1024)
def prices(word, pi):
    """Check the local passing condition and store costs truncated at three."""
    need(sorted(pi) == list("01234567") and sorted(word) == list("1122DDDDDDDD"), "schedule")
    need(all("D" in word[word.index(k):word.rindex(k)] for k in "12"), "flag endpoints")
    cols = suffixes(events(word, pi)) + [1 << 8, 1 << 9]
    p = [4] * 256
    for n in range(4):
        for indices in combinations(cols, n):
            e = 0
            for col in indices:
                e ^= col
            if e < 256:
                p[e] = min(p[e], n)
    need(all(x >= y for x, y in zip(p, TOLL, strict=True)), "X schedule outside V5")
    return {a: min(p[a], p[a ^ 255]) for a in WEAK}


@lru_cache(maxsize=1024)
def candidates(word_a, pi_a, word_b, pi_b):
    """Prune by schedule only. Visibility and gate order still use the actual rounds."""
    p, q = prices(word_a, pi_a), prices(word_b, pi_b)
    return tuple((a, b, point, 1+p[a]+q[b], syndrome(a))
                 for a, b, point in CONFLICTS if p[a]+q[b] < 4)


@dataclass
class Round:
    word: str
    pi: str
    xtime: tuple
    ztime: tuple

    def __post_init__(self):
        self.cost = prices(self.word, self.pi)
        need(len(self.xtime) == 8 and len(self.ztime) == 8, "round dimensions")
        need(all(set(times) == set(row) for times, row in zip(self.ztime, D5)), "Z contacts")
        x = [self.xtime[int(i)] for i in self.pi]
        need(x == sorted(set(x)), "X order")
        self.contacts = {}
        for q in range(17):
            gates = sorted((times[q], j) for j, times in enumerate(self.ztime) if q in times)
            at = [time for time, _ in gates]
            if q in F:
                at.append(self.xtime[F.index(q)])
            need(len(at) == len(set(at)), "simultaneous gates on a qubit")
            self.contacts[q] = tuple(j for _, j in gates)
        visible = tuple(mask(i for i, q in enumerate(F) if q in times and self.xtime[i] < times[q])
                        for times in self.ztime)
        need(not any(map(parity, visible)), "crossing with X octagon")
        self.observed = {a: mask(j for j, row in enumerate(visible) if parity(a & row)) for a in WEAK}


def distance(rounds):
    """One pass over an iterable, O(R) time and O(1) auxiliary space."""
    previous = None
    best = 5
    for current in rounds:
        if previous is not None:
            for a, b, q, base, first_syndrome in candidates(previous.word, previous.pi, current.word, current.pi):
                if base >= best:
                    continue
                first = previous.observed[a]
                second = first_syndrome ^ current.observed[b]
                residual = first | (second << 8)
                # Start after the last q contact, then shift the cut one gate earlier.
                best = min(best, base + residual.bit_count())
                order = previous.contacts[q] + tuple(j+8 for j in current.contacts[q])
                for j in reversed(order):
                    residual ^= 1 << j
                    best = min(best, base + residual.bit_count())
        previous = current
    need(previous is not None, "empty circuit")
    return best


def repeated_distance(period, repeats):
    """Distance of an identical timed period repeated a positive number of times."""
    if not isinstance(repeats, int) or repeats < 1:
        raise ValueError("expected a positive integer repeat count")

    def with_join():
        rounds = iter(period)
        first = next(rounds, None)
        need(first is not None, "empty period")
        yield first
        yield from rounds
        if repeats > 1:
            # Every extra adjacency is the same last-to-first pair.
            yield first

    return distance(with_join())
