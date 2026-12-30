# Arbitrarily many rounds with independent local choices at every odd distance

This is a research proof with a finite local check. It uses the notation
and lemmas of [the chain bound](chain.tex), the interior triple lemma
of [the local menu argument](LOCAL_MENUS.md), and the project's T6
memory experiment. The finite part is reproduced by [fixed_strip.py](fixed_strip.py)
using the Python standard library. It has no distance or history cutoff.
For a proof by hand see [fixed_order.pdf](fixed_order.pdf). The
[independent 576-state implementation](independent_strip.py) and
[symbolic strip geometry check](strip_geometry.py) give separate tests.

## Theorem

Fix an odd $d\ge5$ and a positive integer $R$. Use complete $X$ and $Z$
subrounds in the same order in every round, either $XZ$ throughout or
$ZX$ throughout. The order inside each subround may vary. Use the
standard weight-four gadgets, fresh private flags, the T6 fault model
and the dual sector convention. On each full octagon $f$ in each
round independently, use any of the project's two-flag gadgets
satisfying $\kappa_f(E)\ge T_f(E)$ for every mask $E$.

**The circuit distance in either memory basis is $d$.** For $Z$ memory
alone it suffices that any two $X$ subrounds have a complete $Z$
subround between them. For $X$ memory alone exchange the letters.

This allows all 794,880 boundary choices and all 96,768 interior choices
from the local menu count. It includes schedules that cannot be shared
across a whole patch. A change of subround order that leaves two $X$
subrounds adjacent falls outside the hypothesis for $Z$ memory.
[The distance-five examples](FIXED_D5.md) explain why this matters.

## Time dependence and charges for individual checks

Consider a detector-silent logical fault set for $Z$ memory and take
its $X$ parts. Every $Z$ check outcome must be unchanged, because
successive differences are detectors starting from zero. The final
readout error has zero syndrome and odd weight. Every $X$ flag outcome
is detected separately.

Account for the faults as follows.

* In each $X$ subround, project each fault as in T6. Each ordinary
  data column contributes one point. Keep each suffix column with
  its gadget even if its flag bits vanish. The location and flag
  columns at an octagon form a neutral mask specific to this execution,
  each such **pulse** paid for by its own faults. A weight-four neutral
  mask may be replaced modulo its check by ordinary data errors of no
  greater cost. Its check has zero syndrome and even weight. This
  replacement preserves what every $Z$ subround sees, since every such
  subround lies entirely before or after this $X$ subround.
* A fault in a $Z$ subround giving one residual data error on $q$
  counts as an ordinary point $q$. Grant it the ability to change
  arbitrarily the current outcomes of **all** checks touching $q$.
  This includes a CNOT fault changing both data and the ancilla of the
  check performing that gate. Its direct check contains $q$, and any
  later check affected by that data error contains $q$ as well.
* A fault in a $Z$ subround with no data effect can affect at most
  one measured check outcome. Ancillas are targets of data and flag
  CNOTs, and a flag control can feed only its own ancilla. Count these
  faults in a separate budget of measurement changes. Data preparation,
  idle and final readout faults leaving one datum also count as ordinary
  points. Keep the ordinary points as a **multiset** until exemptions
  are assigned.

The sum of the three budgets, octagon pulses, ordinary points and
measurement changes, is at most the original fault count. Up to
multiplying by checks we still have a final odd logical $y$.

Say that block $f$ is **active for row $g$** if in at least one $X$
subround its pulse meets the check $g$ oddly. Activity is an OR over
subrounds, whereas the aggregate mask is an XOR. Consider any row
containing no ordinary point. If exactly one block is active for this
row, charge one measurement change. To justify the charge, this block
toggles the row a positive even number of times, since its total parity
on the row must vanish. Between its first two toggles there is at least
one complete $Z$ subround. That outcome would be flipped without a
measurement change. Different charged rows need different faults.
The test ignores all constraints on rows with two or more active blocks.

## The last two block rows

