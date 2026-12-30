# Constant width between the exact T9 cuts

This is a computer-assisted argument for the unmodified T9 toll tables
in the transformed parity order. Read [the strip certificate](STRIP_CERTIFICATE.md)
and [the exact-cut certificate](EXACT_TRACKS.md) first. The latter supplies
the **exact** cost and domain of the input side of each strip. Run

```sh
python3 exact_tracks.py
python3 constant_width.py
```

The second check imports `partial_query.py` and `all_d_certificate.py`.
It verifies further finite closures and should print

```text
minimal peak vector counts by phase [80, 52, 196, 340]
sub peak vector counts by phase [80, 40, 196, 340]
all peak vector counts by phase [32, 24, 120, 92]
Verified 24 constant-width fixed points.
```

## Result and scope

For odd $d=2L+3\ge 7$, consider the individual-item order in
`dd::Plan(g, moves, false, nullptr, false)` with normal profiles,
no control modification and the standard sweep,
the parity bit $p$ obtained by XORing raw parity with all **square**
syndromes, and the variable order with $p$ first and then the active checks
in order of increasing physical centroid keys $(x+y,y-x)$. This gives
these consequences for each of `Minimal`, `Sub`, and `All`.

* At **every** item boundary the normalized ordered edge-valued DD of
  exact prefix costs has width bounded by an absolute constant, hence
  $O(d)$ nodes. This includes partial strips.
* One specified frontier value can be queried in $O(d)$ word operations
  and $O(\log d)$ working bits using streamed inputs.
* A diagram at any specified item boundary can be constructed directly
  in $O(d)$ word operations and $O(d)$ words. Rebuilding all $O(d^2)$
  diagrams this way would take $O(d^3)$ word operations. This includes
  the cost of writing them. They can be streamed.
* The existing term-list transfer has a separate polynomial upper bound
  below. The proof does not identify its tight runtime exponent.

The constants here are loose. The stronger [exact-width check](EXACT_WIDTH.md)
recovers the observed maxima of 8 and 12. Arbitrary changes to the profiles,
including the negative control, or to the order need separate analysis.
Sizes are asymptotic with sufficiently many bits for counters and IDs.

## Querying a partial strip

A prefix consists of whole strips and some generators in one more strip
$k$. Holding fixed the selected generators of that strip, pad the target
syndrome with zeros in all nonactive slots. This imposes zero on closed
checks. A check yet to be touched already has zero. All checks in the old
cut or touched by this strip are among the five slots per row from $u=k+1$
down to $u=k-3$. Call the five target bits at row $v$ the word $b_v$.

Process rows as in the strip certificate, with the following changes.

1. At the current row apply just the selected generators. Accumulate
   their nonnegative prices. Let $a_v$ be their total syndrome word at
   this row, including contributions carried from earlier rows.
2. The required old word is $a_v\oplus b_v$. Enforce zero where an old
   slot is absent. Read the available bits with the **old** two-track
   automaton, including its right-half constraint, and add its charge.
   At the first row the old parity is the requested $p$ XOR the parity
   contributed by this strip. Require zero old parity at the first end cap.
3. Discard the row. Use neither a new-cut potential nor an end adjustment.
   The answer is the minimum ending in the empty register, with infinity
   returned for an impossible assignment.

All generators that can affect row $v$ have been read by step 2. The
remaining choices are independent of the discarded row once its constraints
and charge have been imposed. By the exact-cut certificate, every accepted
old word has a witness of precisely the charged cost, using just ordinary
flips and toll-one triples. Conversely no cheaper old solution exists even
with all 128 mask classes. Every mode contains those triples, as checked
by `verify_move_sets`. This proves the partial-strip computation exactly
for all three modes, even with an arbitrary subset of generators in the
current strip.

Between rows a min-plus vector has two old track bits and two pending
five-bit words as coordinate indices. There are at most $2^{12}$ entries.
The temporary third word and parity make a fixed-size scratch space.
Each finite value costs $O(\log d)$ bits since there are $O(d)$ rows, a
bounded number of bounded-cost items per row, and a single possible track
coefficient $-2k=O(d)$. This proves the query bound using the usual word
model. The `query` function in `partial_query.py` is a reference implementation.
For instance, the complete $d=7$ frontier with odd parity has value seven.

```python
from partial_query import query
assert query(2, -1, lambda pos: True, 1, lambda v: 0) == 7
```

`selected(pos)` receives a data position or full-octagon centre in tenths.
For a Plan prefix through item `last` use
`lambda pos: order_key(pos) <= order_key(last)` and `k = strip_of(L, last)`.
The target callback returns a five-bit integer per row with the largest
$u$ in its least significant bit. The implementation uses `None` for
infinity. The space claim excludes storage of the caller's inputs.

