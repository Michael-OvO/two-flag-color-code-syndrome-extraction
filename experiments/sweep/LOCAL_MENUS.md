# Largest repeatable menus for individual octagons

Fix the one-sector column model of [the chain bound](chain.tex) and the
memory assumptions of Theorem T6. A menu is a set of schedules. Each
round may select a different member, with the choice made independently
on each block. Require distance $d$ for **every** number of rounds and
every allowed interleaving, including either order of the two subrounds.
The $X$ and $Z$ gadgets use the same local order and are Hadamard duals.
These statements concern the $954\cdot8!$ canonical two-flag schedules.

| Block type | Pass the one-round local bound | Unique largest repeatable menu |
|---|---:|---:|
| $T_0,T_2$ next to the hypotenuse | 794,880 | 760,320 |
| $T_1,T_3$ elsewhere | 96,768 | 96,768 |

For $T_0,T_2$ keep exactly the passing schedules with no zero-flag
single fault producing three or five data flips. For $T_1,T_3$ keep all
passing schedules.

Let $L=(d-3)/2$. There are $L$ blocks next to the hypotenuse and
$L(L-1)/2$ others. Hence the unique largest set of whole-patch
assignments that may be used in arbitrary succession has size

$$
760320^L\,96768^{L(L-1)/2}.
$$

This optimum holds even for a set of assignments that initially permits
correlations between blocks. Its projection to each block must be a
repeatable menu since any two choices in that projection occur in two
assignments that can be run consecutively. The violating history below
needs no gadget faults on any other octagon. Conversely, the Cartesian
product of the local largest menus works.

## Local conflict criterion

A triple is a three-subset of the eight data labels. We identify its
five-point complement with it for this test. A triple $A$ is weak if
$T_f(A)=1$. A schedule can supply $A$ at cost $k$ if $k$ gadget faults
produce $A$ or its complement with no flag raised. The following test
characterizes repeatable menus.

1. Every member satisfies $\kappa_f\ge T_f$.
2. No member supplies a weak triple $A$ at cost one when any member
   supplies another weak triple $B$ at cost at most two with
   $T_f(A\oplus B)=4$.

For sufficiency, sum the detector equations as in Theorem T6. The
residual data error has zero syndrome and odd weight, and the flags of
each execution vanish separately. Replace the weight-four gadgets by
ordinary data errors modulo checks. At one block, XOR the neutral masks
of all its executions. The total cost on it must cover the toll of the
XOR. This is immediate for cost at least four. For smaller costs,
ignore empty and full masks. A unit-cost contribution is a singleton
or weak triple up to complement since $T_f$ is at least two on every
two- or four-set. A singleton changes the toll by at most one. For a
unit triple plus another nonzero mask of cost at most two, only a
second triple can cause trouble. In detail, an even partner gives an
odd XOR of toll at most three and costs at least two. A singleton or
second weak triple gives an even XOR, which must have toll at most two
by the singleton bound or condition 2. Three unit triples give odd
parity and toll at most three. This proves the local inequality for the
aggregate. The simultaneous chain bound then gives distance at least
$d$, and $d$ final readout flips on the hypotenuse attain it.

For necessity, any failure of condition 1 has a one-round witness by
the sharpness construction and subround realization in T6. For condition
2 use two rounds of the $Z$-memory experiment. Run $Z$ then $X$, followed
by $X$ then $Z$. Realize the two neutral masks on the consecutive $X$
subrounds. Their actual XOR, including any complementation, is a critical
four-set. Choose a weight-$d$ logical intersecting this block exactly in
that four-set. Realize the other $d-4$ points as data faults during the
first $X$ subround, each after its first incident $X$-check CNOT. These
points lie outside the selected octagon. All fault locations are distinct.
The first $Z$ subround sees zero error, the second sees the complete
logical error, and all flags are silent. The readout flips the logical
observable with no detector, at cost at most $d-1$.

## Counting by a graph on time slots

For a fixed placement draw the eight data slots in time order, before
any permutation. Mark each four-subset $Y$ if fewer than four faults
suffice to produce it or its complement, including ordinary data
corrections. Equivalently, enumerate the 12 location columns and two
flag readout columns in subsets of size $w\le3$. For every resulting
zero-flag mask $m$ mark those complementary pairs for which

$$
w+\min(|m\oplus Y|,8-|m\oplus Y|)<4.
$$