Write $L=(d-3)/2$. Reflect coordinates across $x=y$ when $L$ is even.
Let $\varepsilon$ be one in this reflected frame and zero otherwise.
Use the colour $c=(a+b+\varepsilon)\bmod2$ in all formulas in place of
row parity. Reflection permutes the local indices by $\rho$ and
interchanges the two legs. Thus real $A_a$ have $a\equiv1-\varepsilon$
and real $B_b$ have $b\equiv\varepsilon$ modulo two. They still have
colours zero and one respectively. The reflected $z$ bits are the
complements of the original $z$ bits after permuting the indices, so
the block signed sum and qubit penalty are unchanged. The nonblock
total $1+2\sum_{\rm leg} x_f$ is unchanged too, either by summing the
leg table with these parities or by the signed decomposition itself.

Use the following notation in this frame.

| Face | Coordinates | Indices of the sequence |
|---|---|---|
| Hypotenuse $H_i$ and its northeast square $S_i$ | $(i,L-i)$ | $0\le i\le L$ |
| Boundary block $F_i$ | $(i,L-1-i)$ | $0\le i<L$ |
| Interior block $I_i$ | $(i,L-2-i)$ | $0\le i<L-1$ |

Here $F_i$ has colour zero and toll $T_0$, while $I_i$ has colour one
and toll $T_3$. The chain order in this frame is unchanged when expressed
in colours, increasing $b$ at colour zero and $a$ at colour one.
Every $F_i$ leads to $H_i$. Its predecessor is $I_{i-1}$ for $i>0$
and the real leg $B_{L-1}$ for $i=0$. The last chain is the single
step $A_L\to H_L$. There is no $I$ block when $L=1$.

Absorb every ordinary data occurrence on $F_i$ into its aggregate,
charging the occurrence to that block. The $F_i$ have disjoint
supports. The aggregate thus includes the XOR of that block's pulses
and absorbed data. At every vertex on $F_i$ the two $z$ bits are now
equal, since no unabsorbed net data correction remains there.

For every block before the last two block rows, replace its cumulative
price by the ordinary toll $T_f$ of its aggregate. This is a lower
bound by interior compatibility in the local menu argument. In
particular the signed costs on this prefix are nonnegative **even**
integers. For $F_i,I_i$ retain the cumulative price $w_f$, including
absorbed data on $F_i$, and write

$$
R_f=w_f+\sum_{j\text{ even}}z_{f,j}-\sum_{j\text{ odd}}z_{f,j}.
$$

By the signed identity in the chain bound, the fault count minus $d$
is at least the sum of all block costs $R_f$, all qubit penalties $P_q$,
the leg terms $2x_f-2$, and the charged measurement changes. Here
$P_q=2z_{\rm odd}(q)(1-z_{\rm even}(q))$. We may additionally use
the surplus of unabsorbed data multiplicities over their parities
because the signed identity only counts the net ordinary correction.

### Cost carried by an incoming chain

For a chain entering $I_i$, include in its prefix the starting leg term,
all preceding block costs and the qubit penalties of the chain up to
and including both qubit pairs into $I_i$. Include its starting
predecessor pair as in the chain proof. These prefixes are disjoint.
Any negative prefix must be $-2$, with starting spin zero and every
included block cost and penalty zero. The propagation lemma gives
$m_{I_i}=0$ and $z_{I_i,1}=0$. If $z_{I_i,3}=1$, zero penalty forces
the preceding colour-zero face to have $z_6=1$. Its southwest bit
must then vanish by the local lemma, or by the explicit leg formula
if it is the starting leg. This bit is $m_{F_{i+1}}$. Consequently a
valid lower bound on the prefix is

$$
b_i=-2[\,m_{I_i}=0,\ z_{I_i,1}=0,
        (z_{I_i,3}=0\ \text{or}\ m_{F_{i+1}}=0)\,].
$$