## From cost vectors to diagram width

The variable order reads complete row words in descending integer $v$.
Indeed the displacement of the centroid's $v$ from the parent label is
zero for full faces, $-0.5$ on the hypotenuse, and $+0.35$ on the other
truncations. Therefore distinct row labels keep their order. Inside a row
any order is allowed since at most five target bits are buffered.

For fixed progress and a fixed variable level, two prefix words giving the
same vector up to adding one common integer to every finite entry have
the same function of the remaining bits up to that constant. All further
operations commute with such addition. Normalize by subtracting the minimum,
and use the infinity terminal for an empty vector. Thus a bound on reachable
normalized vectors is a bound on normalized DD width at row boundaries.
At a partly read row the bound increases by at most $2^6$, including the
first parity bit. Even without a closure calculation this shows polynomial
width for arbitrary generator subsets in a single strip, since there are
only $(O(d)+1)^{4096}$ possible integral cost vectors.

## Finite closure for the Plan order

For the stronger constant bound take $U=10u$ and $V=10v$ at a generator's
position. The reversed Plan processes data in increasing order of
$(-U,V,0)$. A block is processed just before the fourth vertex in the
unreversed order. Substituting the eight offsets shows this vertex has
index 1 and coordinates $(U-3,V-7)$. Hence the block key is
$(-U+3,V-7,-1)$. These keys put each block in its prescribed strip and
implement the tie with its data vertex exactly.

Use the symbolic sections of `all_d_certificate.words`. End caps and
finite short strips have at most seven rows. Each long strip is a head,
an arbitrary number of pairs, then at most seven tail rows. The checker
verifies that heads are H0 or H1 followed by CD in the latter case, that
the repeated pair is AB then CD, and that each of these four row types
is identical wherever it occurs in the heads and pairs.

For one such row $v$ put $w=v-1$. If the sorting key is $(X,Y,i)$, replace
it by $(h,20w+\delta)$ with $h=X+10k$ and $\delta=2Y+i-20w$. This
preserves the order. In `Strip.row` generation order, the list of offsets is

| Action | Square sites $(h,\delta)$ | Extra sites | Last item, the block |
|---|---|---|---|
| H0 | $(7,-6),(7,6),(13,-6),(13,6)$ | $(17,14),(3,14)$ | $(3,-15)$ |
| H1 | $(3,-6),(3,6),(17,-6),(17,6)$ | $(7,14),(13,14)$ | $(13,-15)$ |
| AB | as H1 | none | $(13,-15)$ |
| CD | as H0 | none | $(3,-15)$ |

To see this directly, odd $w$ uses the two pairs of sites of $S(k-1,w)$
and the block $O(k,w)$. Even $w$ uses the inward pairs of $S(k,w)$ and
$S(k-2,w)$ and the block $O(k-1,w)$. The square sites are at vertical
offsets $\pm0.3$ from $w$, and the extra sites at $L-0.3$ have offset
$+0.7$. The block's effective offset is $-0.7$ with the tie correction.

Every Plan prefix on these rows is therefore described by a phase
$h_*\in\{3,7,13,17\}$ and a longitudinal threshold. In one row include
all items with $h<h_*$ and those at $h=h_*$ with $\delta\le t$ for the
threshold $t$ relative to $20w$. The extremes cover an empty or full
prefix. As $v$ decreases, $t$ increases by 20. Cap all $t<-15$ at $-16$
and all $t\ge14$ at 14. A capped $-16$ can next become any of
$-16,\ldots,4$. Other states advance to $\min(14,t+20)$. This finite
transition includes every actual prefix, including a block/data tie.

For each phase and head, start with the zero register for **every**
threshold. For each threshold keep a set of normalized vectors. Apply
the selected generators, enumerate all allowed old words and parities,
XOR with the generator contributions to get each output word, minimize
over paths to equal register coordinates for each output, then normalize.
All five output slots are allowed, including bits that the actual DD would
fix to zero. This enlarges the set of possible vectors, since outputs are
kept separate. The code groups identical transition rules to avoid
duplicate work. The threshold and normalized vector together determine
all future transitions.

The program compares the complete families, including every coordinate
and cost, after one and two repeated pairs. Equality establishes closure
for every length by induction. The reported maximum across all checked
layers, phases and modes is 340 normalized vectors per row boundary.
There are at most seven remaining tail rows, each with at most five bits.
Thus even assigning a separate state to every tail continuation gives an
absolute bound independent of $d$. The same trivial bound covers caps
and short strips. The possibly large coefficient on the negative terminal
occurs only in such bounded suffixes and cannot affect the closure.

