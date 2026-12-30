# Exact peak layer widths for ordinary T9 sweeps

This extends [the constant-width argument](POLYNOMIAL_WIDTH.md) using its
geometry, two-track premise, item order and notation. Use
`dd::Plan(g, moves, false, nullptr, false)` with transformed parity first,
ordinary T9 profiles and the standard direction. The result is specific
to these choices. It covers the entire sweep at individual item boundaries.

The peak is the maximum number of distinct **live finite nonterminal
nodes in one variable layer** of the normalized ordered edge-valued DD.
Use one level for every remaining variable on each finite path, as in
the C++ representation. Infinity is a terminal. The peak excludes temporary
work inside a transfer, interning-table holes and the sum over all levels.

| Odd distance | Minimal | Sub | All |
|---|---:|---:|---:|
| 7 | 8 | 8 | 6 |
| 9 and 11 | 8 | 8 | 8 |
| Every odd $d\ge13$ | 8 | 8 | 12 |

In particular, if the old diagram has $m$ active variables including
parity, its live node count is at most $8m$ or $12m$ respectively.

Run the following checks using the standard library in Python 3.11 or newer.

```sh
python3 exact_tracks.py
python3 exact_width.py
```

The second script imports `constant_width.py` for move-set verification
and the phase keys. It performs its own stronger closure calculation.
The expected final three lines are

```text
minimal d=7..17 [8, 8, 8, 8, 8, 8], d>=19 8, 547 forward and 1641 backward states
sub d=7..17 [8, 8, 8, 8, 8, 8], d>=19 8, 547 forward and 1641 backward states
all d=7..17 [6, 8, 8, 12, 12, 12], d>=19 12, 466 forward and 1398 backward states
```

## Recovering the exact active variables

Fix a strip and the prefix of its generators that has already been
processed. Apply `descriptor` to the symbolic strip rows, including
the finite tails and the end caps. It computes a sorting key $(h,\delta)$
for each generator using the same offsets as in the constant-width proof.
For slot $j$ representing $u=k+1-j$, the horizontal coordinate is
$h=10(j-1)-\Delta U$ for a data site with offset $\Delta U$ in tenths.
Use $\Delta U=-3$ for the block's effective sorting point. The extra
corner uses $h=-3$ in the first strip at even $L$ and $h=33$ in the
last at odd $L$. All generator lists and track actions are checked against
the symbolic strip certificate.

To recover touches, take the bitwise OR of a generator's masks **before**
move-set pruning. It includes every incident face. In particular, the 128
classes include the first seven singletons and the last singleton's
complement, which has the same mask as that singleton. A face of a block
is touched precisely when at least one singleton touches it. This recovers
the Plan's full touch rule for all three modes.

Carry two pending touch masks, one for selected strip generators and one for
unselected ones. When finalizing a row, augment the selected side with the
old-cut slots, and augment the unselected side with the new-cut slots.
Their intersection gives the active checks. Indeed the old slots have a
touch in some earlier strip and the new slots have one in a later strip.
For the ordinary checks this also follows directly from the shared-check
table. At $u=j$ the face has data on both sides of cut $j$. At $u=j+1$
there is data on the high side and a touch via a block on $u=j$ on the
low side. For a square in the table this block is at its own row. For a
full or half octagon, one of its adjacent rows contains such a block.

Use parity first. Rows are in descending integer $v$. At fixed $v$, a
right or top half satisfies $u=\pm(v+2)$, and has centroid coordinate
$v+0.35$. These halves precede the ordinary checks of this row. Order
each group by decreasing $u$ because the centroid shift in $u$ has
magnitude at most $0.35$. Hypotenuse halves have their own row and
decreasing $u$ order. This yields the exact variable order even when a
truncation interleaves with ordinary checks.

## Forward vectors and row transitions

Repeat the min-plus query for every active row word simultaneously,
fixing all other slots to zero. For each input vector and output word,
record an impossible transition or the next normalized cost vector and
the subtracted minimum. Deduplicate equal normalized vectors. This
operation enumerates precisely the reachable vectors for a specified
item prefix. A path may still die in a later row, which the reverse pass
will detect.

The two pending touch masks and the ordered list of these vectors form
a forward state. The start and end state has no pending touches and a
single zero vector at the empty register. Negative strips use
$k=-1-2H$ and the variable track coefficient occurs only in the final
row N. At that point the destination register is empty. For a given
vector and word the cost is the minimum of a constant $a$ and $b+4H$,
either of which may be absent. The checker ensures $a\le b$ whenever
both exist. It therefore stores a single exact affine cost for every
$H\ge0$. All other rows have ordinary integer charges.

## Reverse counting modulo additive constants

For a fixed continuation, associate each vector with a suffix-function
ID and a cost relative to an arbitrary representative of that ID.
ID zero means no finite continuation. At the end all surviving vectors
are equivalent and have zero remaining cost. To go backward through a
row, first follow each recorded transition to the next vector's ID and
add its transition cost. For each bit, pair the two entries for its
values 0 and 1, starting with the last bit. If both branches are finite
and their ID and relative-offset pairs are $(i,x)$ and $(j,y)$, use

$$
        (i,j,y-x)
$$

as the parent signature and $x$ as its provisional offset. Two parents
are equivalent modulo an additive constant precisely when their
signatures agree. In a comparison with matching child IDs the unknown
representative functions cancel on each side. The relative offset of
the parents is the difference of their provisional offsets. If one
branch is impossible use the remaining branch's offset and retain which
branch survived. If both are impossible return ID zero.

Number equal signatures together and subtract the first offset in each
class from its members. The number of nonzero classes at each bit is the
normalized layer width. The same relative-offset rule handles an empty
row without adding a DD level. Each counted finite signature is reachable
because its prefix vector was reachable and it has a finite continuation.
For symbolic affine costs, equality of coefficients suffices at every
$H$. Different affine signatures may coincide at a particular $H$.
The symbolic count consequently gives a uniform upper bound and is
exact when the costs are all constant.

## Covering every length

Short strips and end caps have bounded length. Enumerate every prefix
of their sorted item keys and run both passes. For a long strip, fix
the horizontal phase and use the capped threshold from the constant-width
proof. Construct a directed graph with vertices consisting of a forward
state and a threshold **after the head or a complete repeated pair**.
Explore every head and every successor by one row pair until no new
vertex remains. Each edge keeps the complete row transition tables,
including every cost and every impossible transition.

At each vertex enumerate every allowed tail. For a threshold capped at
$-16$ and a tail of $m$ rows, it suffices to try the integers from
$-16-20(m-1)$ through $-16$. Any smaller number also leaves the current
phase unselected for the entire tail. Compute the reverse ID and offset
assignment at that vertex. Now propagate each such assignment backward
along **every** incoming pair edge and head. Stop only when no new pair
of vertex and reverse assignment remains. The guards on the worklists
raise errors if a budget is exceeded. No state is truncated. This checks
all levels on all paths with any number of repeated pairs. The reported
counts sum the graph sizes for the two head parities, four phases and,
in the reverse pass, three tail types.

Finally take the positive strips with $n=2$ and $k=3+2H$. They have
$d=19+4H+2\epsilon$ and constant costs throughout. Each of the two
parities attains the stated bound, giving witnesses for every odd
$d\ge19$. The program evaluates every strip concretely at $d=7,9,\ldots,17$
to supply the remaining exact peaks.

