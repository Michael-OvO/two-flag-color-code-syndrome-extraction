# Twenty-one exact tests for a shared schedule

Fix the local code geometry and let $d=2L+3$ with $L\ge1$. Number the
**twelve events** from 0 through 11, including the four flag CNOTs.
A selection $J$ toggles the syndrome ancilla immediately before each
event in $J$. Start it at zero. A data target sees the running bit and
each flag sees the XOR of its two bits. Write $E$ for the data mask,
$F$ for the two flag bits and $c=|J|+|F|$ for the price after making
the flags silent. The required four-subsets $Y$ are specified by the
[chain proof](chain.pdf) and [the triple graph](MOTIFS.md).

The answer to a test is one Boolean. It is true exactly when

$$
  \left|2|Y\cap E|-|E|\right|\le c
  \quad\text{for every required }Y .
$$

Check the following selections. A hyphen separates distinct positions.

| Number of toggles | Positions |
|---|---|
| One | 2, 4, 6, 8, 10 |
| Two | 2-5, 2-7, 2-9, 3-6, 3-8, 3-10, 4-7, 4-9, 5-8, 5-10, 6-9, 7-10 |
| Three | 2-5-9, 2-6-10, 3-6-9, 3-7-10 |

Equivalently, all positions lie in $[2,10]$, adjacent selected positions
differ by at least three, and the number of selected even positions is odd.
[CompactPositions.lean](formal/CompactPositions.lean) verifies this rule.
The selection list is the same at every distance. The required shapes
change at seven and nine.

## Why the 21 answers suffice

**From physical faults to 4,096 selections.** The [circuit theorem](formal/CircuitDistance.lean)
reduces the problem to the simultaneous local price criterion. A local
price is the minimum of $c$ over selections producing a specified mask.
Consequently testing each selection against its own price is equivalent
to testing each mask against that minimum. Checking both signs accounts
for complementary shapes.

**From 4,096 to 299.** The absolute score is at most four, since
$2|Y\cap E|-|E|=4-|Y\mathbin{\triangle}E|$. A failing selection has
at most three toggles. There are
$1+12+\binom{12}2+\binom{12}3=299$ such selections.

**From 299 to 41.** Complementing every event level complements the
data mask and leaves each flag unchanged. Absolute scores are invariant.
Compare two trails after choosing the better initial phase. Changing
one event level affects one target. The total change in the score and
the compensation for flags is bounded by the number of changed levels.
If removing toggles saves at least that many faults a passing shorter
selection certifies the original one.

A switch at 0 or 1 is removable at the initial boundary, using an overall
complement when needed. Removing a switch at 11 changes only the last
level. Deleting a pair at distance one or two saves two switches and
changes at most two levels. Iterating gives the empty selection or one
of the 40 spaced nonempty selections. [CompactCases.lean](formal/CompactCases.lean)
checks the resulting covering inequality on all 299 cases.
[Compact.lean](formal/Compact.lean) proves transfer for arbitrary schedules.

**From 41 to 21.** The empty selection always passes. Modulo two,
the score minus the price equals $|E|+|F|-|J|$. The first two terms
together have the parity of the sum of the twelve event levels. Each
toggle at $j$ contributes $12-j$ to that sum modulo two. Thus the parity
of the margin is $\sum_{j\in J}j-|J|$ modulo two.

The 19 remaining nonempty even-margin selections each have a retained
neighbor with the same toggle count and one changed event level.
[CompactParity.lean](formal/CompactParity.lean) verifies this finite fact.
A violation on one of those 19 would have margin at least two and would
still be a violation at its neighbor. See [Parity.lean](formal/Parity.lean)
and [Compact21.lean](formal/Compact21.lean).

## Minimality and its limit

Every row of the [21 witnesses](results/common_witnesses.tsv) names
one admissible schedule that fails exactly one selection out of all
4,096. The same witnesses work at five, seven and every larger odd
distance. [Minimal.lean](formal/Minimal.lean) checks a failure at five
and the remaining tests at nine for each witness, then uses the nesting
of the criteria.

Omitting any one selection admits its witness. Hence the 21 form the
unique minimum set in this family. Even a deterministic adaptive tester
with access only to the Boolean test answers must ask all 21 questions
on every accepting path. Otherwise the omitted witness would follow the
same path. [Adaptive.lean](formal/Adaptive.lean) proves the bound and
matching construction. A program that sees the actual schedule can use
more information. The bound says nothing about a minimum number of
CPU instructions.

## Two independent computations

The [native engine](../../twoflag/cpp/compact_sweep.cpp) packs the 56
three-subsets into a word. For each selection the possible fourth
points give a mask of safe triples. AND the 21 masks, group identical
words across the 954 placements, and count or expand their allowed
orders. There are 33 distinct words. The native constants encode the
inputs and the test rule. They do not encode a list of successful orders.

The [Lean census](formal/Census.lean) instead packs 40,320 permutations
per word. Its proof discharges each Boolean decision against the original
predicate. Kernel evaluation then counts all set bits in eight batches.
Neither method needs to read a certified list to get its answer. The
optional list comparison in the [checker](formal/verify.py) includes
rejected schedules.

Run the following from the checkout root, giving the second command
a new output directory.

~~~sh
python3 -BOO experiments/sweep/verify_21.py experiments/sweep/results/common_witnesses.tsv
python3 -BOO experiments/sweep/run_21.py /tmp/twoflag-21-audit
python3 -B experiments/sweep/formal/verify.py --frames --lists
~~~

Duke [job 65281185](results/tf-minimal-65281185.log) compared the 299,
40 and 21 tests and replayed the witnesses. [Job 65281351](results/tf-compact-65281351.log)
checked all three decision lists against the native engine. A failing
21-test selection supplies an upper bound on the minimum weight. For a
tight single-block witness or a global minimum see [the alternatives](README.md).

