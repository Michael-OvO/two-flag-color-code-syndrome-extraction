# Exact batched min-plus frontier

`dd::row_bounded(plan,g)` computes the minimum for the supplied packed plan.
The ordinary data items and all block items in that plan participate in the
same minimization. For a run that retains all 127 nonidentity complement
classes per block, construct the plan with `dd::Moves::All`. The ordinary
`Minimal` and `Sub` modes inherit the choice sets of their corresponding
plans. No distance, schedule verdict, or pattern of previous outputs is
part of the cache.

## Equivalence of a batch

The plan records the exclusive ends of consecutive runs of equal data
$x-y$, including the blocks attached to those data. A batch never crosses
these boundaries. In its union of checks, an opening has input zero and a
closing requires output zero. A check that opens or closes inside the
original run has no earlier or later use, respectively. Its zero condition
can therefore be moved to the corresponding end of the batch without
changing the feasible assignments.

Write $F$ for the input costs on this union, extending them by infinity
at any nonzero newly opened bit. Choose exactly one alternative per item
including the free identity. If the alternatives have check shifts $s_i$
and prices $c_i$, then the batch computes

$$
G(y)=\min_{(s_i,c_i)} F(y\oplus\bigoplus_i s_i)+\sum_i c_i
$$

with closed bits fixed to zero. XOR and the sum of costs commute across
distinct items. A field introduces an item before reading the earliest bit
it can change. If two items start together, one receives an extra field
fixed to zero at both ends. No mask toggles such a field. The compiler
remaps the original local bit labels to relative positions and preserves
the exact price of each alternative.

## Normalization, dominance and reuse

An old normalized DD node $A$ has minimum finite suffix cost zero. At a
fixed output prefix a pending state is the minimum of terms
$a+A(z\oplus m)$, where $m$ contains unconsumed shifts. Iterating all
current choices and following the input bit equal to the output bit XOR
the shift gives the two successor states. New inputs require zero.
Closings admit just zero output. Subtract the smallest pending offset and
carry it on the incoming edge. This factorization is exact also when the
subsequent constraints make the whole suffix infeasible.

For two old nodes on the same layer, precompute

$$
D(A,B)=\max_{z:B(z)<\infty}(A(z)-B(z)).
$$

A missing path in $A$ contributes infinity. Otherwise $D$ is nonnegative,
as witnessed by a minimizing path of $B$. Compute the maximum from the
two child pairs, adding the edge cost differences and ignoring missing
paths of $B$. This explains the zero lower bound and the diagonal zeros
in the implementation. At a common pending shift, $a+A$ dominates $b+B$
when $D(A,B)\le b-a$. Every future joint shift and restriction preserves
that pointwise inequality. Eliminating the dominated term is therefore
exact. The minimum offset removed during normalization remains attainable
as an offset of some retained term.

The top-down cache key includes the complete current instruction, the
local input layer or opening marker, the full ordered list of pending
states, and the dimension of the next input layer. Two suffixes may still
produce different values of $D$. A cached transition records every
comparison on which it depended. Each successful comparison tightens an
upper bound on one matrix entry. Each failure tightens a lower bound by
one because prices are integral. Reuse requires that **all** recorded
intervals hold on the actual suffix matrix. Induction over the executed
comparisons gives the same control flow and transition, including when
several variants exist for one key.

The backward pass propagates the computed suffix offsets and interns
equal normalized pairs of edges. A closing simply follows its zero edge.
A layer uses IDs local to the next layer. Their numeric order is relevant,
and equality of layers includes all their edge IDs and costs. The reverse
cache key contains the full transition, full child mapping and closing
flag. All intern tables compare complete values after hashing and are
private to a single solve. The only accepted final diagram is a single
parity variable with zero cost at parity zero and finite cost at parity
one. The latter cost is read from the diagram.

## Limits and interpretation of measurements

The full standard traversal supplies batch metadata. Other traversals
and missing metadata take the original `dd::bounded` path. Set the fourth
argument of `row_bounded` to a non-null `bool*` to distinguish successful
row execution from a retry. The result's existing `fallback` flag retains
its meaning of using local DFS in the original solver.

