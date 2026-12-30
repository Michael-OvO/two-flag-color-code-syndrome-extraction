# Weighted search with a deterministic subexponential bound

[The sparse separator](SPARSE_SEPARATOR.md) gives an exact worst-case algorithm
for arbitrary positive local tables. Its geometric trials can be expensive even
on a small patch. This experiment first runs a short-witness search, generalized
from [the unit-cost search](sparse.md) to unequal prices and either parity.
It returns the actual minimum $w^*$, including for schedules that fail.

From the repository root run

```sh
PYTHONPATH=. python experiments/sweep/hybrid_weights.py 15 34 06723145
PYTHONPATH=. python experiments/sweep/hybrid_weights.py 7 34 06723145 --limit 0
PYTHONPATH=. python experiments/sweep/check_hybrid_weights.py
```

The second command forces a separator restart. The checks require POSIX
`/dev/stdin` and the project's built `twoflag/cpp/build/fast_sweep` binary.
Pass another binary with `--engine PATH`. The tests compare 24 actual schedules
against the frontier, 125 collections of independent positive tables against
the dense DP, and the forced restart at distance seven. The four schedules in
test order are 34/06723145, 0/01234567, 33/01234567 and 412/56743012.
The expected optima at distance fifteen are 15, 9, 9 and 11.

For heterogeneous tables use `Hybrid(d, tables).run()` with the same input
convention as `Solver.run` in the separator. Timings printed by the command
include preprocessing and the search, excluding schedule-table generation.

## Correctness of the fast path

Replace complementary octagon prices by their minimum, because the full
octagon contributes a zero key. Omit any block choice costing at least as
much as the lighter of its two data-only representatives. The remaining
root reductions are those in the separator. These operations preserve the
optimum by replacing patterns and cancelling repeated data flips.

An event is a data flip or a remaining block choice. Its key keeps every
syndrome bit and three copies of parity, each XORed with the sum of syndrome
bits of one color. This is an injective linear map of the original key.
The goal has only its three redundant bits set. At most one event can be
used on each block. All events have positive integer costs. An event's
parity and its cost can differ modulo two.

Of all optimal solutions, choose one with fewest events, then minimize its
incidence string from highest event index down, preferring zero. Preprocess
pairs sharing a block or at graph distance at most two, with adjacency given
by sharing a real check. For a pair $(i,j)$ with $i>j$, forbid it when it
violates the block rule, has zero key, or has a same-key replacement by one
event or a lexicographically earlier pair of no greater total cost. A singleton
can also be forbidden by a strictly cheaper pair. Every replacement is required
to use only blocks already consumed by the removed events. Hence it can be
combined with the untouched solution, cancelling any duplicate data flips.
Such a change strictly improves the ordered objectives, a contradiction.
The local test can miss valid replacements without affecting this argument.

Next assume one event or a tested pair belongs to the chosen optimum. Each
remaining set bit needs a further compatible event. If one bit has no such
event, discard that singleton or forbid that pair. Repeating this argument
inductively preserves the chosen optimum. Each change is permanent.

The search picks an unsatisfied bit with fewest eligible events. Branches
select its first contributing event and rule out all earlier contributors.
A completion containing the preserved optimum survives in the corresponding
branch. For a greedy packing of bits with disjoint incident event sets, sum
the minimum eligible cost at each packed bit. This cannot overestimate the
remaining cost. Single-event completions are checked directly. When an
improvement must cost at most two, the only other possibility is a pair of
unit events. It is checked across all eligible events, including distant
pairs skipped in preprocessing. Otherwise every improvement beyond the
single-event checks uses at least two events. A branch of price $w$ then
requires at least $w+1$ more cost, so sorted event order permits early exit.

## Budget and space

Before starting another node, enforce the bound
$d^4 2^{\lfloor\sqrt d\rfloor+6}$, optionally lowered by `--limit`.
If exhausted, keep the current feasible upper bound $b$ and restart
the separator on the original target with occupancy budget $b-1$.
This retains every strictly better solution. No incomplete search
conclusion or branch-specific exclusion enters the separator.

There are $O(d^2)$ events. The bounded degree of real checks limits the
number of preprocessed pairs to $O(d^2)$ as well. All masks and keys have
$O(d^2)$ bits, so the fast path uses $O(d^4)$ bits for tables and $O(d^3)$
bits for the active depth-first path. Preprocessing and per-node work are
polynomial. Adding the separator gives deterministic $2^{O(\sqrt d)}$ time
and polynomial space after reading the input. The Python implementations
materialize big-integer masks and can hit recursion limits. As in the
separator demonstration, the worst-case bound does not predict practical
running times for high distances, especially after a restart.
