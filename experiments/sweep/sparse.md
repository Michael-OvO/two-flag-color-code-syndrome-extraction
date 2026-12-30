# A polynomial-space search for a short witness

`sparse.cpp` tests the multi-block part of the problem without a syndrome array,
frontier, or decision diagram. It shares the patch geometry and the local
threshold formulas with `twoflag/cpp/frontier_dd.hpp`. Its search is independent
of that file's planner and minimization routines.

Build from the repository root. Set the compile-time bitset capacity to the
largest distance in the run. The default is 17.

```sh
g++ -O3 -std=c++20 -march=native -Itwoflag/cpp -DMAX_DISTANCE=19 experiments/sweep/sparse.cpp -o sparse
for d in 5 7 9 11 13 15 17; do ./sparse "$d"; done
for d in 9 11 13 15 17 19; do ./sparse "$d" uniform; done
```

The default uses the local threshold of each block, testing SUB. The optional
`uniform` argument uses the pointwise maximum of these thresholds for a single
gadget reused across the patch. This weaker test suffices for the actual
schedule search. It is available for odd d ≥ 9. The same reduction to triples
fails for the uniform threshold at d = 7.

## Reduction and negative control

Write μ(E) = min(wt(E), 8 − wt(E)) on an octagon and let B be the weight-three
patterns with toll one. For every local table T used in the run the program
checks all 256 entries of the identity

    T(E) = min(μ(E), 1 + min_{t in B} μ(E XOR t)).

Complementing an octagon adds a weight-eight stabilizer and preserves the key.
The unit events are single data flips and triples from B, with at most one
triple in any one octagon. The identity converts every table choice into these
events at equal or lower cost after canceling repeated data flips. Conversely,
each allowed list of events is an admissible set of data flips and block
patterns, with one toll paid per selected triple. The optima therefore agree.

All ordinary events have odd data parity. A violation costs at most d − 2.
The upper bound d comes from the data-only distance. For a negative control,
choose the middle block and its first weight-four pattern with local toll four.
Force that pattern at cost three and disallow all triples of the same block.
The budget left is d − 4, since the target control cost is d − 1. The selected
pattern is even, so both searches start with odd remaining parity. On success
the program checks the witness key, budget and block occupancy. Once the
ordinary lower bound d has been established, reducing a single toll by one
can lower the optimum by at most one. A control witness at d − 1 therefore
gives equality. This diagnostic is separate from the proof of the lower bound.

## Completeness of the pruning

Order the ordinary events, with singles first. Among solutions within the
budget choose a shortest one. Break ties by minimizing the incidence bit
string from largest event index down, preferring zero. A shortest solution
contains no repeated single, since two copies cancel.

For each legal pair (i,j) with i > j the program looks for a retained earlier
pair with the same key in lexicographic order of (i,j). A replacement is
permitted only if every octagon used by its triples is also used by the
original pair. The rest of the solution can then stay unchanged. If the
replacement introduces a duplicate data flip, cancel it and obtain a shorter
solution. Otherwise the largest changed index disappears, improving the tie
break. Neither is possible for the chosen solution. This proves that it
contains no rejected pair. Keeping only retained pairs as replacement
candidates is sufficient. Failure to find a replacement merely retains
another pair. Keys are always compared in full.

The program also propagates incompatibilities before the search. Suppose
the chosen canonical solution contains a tested singleton or pair. Each
bit unsatisfied by the tested subset requires some other event in that
solution, compatible with every tested event. If any such bit has no
candidate, the subset can be forbidden. Repeating to a fixed point is
sound by induction over deletions. There are at most O(d⁴) distinct
singletons and pairs to forbid, so this preprocessing takes polynomial
time and does not change the space bound. Since the right-hand side
changes in the control, these extra deletions are recomputed separately.

To the real syndrome add three redundant bits. For each face color its bit
is data parity XOR the syndrome sum of that color. A logical target has real
syndrome zero and all three extra bits set. At any node of the search choose
an unsatisfied bit having the fewest still-available events. Every completion
must use some event hitting that bit. Branch on the first such event in the
completion, exclude the earlier ones hitting it, and forbid the new event and
its incompatible partners. The chosen shortest solution survives in some
branch. A greedy packing of unsatisfied bits with disjoint incident event sets
gives a lower bound, since one event can resolve at most one packed bit.

The residual target cannot revisit the virtual-only nonzero target on a
shortest solution. The intervening events would have zero key and could be
deleted. At remaining budget two, any nonempty completion has exactly two
events by parity. The retained-pair index tests this case exactly.

## Space and time bounds

There are O(d²) events, O(d²) syndrome bits and O(d⁴) possible pairs.
The stored event keys, the incompatibility masks and the incidence and
overlap masks take O(d⁴) bits. The hash table stores pairs of indices and
links, using O(d⁴ log d) bits. At recursion depth O(d), live stack frames
take O(d³) bits in total. These bounds include storage for the negative
control. They count bitset capacities proportional to the chosen d.

Each real check intersects only a bounded number of unit events by locality.
If any real target bit remains, the minimum branching degree is at most this
constant C, even when the chosen pivot is virtual. Otherwise all three
virtual bits agree by construction. The only nonzero target of this form
is visited at most once per path before pruning. That node contributes at
most O(d²) choices. Preprocessing and the work at a single search node are
polynomial. The resulting worst-case time is poly(d) · C^d. The polynomial
space guarantee therefore comes with exponential running time.