For the initial leg $B_{L-1}$ with spin $x$, use the lower bound
$-2[x=0,\ m_{F_0}=0]$. Indeed for zero spin the predecessor pair
charges two when $m_{F_0}=1$. Keep the final leg $A_L$ separately.
All omitted qubit penalties are nonnegative.

### The rows used for measurement charges

Track exactly $F_i,S_{i+1},H_{i+1}$ for $0\le i<L$. The table gives
the local indices meeting each row, by substitution of the vertex
offsets from the chain bound.

| Block | Tracked row | Local indices |
|---|---|---|
| $F_i$ | $F_i$ | all eight |
| $F_i$ | $S_i$ | 2, 4 |
| $F_i$ | $H_i$ | 4, 6 |
| $F_i$ | $S_{i+1}$ | 3, 5 |
| $F_i$ | $H_{i+1}$ | 5, 7 |
| $I_i$ | $F_i$ | 4, 6 |
| $I_i$ | $F_{i+1}$ | 5, 7 |
| $I_i$ | $S_{i+1}$ | 6, 7 |

The $S_0,H_0$ entries are ignored via the initial state. No other
full-octagon contacts are possible. The two adjacent $F$ blocks cover
the four vertices of each internal $H$ and $S$. Only $H_L,S_L$
contain additional points outside these blocks, treated below.

## Local tables with arbitrarily many pulses

For each of the two kinds of blocks compute the minimum cost of every
pair consisting of the aggregate mask modulo complement and the
activation bits in table order. Take the representative with bit seven
zero. XOR of representatives represents XOR of masks, and all the
listed contacts have even cardinality, so activity is well-defined.

From the zero state allow arbitrarily many of the following steps.

1. A nontrivial pulse XORs its mask into the aggregate and ORs its odd
   contacts into the activation bits. It costs $T_0$ on $F$ or $T_3$
   on $I$. On $I$, reflect the labels into $T_1$ coordinates. A weak
   triple containing two of $\{0,1,2,4\}$ and one of $\{3,5\}$, or its
   complement, costs at least two by the interior triple lemma. Raise
   precisely those costs from one to two. Empty and full pulses change
   nothing.
2. On $F$ only, an ordinary point XORs its single bit into the aggregate
   at unit cost. Permit any replacement values for all activation bits
   at rows touching that point. All other bits stay unchanged.

The second rule handles exemptions without assuming an order for
faults on the data. Choose the pulses first and then all ordinary
points, with repetitions. For every row touched by points on $F$
one may give the affected blocks arbitrary status bits for that row.
If exactly one unaffected block is active, choose one of the free bits
to be one. Otherwise choose all free bits zero. This avoids every
charge on an exempt row, independently of the other rows. Thus at
least one model assignment has cost at most the actual history and
never charges a row exempted by absorbed points. The table may also
allow other assignments.

All edge weights are positive. Dijkstra's algorithm on this finite
graph, implemented by `local`, gives all minimum prices without a
cutoff in the number of pulses. There are 4,096 reachable entries
for $F$ and 432 for $I$. In using the table, a chosen $z$ vector
determines the aggregate up to complement by removing the $\beta$
bits in the chain proof. Adding the even-minus-odd sum gives $R_f$.

## A 384-state induction along the boundary

Before processing $F_i$ use the state

$$
s=(m,\ell,p,j,k)\in
\{0,1\}\times\{0,1\}^4\times\{0,1\}\times\{0,1,2\}\times\{0,1\}.
$$

Here $m=m_{F_i}$ and $\ell$ is its four even $z$ bits in increasing
order. The preceding $I_{i-1}$ contributes $p$ to the activity count
for $F_i$. The pending counts for $S_i,H_i$ are $j,k$. At $F_i$ use
the five activation bits $(o,s_l,h_l,s_r,h_r)$ from its table.

For an internal step take $a=z_{H_{i+1},0}=z_{H_{i+1},1}$ and
$b=z_{H_{i+1},2}=z_{H_{i+1},3}$. The northeast bit of this hypotenuse
face is $n=1\oplus a\oplus b$, also the southwest bit of $I_i$.
Write $z$ for the eight $I_i$ bits and $(u,v,w)$ for its three
activation bits. At the common vertices the $z$ equalities imply

