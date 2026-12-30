# An exact polynomial-space separator algorithm for SUB

`separator.cpp` uses the geometry and T9 profiles from `frontier_dd.hpp`.
It implements its own objective, contraction order and evaluator. It tests
the minimum of the joint T1 expression with all octagons present. It never
consults a schedule list. The negative control lowers the first toll of 4
on the middle octagon by one.

Build from the repository root, adjusting the source path if necessary.

```sh
g++ -std=c++20 -O3 -Itwoflag/cpp experiments/sweep/separator.cpp -o /tmp/sep
/tmp/sep 9 normal 8 1
/tmp/sep 9 ctrl 8 1
/tmp/sep 13 normal 12 20
/tmp/sep 15 ctrl 14 24
/tmp/sep 17 normal 16 96
/tmp/sep 19 normal 19 96
/tmp/sep 21 normal 21 96
/tmp/sep 23 ctrl 23 128
/tmp/sep 25 normal 25 128
/tmp/sep 77 normal 16 24 plan
```

The last two numeric arguments are the per-table cache limit K (0 to 27
bits) and the maximum tile population B (1 to 128 sites). Setting B to
one forces pure geometric recursion. With K zero only single-target
internal tables and the original constant-sized site tables are stored.
`wide` exercises the general variable-length enumeration even on small
inputs, disabling the dense contraction shortcut. `plan` only constructs
the tree and reports cumulative table capacity (`entries`). The peak
resident memory (`rss_KiB`) includes all program data. During a run,
fully contracted child tables can be released before later nodes
allocate their buffers.
A value of −1 in this mode is a sentinel. Decreasing K can slow a run by
orders of magnitude. Use the decision diagram for large instances.

## Reduction and invariant

A site's signal is a vector over GF(2) with one coordinate per face and
one for parity. A single data fault has the vector of faces through its
qubit and parity one. An octagon pattern has the XOR of the corresponding
eight column choices. This includes all 256 patterns.

Assign each data fault to its first incident octagon, or give it its own
binary site if none exists. For each owned bit j, replace each toll
`c(e)` by `min(c(e), 1 + c(e xor 2^j))` using the two original pair
values. This eliminates exactly one independent data-fault variable.
Next XOR the owned bits into each site's signal index, retaining the
original cost. All ownership offsets together are the all-qubit pattern
with zero syndrome and odd parity. This makes the root target zero.

For a node with child signal spans A and B, project a requested target
s onto any a in A and b in B satisfying a+b=s. Binary elimination
computes such a pair and a basis for J = A intersect B. All feasible
pairs are uniquely (a+z,b+z) for z in J. Thus the exact value equals

    min over z in J of left(a+z) + right(b+z).

The implementation collects one independent vector in J for each right
basis vector dependent on the left basis plus earlier right columns.
These vectors are independent by their distinct last right pivots.
Their number is dim A + dim B − dim(A+B), so they span J.
Starting with an empty basis at the root, propagate the two projected
input bases and the common directions to the children. Reducing those
columns gives independent coordinates for every target a child can be
asked to evaluate. At a leaf, enumerate all local patterns and minimize
the cost for each reachable signal. Every input is reachable since the
local tables are finite. Nonnegative costs allow skipping the right
evaluation if the left cost already reaches the best complete pair.

When both child tables fit, choose the J basis as the first coordinates
in both children. This makes a join a minimum over two contiguous spans
of length 2^dim(J) with an XOR permutation between them. A Gray walk
updates the two base addresses using a single precomputed pair of offsets
per parent-bit flip. Every entry is an exact integer. Sums of the
site maxima determine the storage type, leaving room for a missing-value
marker. `terms` counts candidate pairs and `calls` counts recursive calls,
so an entirely tabulated contraction can have just one call.

## Worst-case bounds

Let n be the number of data qubits, proportional to d². Above a tile, split
the longest side of the occupied bounding box in (x−y,x+y) coordinates
at its midpoint. The maximum extent shrinks by at least a factor of two
every two cuts, up to integer rounding. Every shared signal in J vanishes
on all faces touched from just one side. Each site has bounded range.
Only a constant-width strip along the cut and the parity coordinate can
contribute, so dim J is O(s+1) for box extent s. Summing these dimensions
down any path gives O(d). Inside a tile any binary order contributes at
most 8B further independent choices on a path, by telescoping the rank
differences at joins. The interval heuristic changes only that bounded
local order.

Depth-first evaluation visits at most 2^O(d) copies of any node, even
with no internal memoization. There are O(n) nodes and polynomial
preprocessing and per-node work. Thus time is 2^O(d) for fixed B. The
code stores only bounded tables for internal interfaces of at most K
bits, recomputing larger ones. All leaf tables have at most 256 entries.
A node of m sites needs O(m²) words for its sparse elimination bases,
projections and wires, since each site touches a bounded number of
checks. At a geometric depth h the largest m is O(1+n/4^floor(h/2))
by bounded lattice density. Summing m² at each level and over all depths
gives O(n²) words. Fixed-size tile layouts add O(n). Total space is
O(n² + n 2^K) words, also polynomial with K = O(log n). No exponential
table over the full geometric separator is required.

This bound does not show polynomial time or establish SUB at untested
distances. The control and numerical results are separate checks of
the model under the given T9 profiles.