A triple $b$ of slots is a vertex when none of its five four-point
supersets is marked. Connect vertices meeting in two slots. Define
$s,t$ to count triples of slots having minimum neutral **gadget** cost
one and two respectively, allowing complements in both counts. Ordinary
data corrections enter the marking rule only.

For $T_0$ put $A=\{0,1,2,4,6\}$ and $B=\{3,5,7\}$. The critical
four-sets up to complement are precisely the five supersets of $B$.
Thus a passing order selects a vertex for the preimage of $B$, with
$3!5!=720$ orders per vertex. For $T_1$ the two triples to place are
$\{3,5,7\}$ and $\{3,5,6\}$. They must select an unordered edge,
with $2!2!4!=96$ orders per edge from choosing the two intersection
labels, assigning the exchanged labels and permuting the remaining four.
The mirror $\rho$ bijects these results with those for $T_2$ and $T_3$.

The following finite count uses [local_menus.py](local_menus.py), a
standard-library calculation with no input files. Choose the four flag
slots and one of the three canonical flag strings, rejecting any window
without a data slot. For each of the resulting 954 placements the number
of column subsets tested is $1+14+91+364=470$. Of these placements 742
give empty graphs. The other 212 give the following complete histogram.

| $s$ | $t$ | Vertices | Edges | Placements |
|---:|---:|---:|---:|---:|
| 0 | 2 | 10 | 11 | 12 |
| 0 | 2 | 10 | 12 | 12 |
| 0 | 3 | 7 | 6 | 24 |
| 0 | 4 | 4 | 2 | 24 |
| 0 | 4 | 6 | 6 | 72 |
| 0 | 6 | 2 | 1 | 60 |
| 1 | 3 | 6 | 6 | 8 |

The sums are 1,104 vertices and 1,008 edges. Multiplication gives
794,880 and 96,768 passing schedules respectively.

## Optimality at the boundary

For $T_0$ the 30 weak triples have two points of $A$ and one of $B$.
Two weak triples conflict exactly when their $B$ point is the same
and their $A$ pairs are disjoint. Indeed their XOR has an even number
of points of $B$, and a critical set has either zero or three. Each
weak triple has three conflicting neighbours.

The $s=0$ rows give $1056\cdot720=760320$ schedules. They are mutually
compatible by condition 2. Their total number of cost-two triple
incidences is $3816\cdot720$, weighting each row by $t$. Permuting $A$
and $B$ independently acts transitively on weak triples, so each occurs
at cost two in exactly $3816\cdot720/30=91584$ of these schedules.
Admitting even one schedule with a unit triple excludes all 91,584
schedules for **any one** of its three neighbours. There are only
$48\cdot720=34560$ schedules with a unit triple to gain. This strict
loss proves uniqueness. The program also counts the union over all three
neighbours, removing duplicates before division by 30. The loss is
249,408 schedules per fixed unit triple.

## Compatibility in the interior

For $T_1$ write $C=\{0,1,2,4\}$, $D=\{3,5\}$ and $W=\{6,7\}$.
Weak triples must be weak for both boundary families. They have either
two points of $C$ and one of $D$, or one of $C$ and both of $W$. A
triple of the second type has no conflicting weak partner. With another
of the same type their XOR has size at most two. With one of the first
type the XOR has just one point in $D$, whereas each critical four-set
uses zero or two.

Here is a direct reason only the second type can have cost one in a
passing schedule. A zero-flag single fault giving a triple up to
complement corresponds to a cut with no open flag after the third or
fifth data event. By reversing the order if necessary, take the third.
Reversal complements the corresponding data suffix and preserves its
flag mask. Every cut with two, four or six preceding data events needs
an open flag since the toll there is at least two. Consequently one
flag is entirely on the short side of the zero-flag cut and the other
entirely on the long side. The latter flag covers events 4 through 7.

The three windows of data events $4,5,6$ and $5,6,7$ and $6,7,8$
therefore all have cost at most two. For each of the first two XOR
the suffixes immediately before and after the window, which have the
same flag mask. For the last take the suffix starting at event 6 and
one flag readout flip. These three distinct triples must all be weak
and consecutive ones intersect in two points. If the short side
contained two points of $C$ and one of $D$, the remaining five labels
would have two points of $C$, one of $D$ and both of $W$. Their only
weak triples would be the two remaining $C$ points together with the
$D$ point, and either of those $C$ points together with $W$. The first
meets each of the other two in only one point, so no such ordering is
possible. Thus every unit triple is of the second type. Condition 2
holds across the entire local passing set.