$$
\text{odd bits of } F_i=(z_4,z_6,a,b),\qquad
\ell'=(z_5,z_7,a,b).
$$

Choose the next northeast bit $m'$ freely. The next state is
$s'=(m',\ell',v,w+s_r,h_r)$. Use the step cost

$$
G= R_{F_i}+R_{I_i}+b_i+
[p+o+u=1]+[j+s_l=1]+[k+h_l=1].
$$

Here $b_i$ is the prefix bound above. The three indicators charge
exactly the rows whose total activation count is one.

### The two ends

At $F_0$ let $x$ be the spin of $B_{L-1}$, take $a,b$ from $H_0$ as
above, and put $n=1\oplus a\oplus b$. Then
$\ell=(1-x,x\oplus n,a,b)$ from indices 5 and 7 of $B_{L-1}$ and
indices 1 and 3 of $H_0$. Set $p=0$. Allow each of $j,k$ to be
zero or one so that the two untracked left rows can always avoid
charges.

At $F_{L-1}$ use the virtual face $A_{L-1}$ in place of $I_i$.
It has bits 4 and 6 equal to $1,n$ respectively, where $a,b,n$
now refer to $H_L$. Thus the odd bits of $F_{L-1}$ are $(1,n,a,b)$.
There is no further $I$ contribution, and $u=0$. If $x$ is the spin
of the real $A_L$, its indices 2, 4, 6 have bit $x$. Their three
partners have bits $n,a,b$. The ending leg term and the three qubit
penalties sum to $2(1-x)(n+a+b-1)$. The net ordinary points at
those three pairs are $x\oplus n,x\oplus a,x\oplus b$. The first
two can exempt $S_L$ and the last two can exempt $H_L$. Include the
remaining charges

$$
s_r[x=n=a]+h_r[x=a=b].
$$

If a repeated unabsorbed point is present with even positive multiplicity,
the net bits might miss an exemption. Its surplus of at least two
already covers both possible charges. These three points were never
charged to an $F$ table. No duplicate charge results.

### Finite inequalities

Define $P(s)$ as the minimum cost of ending immediately at state $s$.
This is the $F$ cost, the three activity indicators with $u=0$,
and the two ending expressions, minimized over all allowed local
choices including $x,a,b$. The role of this potential is distinct
from the per-qubit penalties $P_q$. The program checks

$$
-2[x=m=0]+P(s)\ge0\quad\text{at every initial choice},
\qquad G+P(s')-P(s)\ge0\quad\text{at every internal step}.
$$

The code minimizes the right interface first at fixed odd bits of
$F_i$, $u$, $s_r$ and $h_r$. These are the only variables shared
between the left and right terms. Function `advance` then minimizes
over the remaining $F_i$ choices. Thus taking minima checks the
inequalities for every admissible transition. Every physical history
is covered even though the calculation allows other local choices too.

Along any length of boundary the potentials cancel. The actual end
cost is at least $P$ at the last state, so the full lower bound on
fault count minus $d$ is nonnegative. This covers $L=1$ as well,
with no internal step. A final readout flip at each of the $d$
qubits of the hypotenuse logical attains equality. Hadamard duality
gives the other memory basis.

## Reproduction

Run `python3 -OO fixed_strip.py` with Python 3.10 or later. The output is

```text
lift True states 384 entries 4096 432
potential {-1: 10, 0: 234, 1: 56, 2: 72, 3: 11, 4: 1}
minimum initial slack 0 minimum step slack 0
lift False states 384 entries 4096 432
potential {-1: 10, 0: 234, 1: 56, 2: 72, 3: 11, 4: 1}
minimum initial slack 0 minimum step slack -2
```

The negative control removes the interior triple price improvement.
It invalidates this induction for the relaxed tables. It supplies no
counterexample for the actual gadgets.
