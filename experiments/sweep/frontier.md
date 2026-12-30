### Updating only the affected levels of the frontier

An edge represents the cost at its child plus an integer offset. Child 0
means unreachable, and child 1 is the constant zero terminal. Every finite
path visits one node for each remaining level. A node factors out the
minimum finite offset of its two edges, so its represented function has
minimum zero. Within a level, two equal normalized pairs of child edges
share a node. The index checks the full pair on a hash match.

An item offers a list of (local XOR mask, price) pairs including the
identity at price zero. Each move uses the same input graph. For output
bits z, the input is z XOR mask. A newly opened level must have input 0,
and a level at its last use must have output 0. Taking the minimum over
moves at fixed z enforces at most one choice at this item.

The first and last levels with a flip, opening or closing define a window.
Above it, each live input node has the same transformation for all prefixes
reaching it. Inside it, each subproblem is a pointwise minimum of terms

    old[node](suffix XOR remaining_mask) + price.

Only the cheapest term for an identical node and remaining mask can affect
the answer. Subtracting the minimum price produces a reusable key, together
with depth and the complete list of reduced terms. Both the removed price
and the accumulated prefix offset are restored on the result.

Below the window all masks vanish. A single old edge is already the
answer for a one-term minimum. For a pair of finite edges the minimum
offset equals the smaller of their offsets, since each normalized child
attains zero somewhere. The node of their pointwise minimum depends only
on the two ids and the offset difference. Cache this operation per layer.
A change invalidates every such cache above the unchanged suffix, even
when higher levels retain their wiring.

At the top of the window, if each reachable old id maps to a distinct
finite output id with zero additional offset, rename the output ids by
those old ids. Every incoming edge now points to its correct transformed
child without changing the prefix. Otherwise rebuild one more layer
through the map and try again. At worst this reaches the root. Incoming
reference counts identify reachable nodes and exclude stale ids from the
transformation. Attach the replacement before detaching the old window
so that a shared subtree remains reachable during the update.

For a step audit, flatten the current live diagram into an immutable
snapshot. The audit checks the Bellman inequalities for every move against
the preceding snapshot. This certifies a lower bound under the supplied
plan. The geometry, incidence order and prices still need their own checks.

With fixed-size local gadgets each step stores only its edits and prices.
A cursor reconstructs a full active-level list as it advances. This takes
O(d²) plan storage. A linear index budget on each of O(d) resident layers,
plus a linear budget for the temporary per-step table, retains an O(d²)
space bound in the budgeted search. Exceeding a budget raises an exception
and restarts the exact bounded-cost local search. The budgets imply no
polynomial worst-case running-time guarantee. A small observed number of
distinct subproblems does not bound all work such as traversing the level
list and maintaining ordered cuts.