* Let $B=\text{per_level}\cdot\text{plan.width}$, by default
  $1024\cdot\text{plan.width}$. Every hash index, the live node count
  after a batch, and the pending state count summed through one batch
  have a limit of $B$.
* The graph width is capped at 64 nodes per layer. A pending layer can
  have 512 states, each with at most 2048 retained terms. Before
  simplification a state can expand into at most 65536 candidate terms.
  A field uses at most 127 supplied alternatives plus identity. A packed
  item has at most ten bit labels, including parity. Relative shifts must
  fit `dd::Key`. Nonnegative integer prices must have a sum of per-item
  maxima below `INT_MAX/2` for signed cost arithmetic.
* A separate allowance of $64\min(B,65536)$ charged entries bounds the
  retained transfer caches. Each new destination state costs one plus its
  term count. Each newly evaluated forward variant costs one plus its
  input vector length and number of interval tests. A reverse miss costs
  its result and layer vector lengths. These are entry counts, not bytes.
  The compiler, hash buckets, operation store and temporary gap matrices
  are additional storage.
* On an unsupported case, exception, failed invariant or budget overflow,
  discard the row machine and rerun the **entire unmodified input** with
  `dd::bounded(plan,g,per_level)`. A limit never establishes a verdict.
  These budgets do not suppress any legal move.

For a triangular patch there are $O(d)$ batches of $O(d)$ fields.
The plan and compiler's global check arrays use $O(d^2)$ words. With
fixed limits on local widths, pending sets and charge allowance, the
row engine uses linear-size per-batch storage in addition to those
arrays. Its two passes and gap recurrence perform linear work in the
number of processed fields under ordinary hash lookup costs, excluding
the per-batch ordering of checks. Sorting the active list in the compiler
costs at most $O(d^2\log d)$ over the batches. The full `dd::Plan` builder
uses stable counting passes on integer lattice coordinates and a Fenwick
tree of active checks. Each of $O(d^2)$ touches needs $O(\log d)$ work
to obtain a rank or to modify the set. End-to-end quadratic scaling is
an empirical observation. The solver makes no claim that the
fast-path budgets suffice for every input or that its fallback runs in
quadratic time.

The separate exact-width argument for unmodified T9 in
[POLYNOMIAL_WIDTH.md](POLYNOMIAL_WIDTH.md) concerns canonical reachable
graph width. Its item-boundary statements also apply here because each
batch ends at an original boundary. They do not bound the number of pending
states used by this construction, or the behavior of modified price tables.

`peak_nodes` is measured at batch ends. `peak_calls` is the largest number
of pending states summed over the fields of one batch. `calls` sums such
states over all batches, including cache hits. Compare wall time using
identical input plans. The original single-item solver has different
accounting units.

## Reproduction and independent checks

From the repository root run

```sh
c++ -std=c++20 -O3 -march=native -Itwoflag/cpp experiments/sweep/audit_rows.cpp -o /tmp/audit_rows
/tmp/audit_rows 101 all normal audit
/tmp/audit_rows 101 all ctrl audit
/tmp/audit_rows 151 minimal normal legacy
/tmp/audit_rows 151 minimal normal solve
/tmp/audit_rows 151 minimal ctrl legacy
/tmp/audit_rows 151 minimal ctrl solve
/tmp/audit_rows 9 all normal random 100
/tmp/audit_rows 11 minimal normal random 10
/tmp/audit_rows 5 all ctrl fallback
```

The `solve` command requires successful row execution. The `audit` command
independently expands every original item, checks each ordered shift and
price using global face IDs, compares all opened and closed checks, and
compares both frontier diagrams with the original step-by-step solver at
every batch boundary. It also maximizes the Bellman gap over all admissible
assignments and combinations of row choices, without using dominance.
For $d\le11$ a literal dense DP on the original individual steps checks
every output state at each batch boundary.

The seeded `random` command changes prices, drops alternatives, shuffles
and duplicates options. If the resource budget is exceeded, it separately
checks the retried result against a literal dense solve. The `fallback`
command checks malformed and missing batch metadata and a mirrored plan.
At $d=5$ it also forces a tiny budget to exercise local search.