To construct a diagram directly, propagate normalized vectors forward,
recording the subtracted minimum on each transition. Buffer partial words
as above. Use only the actual target variables and set the other slots to
zero. The surviving final vector has one register entry. A backward pass
can merge equal normalized suffixes and propagate dead states. Each row
has a bounded number of vectors and a bounded transition alphabet. For a
specified Plan item, its order key and the local incidence rules determine
the active slots in constant work per row by checking for touches before
and after that item. This gives the stated linear construction bound.
Generating the item order is also affordable. Both integer sort coordinates
have range $O(d)$ and only a bounded number of potential items need to be
checked at each grid position.

If every diagram is written **separately**, this cubic bound is tight in
words. In each of the $\Theta(d)$ strips with $|k|\le L/2-2$, take any
odd $w<L$ with $w\ge\max(|k|,|k-2|)$. Consider the three checks
$O(k,w),S(k-1,w),O(k-2,w)$. Adjacent checks in the list share sites. The
first touches processed data at $u>k$ and the last touches unprocessed
data at $u<k-2$. Thus at every item boundary in the strip, at least one
of the three checks is active. Otherwise adjacent checks would have to
agree on being completely processed or completely unprocessed, which is
impossible. There are $\Omega(d)$ such disjoint rows and $\Omega(d)$
items per strip. The finite all-zero path visits every active level.
This lower bound concerns explicit separate diagrams and allows faster
algorithms with structural sharing or just a final-value query.

## Consequence for incremental transfers

This section concerns the unrestricted normal run of `dd::Transfer`.
It assumes correct exact interning, normalization and cache invalidation.
It gives a loose polynomial bound, separate from the linear direct
construction above.

Fix one item update. Write $W$ for the constant live width bound and
$M$ for the number of data sites plus four times the number of octagons.
Any finite prefix value in the old DD is at most $M$. Every path following
finite edges from a live old node extends to a finite leaf and can be
preceded by a finite path from the root. All normalized edges are
nonnegative. Consequently any such partial path costs at most $M$.

* **Window.** The transfer starts once per live old node at the top of
  the affected window. A subproblem in `solve` is a list of at most 128
  terms. Each carries at most ten mask bits, one old live node at a known
  layer, and an offset in $[0,M+4]$. Indeed each term starts with at most
  four, follows one old path, and loses only nonnegative common offsets.
  There are polynomially many lists at each level even before merging
  dominated terms. The number of levels is $O(d)$.
* **Suffix.** At the end of the window there are no mask bits left. The
  pairwise `minimum` routine folds together at most 128 old suffix terms.
  Every operand can be written as the pointwise minimum of a sublist
  of those original terms, restricted to a common suffix prefix, with
  common offsets subtracted. This is preserved on descent because bit
  restriction commutes with pointwise minimum. Drop infinite branches.
  To normalize a nonempty list, subtract its least offset. This works
  because every surviving old node has minimum zero. Thus for each height
  an operand, including its edge offset, is represented by at most 128
  live old nodes and costs in $[0,M+4]$. All increases in the flattened
  representation still come from traversing the original old paths.
  Any common subtraction in the recursive call is nonnegative and at
  most the smallest participating offset. Canonical interning gives
  only one node ID per normalized function in the layer. Consequently
  the number of distinct pairs and offset differences visited at a given
  height in this update is polynomial. Pair hits from earlier updates
  add no recursion. Each fresh pair has at most two recursive children
  and produces at most one new node.
* **Storage and reuse.** The live-width argument alone would not count
  dead nodes, old pair-cache entries or holes in layers. Freshly built
  layers are reset before use. A rebuilt prefix layer creates at most one
  node per live old parent. The relabelling optimization copies the old
  layer's slot range, preserving holes for dead IDs. It cannot increase
  the maximum number of slots by this copying. All other increases are
  bounded by the polynomial number of new window and pair entries in
  the current update. Thus even accumulating all increases across
  $O(d^2)$ updates yields polynomial layer sizes and cache sizes. The
  number of allocated layers is polynomial as well. Scans over inactive
  slots and reference-count changes are polynomial. During attachment
  or detachment recursion continues only at a node that changes its
  live status.

The counts are polynomial even allowing linear lookup in the maintained
tables. This reasoning concerns asymptotic resources with large enough
index types and without a user-imposed budget or fallback. It gives no
tight runtime exponent or numerical performance prediction.
